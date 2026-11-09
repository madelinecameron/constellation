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
// make it unreadable or the elicitation request large.
const (
	maxApprovalValueBytes   = 300
	maxApprovalMessageBytes = 4096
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
// comment or behind link text. Long values are cut short, and the message
// says so.
func approvalMessage(name, effect string, args map[string]any) string {
	var b strings.Builder
	fmt.Fprintf(&b, "An agent wants to call %s (%s). Approve it only if you expect this call.\n", shown(name), effect)
	if len(args) == 0 {
		b.WriteString("\nArguments: none")
		return b.String()
	}
	b.WriteString("\nArguments:")
	shortened := false
	keys := slices.Sorted(maps.Keys(args))
	for i, k := range keys {
		value, cut := approvalValue(args[k])
		shortened = shortened || cut
		line := "\n  " + shown(k) + ": " + value
		if b.Len()+len(line) > maxApprovalMessageBytes-128 {
			fmt.Fprintf(&b, "\n  … %d more arguments not shown", len(keys)-i)
			shortened = true
			break
		}
		b.WriteString(line)
	}
	if shortened {
		b.WriteString("\n\nSome arguments are shortened here; the call sends them in full.")
	}
	return b.String()
}

// approvalValue renders v as JSON, cut to maxApprovalValueBytes.
func approvalValue(v any) (string, bool) {
	var buf bytes.Buffer
	enc := json.NewEncoder(&buf)
	if err := enc.Encode(v); err != nil {
		return "(cannot be shown)", true
	}
	raw := bytes.TrimSuffix(buf.Bytes(), []byte("\n"))
	s := shown(string(raw))
	if len(s) <= maxApprovalValueBytes {
		return s, false
	}
	cut := maxApprovalValueBytes
	for cut > 0 && !utf8.RuneStart(s[cut]) {
		cut--
	}
	return fmt.Sprintf("%s… (%d bytes)", s[:cut], len(raw)), true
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
		switch {
		case r == '<' || r == '>' || r == '&':
			fmt.Fprintf(&b, `\u%04x`, r)
		case strings.ContainsRune(markdownMarks, r):
			b.WriteByte('\\')
			b.WriteRune(r)
		case r == ' ' || (unicode.IsGraphic(r) && !unicode.Is(unicode.Cf, r)):
			b.WriteRune(r)
		case r > 0xFFFF:
			r1, r2 := utf16.EncodeRune(r)
			fmt.Fprintf(&b, `\u%04x\u%04x`, r1, r2)
		default:
			fmt.Fprintf(&b, `\u%04x`, r)
		}
	}
	return b.String()
}
