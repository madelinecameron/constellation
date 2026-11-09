package satruntime

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"slices"
	"strings"
	"sync"
	"time"
	"unicode"
	"unicode/utf16"
	"unicode/utf8"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// DefaultApprovalTimeout is how long the runtime waits for the human at the
// MCP client to approve a call.
const DefaultApprovalTimeout = 5 * time.Minute

// DefaultMaxPendingApprovals caps the calls one session may have waiting
// for approval at once.
const DefaultMaxPendingApprovals = 4

// Bounds on the approval message, so a call with large arguments cannot
// make it unreadable or the elicitation request large. Values share what
// the message has room for; when that leaves a value less than
// minApprovalValueBytes, the last arguments are left out instead.
const (
	maxApprovalMessageBytes = 4096
	minApprovalValueBytes   = 96
	approvalFooterBytes     = 160
)

// approvalField is the boolean the approval form asks the human to set.
const approvalField = "approve"

// Approver asks the human at the MCP client to approve a call.
// *mcp.ServerSession implements it.
type Approver interface {
	ID() string
	InitializeParams() *mcp.InitializeParams
	Elicit(ctx context.Context, params *mcp.ElicitParams) (*mcp.ElicitResult, error)
}

// approverOf returns the session req arrived on, or nil if it is not a
// server session.
func approverOf(req mcp.Request) Approver {
	if ss, ok := req.GetSession().(*mcp.ServerSession); ok && ss != nil {
		return ss
	}
	return nil
}

// canElicit reports whether the client declared form elicitation.
func canElicit(a Approver) bool {
	if a == nil {
		return false
	}
	p := a.InitializeParams()
	if p == nil || p.Capabilities == nil || p.Capabilities.Elicitation == nil {
		return false
	}
	// A client declaring only URL elicitation cannot show a form; one
	// declaring neither mode supports forms.
	e := p.Capabilities.Elicitation
	return e.Form != nil || e.URL == nil
}

// approve asks the client to approve the call and reports whether it was
// approved. On any other outcome it records the rejection and returns the
// tool error to send. args are the decoded arguments the caller forwards
// after approval, so the human sees what runs.
func (h *Handler) approve(ctx context.Context, a Approver, name string, effect string, args map[string]any, rec *callRecord) *mcp.CallToolResult {
	if !canElicit(a) {
		rec.approval = "unsupported"
		rec.reject(DecisionApprovalRequired, CodeApprovalRequired)
		return toolError(CodeApprovalRequired, fmt.Sprintf("%s requires approval, and this MCP client cannot be asked for it because it does not support form elicitation", name))
	}
	closing, ok := h.pending.take(a)
	if !ok {
		rec.approval = "too_many_pending"
		rec.reject(DecisionApprovalFailed, CodeTooManyApprovals)
		return toolError(CodeTooManyApprovals, fmt.Sprintf("this session already has %d calls waiting for approval; answer those first", h.pending.max))
	}
	defer h.pending.release(a)
	waitCtx, cancel := context.WithTimeout(ctx, h.approvalTimeout)
	defer cancel()
	defer context.AfterFunc(closing, cancel)()
	start := h.now()
	res, err := a.Elicit(waitCtx, approvalRequest(name, effect, args))
	rec.approvalWait = h.now().Sub(start)
	switch {
	case err == nil && res.Action == "accept" && res.Content[approvalField] == true:
		rec.approval = "accept"
		return nil
	case err == nil && res.Action == "accept":
		rec.approval = "accept_unconfirmed"
		rec.reject(DecisionApprovalDeclined, CodeApprovalDeclined)
		return toolError(CodeApprovalDeclined, fmt.Sprintf("the call to %s was not approved: the form was submitted without confirming", name))
	case err == nil:
		rec.approval = loggable(res.Action)
		rec.reject(DecisionApprovalDeclined, CodeApprovalDeclined)
		return toolError(CodeApprovalDeclined, fmt.Sprintf("the call to %s was not approved", name))
	case ctx.Err() != nil:
		rec.approval = "canceled"
		rec.reject(DecisionApprovalFailed, "CANCELED")
		return toolError("CANCELED", "the call was canceled while waiting for approval")
	case closing.Err() != nil:
		rec.approval = "session_closed"
		rec.reject(DecisionApprovalFailed, "CANCELED")
		return toolError("CANCELED", "the session closed while the call was waiting for approval")
	case errors.Is(waitCtx.Err(), context.DeadlineExceeded):
		rec.approval = "timeout"
		rec.reject(DecisionApprovalTimeout, CodeApprovalTimeout)
		return toolError(CodeApprovalTimeout, fmt.Sprintf("the call to %s was not approved within %s", name, h.approvalTimeout))
	default:
		rec.approval = "error"
		rec.reject(DecisionApprovalFailed, CodeApprovalFailed)
		return toolError(CodeApprovalFailed, fmt.Sprintf("asking the MCP client to approve %s failed", name))
	}
}

