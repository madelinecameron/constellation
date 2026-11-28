package satruntime

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"maps"
	"slices"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"github.com/madelinecameron/constellation/internal/connectorclient"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/policy"
	"github.com/madelinecameron/constellation/internal/strictjson"
)

// Decisions and error codes in call logs and tool errors.
const (
	DecisionAllow            = "allow"
	DecisionDeny             = "deny"
	DecisionInvalid          = "invalid"
	DecisionApprovalRequired = "approval_required"
	DecisionApprovalDeclined = "approval_declined"
	DecisionApprovalTimeout  = "approval_timeout"
	DecisionApprovalFailed   = "approval_failed"
	DecisionRateLimited      = "rate_limited"

	CodeInvalidArguments = "INVALID_ARGUMENTS"
	CodePolicyDenied     = "POLICY_DENIED"
	CodeApprovalRequired = "APPROVAL_REQUIRED"
	CodeApprovalDeclined = "APPROVAL_DECLINED"
	CodeApprovalTimeout  = "APPROVAL_TIMEOUT"
	CodeApprovalFailed   = "APPROVAL_FAILED"
	CodeTooManyApprovals = "TOO_MANY_PENDING_APPROVALS"
	CodeRateLimited      = "RATE_LIMITED"
	CodeRefreshFailed    = "CREDENTIAL_REFRESH_FAILED"
	CodeConnectorError   = "CONNECTOR_ERROR"
)

// MaxArgumentDepth bounds how deeply tool arguments may nest objects and
// arrays, so a small but deep document cannot make decoding, schema
// validation and policy evaluation expensive.
const MaxArgumentDepth = 64

// Executor runs a capability on the connector.
type Executor interface {
	Execute(ctx context.Context, capability, paramsJSON string, creds connectorclient.Credentials) (string, error)
}

// tool is a declared capability as the sat exposes it.
type tool struct {
	capability  manifest.Capability
	description string
	schema      *inputSchema
}

// Handler runs the tools/call pipeline: decode, validate, authorize,
// rate limit, approve, execute.
type Handler struct {
	name, version   string
	tools           map[string]*tool
	order           []string
	policy          *policy.Policy
	exec            Executor
	creds           *credentialSource
	limiter         *rateLimiter
	approvalTimeout time.Duration
	pending         *pendingApprovals
	log             *slog.Logger
	now             func() time.Time
}

// Call runs one tool call and always returns a result; failures are tool
// errors. Calls that need approval ask the human through a, which may be
// nil when there is no client to ask.
func (h *Handler) Call(ctx context.Context, a Approver, name string, args json.RawMessage) *mcp.CallToolResult {
	start := h.now()
	id := newRequestID()
	rec := callRecord{requestID: id, tool: name}
	result := h.call(connectorclient.WithRequestID(ctx, id), a, name, args, &rec)
	rec.duration = h.now().Sub(start)
	rec.log(ctx, h.log)
	return result
}

func (h *Handler) call(ctx context.Context, a Approver, name string, raw json.RawMessage, rec *callRecord) *mcp.CallToolResult {
	if len(bytes.TrimSpace(raw)) == 0 || bytes.Equal(bytes.TrimSpace(raw), []byte("null")) {
		raw = json.RawMessage("{}")
	}
	if nestingExceeds(raw, MaxArgumentDepth) {
		rec.reject(DecisionInvalid, CodeInvalidArguments, "arguments nest too deeply")
		return toolError(CodeInvalidArguments, fmt.Sprintf("arguments must not nest more than %d levels deep", MaxArgumentDepth))
	}
	var args map[string]any
	if err := strictjson.Decode(raw, &args); err != nil || args == nil {
		rec.reject(DecisionInvalid, CodeInvalidArguments, "arguments are not a single JSON object without duplicate keys")
		return toolError(CodeInvalidArguments, "arguments must be a single JSON object without duplicate keys")
	}
	rec.args = slices.Sorted(maps.Keys(args))
	// Policy and connector get the arguments re-encoded from what was
	// decoded, so a parser that reads the raw bytes differently, such as
	// Python keeping a lone surrogate that Go reads as U+FFFD, cannot see
	// other values than those checked.
	raw, err := encodeArgs(args)
	if err != nil {
		rec.reject(DecisionInvalid, CodeInvalidArguments, "arguments cannot be re-encoded")
		return toolError(CodeInvalidArguments, "arguments cannot be re-encoded")
	}

	t, declared := h.tools[name]
	if declared {
		if err := t.schema.validate(args); err != nil {
			rec.reject(DecisionInvalid, CodeInvalidArguments, err.keywords...)
			return toolError(CodeInvalidArguments, "arguments do not match the input schema: "+err.Error())
		}
	}

	decision, err := h.policy.Evaluate(name, raw)
	if err != nil {
		rec.reject(DecisionInvalid, CodeInvalidArguments, "arguments rejected by policy decoder")
		return toolError(CodeInvalidArguments, err.Error())
	}
	if !decision.Allowed {
		rec.reject(DecisionDeny, CodePolicyDenied, decision.Reasons...)
		rec.violations = decision.Violations
		return toolError(CodePolicyDenied, "denied by the sat's policy: "+strings.Join(decision.Reasons, "; "))
	}
	// The token is taken before asking, so a call the human approves is
	// not then refused, and given back if the call is not approved.
	if h.limiter != nil {
		if ok, wait := h.limiter.take(); !ok {
			rec.reject(DecisionRateLimited, CodeRateLimited)
			return toolError(CodeRateLimited, fmt.Sprintf("rate limit of %d calls per minute exceeded; retry in %s", int(h.limiter.capacity), wait.Round(time.Second)))
		}
	}
	// The human approves args, and raw, which is forwarded, is their
	// encoding; neither changes after this point.
	if decision.RequireApproval {
		effect := ""
		if declared {
			effect = string(t.capability.Effect)
		}
		if res := h.approve(ctx, a, name, effect, args, rec); res != nil {
			if h.limiter != nil {
				h.limiter.refund()
			}
			return res
		}
	}
	rec.decision = DecisionAllow
	return h.execute(ctx, name, string(raw), rec)
}

func (h *Handler) execute(ctx context.Context, name, params string, rec *callRecord) *mcp.CallToolResult {
	// A call refreshes the token at most once: before calling the connector
	// if the token is about to expire, or else after the connector rejects it.
	var refreshErr error
	expiring, token := h.creds.expiring()
	if expiring {
		if refreshErr = h.creds.refreshFrom(ctx, token); refreshErr != nil {
			h.log.LogAttrs(ctx, slog.LevelWarn, "proactive token refresh failed",
				slog.String("request_id", rec.requestID),
				slog.String("error_code", h.creds.redact(refreshErrorCode(refreshErr))))
		} else {
			rec.refreshed = true
		}
	}

	creds, token := h.creds.current()
	result, err := h.exec.Execute(ctx, name, params, creds)
	var execErr *connectorclient.ExecuteError
	if errors.As(err, &execErr) && execErr.Code == connectorclient.CodeInvalidToken && h.creds.refreshable() && !rec.refreshed {
		if !expiring {
			refreshErr = h.creds.refreshFrom(ctx, token)
		}
		if refreshErr != nil {
			rec.fail(CodeRefreshFailed)
			rec.refreshError = h.creds.redact(refreshErrorCode(refreshErr))
			msg := "the connector rejected the access token and refreshing it failed"
			var be *backoffError
			if errors.As(refreshErr, &be) {
				msg = "the connector rejected the access token and " + be.Error()
			}
			return toolError(CodeRefreshFailed, msg)
		}
		rec.refreshed = true
		creds, _ = h.creds.current()
		result, err = h.exec.Execute(ctx, name, params, creds)
	}

	switch {
	case err == nil:
		rec.outcome = "ok"
		return &mcp.CallToolResult{Content: []mcp.Content{&mcp.TextContent{Text: result}}}
	case errors.As(err, &execErr):
		rec.fail(h.creds.redact(execErr.Code))
		return toolError(execErr.Code, h.creds.redact(execErr.Message))
	case errors.Is(err, context.DeadlineExceeded):
		rec.fail("TIMEOUT")
		return toolError("TIMEOUT", "the connector did not answer in time")
	case errors.Is(err, context.Canceled):
		rec.fail("CANCELED")
		return toolError("CANCELED", "the call was canceled")
	default:
		rec.fail(CodeConnectorError)
		return toolError(CodeConnectorError, "the connector call failed")
	}
}

func encodeArgs(args map[string]any) (json.RawMessage, error) {
	var buf bytes.Buffer
	enc := json.NewEncoder(&buf)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(args); err != nil {
		return nil, err
	}
	return bytes.TrimSuffix(buf.Bytes(), []byte("\n")), nil
}