// pendingApprovals tracks the calls waiting for approval per session.
type pendingApprovals struct {
	max      int
	mu       sync.Mutex
	sessions map[Approver]*sessionApprovals
}

// sessionApprovals are one session's waiting calls; closing them cancels
// every one.
type sessionApprovals struct {
	n       int
	closing context.Context
	close   context.CancelFunc
}

func newPendingApprovals(max int) *pendingApprovals {
	return &pendingApprovals{max: max, sessions: map[Approver]*sessionApprovals{}}
}

// take counts a call waiting on a, unless a already has max waiting. The
// context it returns is canceled when a's session is closed.
func (p *pendingApprovals) take(a Approver) (context.Context, bool) {
	p.mu.Lock()
	defer p.mu.Unlock()
	s := p.sessions[a]
	if s == nil {
		s = &sessionApprovals{}
		s.closing, s.close = context.WithCancel(context.Background())
		p.sessions[a] = s
	}
	if s.n >= p.max {
		return nil, false
	}
	s.n++
	return s.closing, true
}

func (p *pendingApprovals) release(a Approver) {
	p.mu.Lock()
	defer p.mu.Unlock()
	s := p.sessions[a]
	if s.n--; s.n == 0 {
		s.close()
		delete(p.sessions, a)
	}
}

// closeSession stops the calls waiting on the session with this ID.
func (p *pendingApprovals) closeSession(id string) {
	p.mu.Lock()
	defer p.mu.Unlock()
	for a, s := range p.sessions {
		if a.ID() == id {
			s.close()
		}
	}
}

// approvalRequest is the form elicitation asking to approve a call.
func approvalRequest(name, effect string, args map[string]any) *mcp.ElicitParams {
	return &mcp.ElicitParams{
		Mode:    "form",
		Message: approvalMessage(name, effect, args),
		RequestedSchema: map[string]any{
			"type": "object",
			"properties": map[string]any{
				approvalField: map[string]any{
					"type":        "boolean",
					"title":       "Run this call",
					"description": "Run " + name + " with the arguments shown.",
				},
			},
			"required": []string{approvalField},
		},
	}
}

// approvalMessage describes the call: the tool and one line per argument,
// each value as JSON with invisible and control characters escaped, so a
// value can neither fake further lines nor hide text, and with HTML and
// Markdown escaped, so a client rendering either cannot hide text in a
// comment or behind link text. A long value shows its start and its end
// and how much is left out between them, and the message says so.
func approvalMessage(name, effect string, args map[string]any) string {
	var b strings.Builder
	fmt.Fprintf(&b, "An agent wants to call %s (%s). Approve it only if you expect this call.\n", shown(name), effect)
	if len(args) == 0 {
		b.WriteString("\nArguments: none")
		return b.String()
	}
	b.WriteString("\nArguments:")
	keys := slices.Sorted(maps.Keys(args))
	prefixes := make([]string, len(keys))
	values := make([]string, len(keys))
	sizes := make([]int, len(keys))
	shortened := false
	for i, k := range keys {
		prefixes[i] = "\n  " + shown(k) + ": "
		raw, err := encodeValue(args[k])
		if err != nil {
			raw, shortened = "(cannot be shown)", true
		}
		values[i], sizes[i] = raw, shownLen(raw)
	}
	room := func(n int) int {
		r := maxApprovalMessageBytes - b.Len() - approvalFooterBytes
		for _, p := range prefixes[:n] {
			r -= len(p)
		}
		return r
	}
	n := len(keys)
	for n > 0 && room(n) < n*minApprovalValueBytes {
		n--
	}
	for i, share := range shareBudget(sizes[:n], room(n)) {
		value, cut := cutValue(values[i], share)
		shortened = shortened || cut
		b.WriteString(prefixes[i] + value)
	}
	if n < len(keys) {
		fmt.Fprintf(&b, "\n  … %d more arguments not shown", len(keys)-n)
		shortened = true
	}
	if shortened {
		b.WriteString("\n\nSome arguments are shortened here, showing their start and end; the call sends them in full.")
	}
	return b.String()
}