// nestingExceeds reports whether raw nests objects and arrays more than max
// levels deep. It scans bytes without parsing, skipping string contents.
func nestingExceeds(raw []byte, max int) bool {
	depth := 0
	inString, escaped := false, false
	for _, b := range raw {
		switch {
		case inString:
			switch {
			case escaped:
				escaped = false
			case b == '\\':
				escaped = true
			case b == '"':
				inString = false
			}
		case b == '"':
			inString = true
		case b == '{' || b == '[':
			depth++
			if depth > max {
				return true
			}
		case b == '}' || b == ']':
			depth--
		}
	}
	return false
}

func toolError(code, msg string) *mcp.CallToolResult {
	return &mcp.CallToolResult{
		IsError: true,
		Content: []mcp.Content{&mcp.TextContent{Text: code + ": " + msg}},
	}
}

// maxLoggedName bounds a name taken from agent input, such as a tool or
// argument name, in a log line.
const maxLoggedName = 128

// maxLoggedArgs bounds how many argument names one log line lists.
const maxLoggedArgs = 64

// loggable makes agent-chosen text safe to log: valid UTF-8 and at most
// maxLoggedName bytes. The JSON handler escapes the rest.
func loggable(s string) string {
	s = strings.ToValidUTF8(s, "\uFFFD")
	if len(s) <= maxLoggedName {
		return s
	}
	cut := maxLoggedName
	for cut > 0 && !utf8.RuneStart(s[cut]) {
		cut--
	}
	return s[:cut] + "…"
}

func loggableNames(names []string) []string {
	out := make([]string, 0, min(len(names), maxLoggedArgs+1))
	for i, n := range names {
		if i == maxLoggedArgs {
			out = append(out, fmt.Sprintf("… %d more", len(names)-maxLoggedArgs))
			break
		}
		out = append(out, loggable(n))
	}
	return out
}

func newRequestID() string {
	var b [16]byte
	_, _ = rand.Read(b[:])
	return hex.EncodeToString(b[:])
}

// callRecord is the one log line written per call. It holds argument names
// and error codes, never argument values or connector messages.
type callRecord struct {
	requestID    string
	tool         string
	decision     string
	reasons      []string
	violations   []policy.Violation
	args         []string
	outcome      string
	errorCode    string
	refreshed    bool
	refreshError string
	approval     string
	approvalWait time.Duration
	duration     time.Duration
}

func (r *callRecord) reject(decision, code string, reasons ...string) {
	r.decision = decision
	r.outcome = "rejected"
	r.errorCode = code
	r.reasons = reasons
}

func (r *callRecord) fail(code string) {
	r.outcome = "error"
	r.errorCode = code
}

func (r *callRecord) log(ctx context.Context, l *slog.Logger) {
	attrs := []slog.Attr{
		slog.String("request_id", r.requestID),
		slog.String("tool", loggable(r.tool)),
		slog.String("decision", r.decision),
		slog.Any("args", loggableNames(r.args)),
		slog.String("outcome", r.outcome),
		slog.Int64("duration_ms", r.duration.Milliseconds()),
	}
	if len(r.reasons) > 0 {
		reasons := make([]string, len(r.reasons))
		for i, reason := range r.reasons {
			reasons[i] = loggable(reason)
		}
		attrs = append(attrs, slog.Any("reasons", reasons))
	}
	if len(r.violations) > 0 {
		violations := make([]map[string]string, len(r.violations))
		for i, v := range r.violations {
			violations[i] = map[string]string{"param": loggable(v.Param), "rule": v.Rule}
		}
		attrs = append(attrs, slog.Any("violations", violations))
	}
	if r.errorCode != "" {
		attrs = append(attrs, slog.String("error_code", r.errorCode))
	}
	if r.approval != "" {
		attrs = append(attrs, slog.String("approval", r.approval),
			slog.Int64("approval_ms", r.approvalWait.Milliseconds()))
	}
	if r.refreshed {
		attrs = append(attrs, slog.Bool("token_refreshed", true))
	}
	if r.refreshError != "" {
		attrs = append(attrs, slog.String("refresh_error", r.refreshError))
	}
	l.LogAttrs(ctx, slog.LevelInfo, "tool call", attrs...)
}