func encodeValue(v any) (string, error) {
	var buf bytes.Buffer
	enc := json.NewEncoder(&buf)
	enc.SetEscapeHTML(true)
	if err := enc.Encode(v); err != nil {
		return "", err
	}
	return strings.TrimSuffix(buf.String(), "\n"), nil
}

// shareBudget splits total across values of the given sizes: each gets an
// equal share at most, and what smaller values leave over goes to larger
// ones.
func shareBudget(sizes []int, total int) []int {
	order := make([]int, len(sizes))
	for i := range order {
		order[i] = i
	}
	slices.SortStableFunc(order, func(a, b int) int { return sizes[a] - sizes[b] })
	shares := make([]int, len(sizes))
	for n, i := range order {
		shares[i] = min(sizes[i], total/(len(order)-n))
		total -= shares[i]
	}
	return shares
}

// cutValue shows the JSON raw in at most budget bytes: whole if it fits,
// or else its start, the number of bytes left out, and its end.
func cutValue(raw string, budget int) (string, bool) {
	if shownLen(raw) <= budget {
		return shown(raw), false
	}
	avail := budget - len(elision(len(raw)))
	head, used := 0, 0
	for head < len(raw) {
		r, size := utf8.DecodeRuneInString(raw[head:])
		if used+shownRuneLen(r) > avail-avail/2 {
			break
		}
		used += shownRuneLen(r)
		head += size
	}
	tail, used := len(raw), 0
	for tail > head {
		r, size := utf8.DecodeLastRuneInString(raw[:tail])
		if used+shownRuneLen(r) > avail/2 {
			break
		}
		used += shownRuneLen(r)
		tail -= size
	}
	// The end must not start inside a run of backslashes: the rest of
	// the run would then escape the backslash put before a Markdown mark.
	for tail < len(raw) && raw[tail] == '\\' {
		tail++
	}
	return shown(raw[:head]) + elision(tail-head) + shown(raw[tail:]), true
}

func elision(n int) string {
	return fmt.Sprintf(" … (%d bytes not shown) … ", n)
}

// markdownMarks are the characters that start Markdown emphasis, code,
// strikethrough, links, images and tables within a line. JSON doubles every
// backslash in a value, so a value cannot cancel the backslash put before
// one of these.
const markdownMarks = "`*_~[]|"

// shown escapes s for the approval message: every rune that is not a
// graphic character or a plain space, and <, > and &, as \uXXXX the way
// JSON would, and Markdown marks with a backslash.
func shown(s string) string {
	var b strings.Builder
	for _, r := range s {
		if e := escapeRune(r); e != "" {
			b.WriteString(e)
		} else {
			b.WriteRune(r)
		}
	}
	return b.String()
}

// escapeRune returns how shown writes r, or "" if it writes r as it is.
func escapeRune(r rune) string {
	switch {
	case r == '<' || r == '>' || r == '&':
		return fmt.Sprintf(`\u%04x`, r)
	case strings.ContainsRune(markdownMarks, r):
		return `\` + string(r)
	case r == ' ' || (unicode.IsGraphic(r) && !unicode.Is(unicode.Cf, r)):
		return ""
	case r > 0xFFFF:
		r1, r2 := utf16.EncodeRune(r)
		return fmt.Sprintf(`\u%04x\u%04x`, r1, r2)
	default:
		return fmt.Sprintf(`\u%04x`, r)
	}
}

func shownRuneLen(r rune) int {
	if e := escapeRune(r); e != "" {
		return len(e)
	}
	return utf8.RuneLen(r)
}

func shownLen(s string) int {
	n := 0
	for _, r := range s {
		n += shownRuneLen(r)
	}
	return n
}
