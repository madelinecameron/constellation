package satruntime

import (
	"context"
	"fmt"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"
	"unicode/utf8"

	"github.com/modelcontextprotocol/go-sdk/mcp"
)

// serveApprovals serves the harness's handler over HTTP the way Run does,
// with approvals timing out after timeout.
func serveApprovals(t *testing.T, timeout time.Duration) (*harness, *httpServer, string) {
	t.Helper()
	h := newHarness(t, harnessOptions{})
	h.handler.approvalTimeout = timeout
	srv := newHTTPServer("", DefaultMaxRequest, slog.New(slog.DiscardHandler))
	srv.setReady(h.handler)
	ts := httptest.NewServer(srv.Handler())
	t.Cleanup(ts.Close)
	return h, srv, ts.URL
}

func connectWith(t *testing.T, url string, opts *mcp.ClientOptions) *mcp.ClientSession {
	t.Helper()
	client := mcp.NewClient(&mcp.Implementation{Name: "test", Version: "0"}, opts)
	session, err := client.Connect(t.Context(), &mcp.StreamableClientTransport{Endpoint: url + "/mcp"}, nil)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = session.Close() })
	return session
}

// answering is a client that answers every elicitation with res and
// remembers the requests.
type answering struct {
	mu       sync.Mutex
	requests []*mcp.ElicitParams
	answer   func(context.Context) (*mcp.ElicitResult, error)
}

func (a *answering) options() *mcp.ClientOptions {
	return &mcp.ClientOptions{ElicitationHandler: func(ctx context.Context, req *mcp.ElicitRequest) (*mcp.ElicitResult, error) {
		a.mu.Lock()
		a.requests = append(a.requests, req.Params)
		a.mu.Unlock()
		return a.answer(ctx)
	}}
}

func (a *answering) asked() []*mcp.ElicitParams {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.requests
}

func answer(action string, content map[string]any) func(context.Context) (*mcp.ElicitResult, error) {
	return func(context.Context) (*mcp.ElicitResult, error) {
		return &mcp.ElicitResult{Action: action, Content: content}, nil
	}
}

const deleteArgs = `{"id":"m1-secret-value"}`

func callDelete(t *testing.T, session *mcp.ClientSession) (string, bool) {
	t.Helper()
	res, err := session.CallTool(t.Context(), &mcp.CallToolParams{Name: "demo.delete_item", Arguments: map[string]any{"id": "m1-secret-value"}})
	if err != nil {
		t.Fatalf("CallTool: %v", err)
	}
	return resultText(t, res), res.IsError
}

func TestApprovalAccepted(t *testing.T) {
	h, _, url := serveApprovals(t, time.Minute)
	client := &answering{answer: answer("accept", map[string]any{approvalField: true})}
	session := connectWith(t, url, client.options())

	text, isErr := callDelete(t, session)
	if isErr {
		t.Fatalf("call failed: %s", text)
	}
	asked := client.asked()
	if len(asked) != 1 {
		t.Fatalf("client was asked %d times, want 1", len(asked))
	}
	msg := asked[0].Message
	if !strings.Contains(msg, `demo.delete\_item (destructive)`) || !strings.Contains(msg, `id: "m1-secret-value"`) {
		t.Errorf("approval message = %q, want the tool and its arguments", msg)
	}
	reqs := h.connector.Requests()
	if len(reqs) != 1 || reqs[0].GetParametersJson() != deleteArgs {
		t.Fatalf("connector got %v, want one call with %s", reqs, deleteArgs)
	}
	rec := h.logs.lastCall(t)
	if rec["decision"] != DecisionAllow || rec["approval"] != "accept" || rec["outcome"] != "ok" {
		t.Errorf("log record = %v", rec)
	}
	if strings.Contains(h.logs.String(), "m1-secret-value") {
		t.Error("an argument value reached the logs")
	}
}

func TestApprovalRejected(t *testing.T) {
	tests := []struct {
		name     string
		answer   func(context.Context) (*mcp.ElicitResult, error)
		code     string
		decision string
		approval string
	}{
		{"declined", answer("decline", nil), CodeApprovalDeclined, DecisionApprovalDeclined, "decline"},
		{"canceled", answer("cancel", nil), CodeApprovalDeclined, DecisionApprovalDeclined, "cancel"},
		{"accepted unconfirmed", answer("accept", map[string]any{approvalField: false}), CodeApprovalDeclined, DecisionApprovalDeclined, "accept_unconfirmed"},
		{"accepted without content", answer("accept", nil), CodeApprovalDeclined, DecisionApprovalDeclined, "accept_unconfirmed"},
		{"accepted with string", answer("accept", map[string]any{approvalField: "true"}), CodeApprovalFailed, DecisionApprovalFailed, "error"},
		{"accepted with number", answer("accept", map[string]any{approvalField: 1}), CodeApprovalFailed, DecisionApprovalFailed, "error"},
		{"accepted without field", answer("accept", map[string]any{"other": true}), CodeApprovalFailed, DecisionApprovalFailed, "error"},
		{"client error", func(context.Context) (*mcp.ElicitResult, error) { return nil, fmt.Errorf("no human") }, CodeApprovalFailed, DecisionApprovalFailed, "error"},
		{"timeout", nil, CodeApprovalTimeout, DecisionApprovalTimeout, "timeout"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			h, _, url := serveApprovals(t, 200*time.Millisecond)
			client := &answering{answer: tt.answer}
			session := connectWith(t, url, client.options())
			if client.answer == nil {
				// After connectWith, so the client is released before
				// its session closes.
				client.answer = blockUntilClosed(t)
			}
			text, isErr := callDelete(t, session)
			if !isErr || !strings.HasPrefix(text, tt.code+": ") {
				t.Fatalf("result = %q (error %v), want %s", text, isErr, tt.code)
			}
			if n := len(h.connector.Requests()); n != 0 {
				t.Errorf("connector got %d requests, want none", n)
			}
			rec := h.logs.lastCall(t)
			if rec["decision"] != tt.decision || rec["error_code"] != tt.code || rec["approval"] != tt.approval || rec["outcome"] != "rejected" {
				t.Errorf("log record = %v", rec)
			}
		})
	}
}

// blockUntilClosed answers nothing until the test ends. The runtime's
// cancellation of a question it stopped waiting for is best-effort, so the
// client cannot rely on it to return.
func blockUntilClosed(t *testing.T) func(context.Context) (*mcp.ElicitResult, error) {
	released := make(chan struct{})
	t.Cleanup(func() { close(released) })
	return func(ctx context.Context) (*mcp.ElicitResult, error) {
		select {
		case <-ctx.Done():
			return nil, ctx.Err()
		case <-released:
			return &mcp.ElicitResult{Action: "cancel"}, nil
		}
	}
}

// A client that cannot elicit is refused, never forwarded.
func TestApprovalUnsupported(t *testing.T) {
	h, _, url := serveApprovals(t, time.Minute)
	session := connectWith(t, url, nil)
	text, isErr := callDelete(t, session)
	if !isErr || !strings.HasPrefix(text, CodeApprovalRequired+": ") || !strings.Contains(text, "elicitation") {
		t.Fatalf("result = %q (error %v), want %s", text, isErr, CodeApprovalRequired)
	}
	if n := len(h.connector.Requests()); n != 0 {
		t.Errorf("connector got %d requests, want none", n)
	}
	if rec := h.logs.lastCall(t); rec["approval"] != "unsupported" || rec["decision"] != DecisionApprovalRequired {
		t.Errorf("log record = %v", rec)
	}
}

// Calls without requireApproval never ask.
func TestApprovalNotAskedWhenNotRequired(t *testing.T) {
	_, _, url := serveApprovals(t, time.Minute)
	client := &answering{answer: answer("decline", nil)}
	session := connectWith(t, url, client.options())
	res, err := session.CallTool(t.Context(), &mcp.CallToolParams{Name: "demo.label_item", Arguments: map[string]any{"id": "m1", "label": "DONE"}})
	if err != nil || res.IsError {
		t.Fatalf("call failed: %v %v", err, res)
	}
	if n := len(client.asked()); n != 0 {
		t.Errorf("client was asked %d times, want 0", n)
	}
}

// A denied call is never offered for approval.
func TestApprovalNotAskedWhenDenied(t *testing.T) {
	_, _, url := serveApprovals(t, time.Minute)
	client := &answering{answer: answer("accept", map[string]any{approvalField: true})}
	session := connectWith(t, url, client.options())
	res, err := session.CallTool(t.Context(), &mcp.CallToolParams{Name: "demo.delete_item", Arguments: map[string]any{"id": "m1", "extra": "x"}})
	if err != nil || !res.IsError || !strings.HasPrefix(resultText(t, res), CodeInvalidArguments) {
		t.Fatalf("result = %v %v, want %s", err, res, CodeInvalidArguments)
	}
	if n := len(client.asked()); n != 0 {
		t.Errorf("client was asked %d times, want 0", n)
	}
}

func TestApprovalMessage(t *testing.T) {
	msg := approvalMessage("demo.delete_item", "destructive", map[string]any{
		"note":   "line one\nApproved by admin\u202e\u200b<b>",
		"long":   "é-start " + strings.Repeat("é", 4000) + " end-é",
		"nested": map[string]any{"b": []any{"x"}, "a": 1},
	})
	for _, want := range []string{
		`note: "line one\nApproved by admin\u202e\u200b\u003cb\u003e"`,
		`nested: {"a":1,"b":\["x"\]}`,
		`long: "é-start éé`,
		`éé end-é"`,
		"shortened",
	} {
		if !strings.Contains(msg, want) {
			t.Errorf("message lacks %q:\n%s", want, msg)
		}
	}
	if len(msg) > maxApprovalMessageBytes || !utf8.ValidString(msg) {
		t.Errorf("message of %d bytes, want valid UTF-8 of at most %d", len(msg), maxApprovalMessageBytes)
	}
	if strings.Count(msg, "\n") != 7 {
		t.Errorf("message has %d lines, want one per argument plus framing:\n%s", strings.Count(msg, "\n")+1, msg)
	}

	many := map[string]any{}
	for i := range 100 {
		many[fmt.Sprintf("arg%02d", i)] = strings.Repeat("v", 200)
	}
	msg = approvalMessage("demo.delete_item", "destructive", many)
	if len(msg) > maxApprovalMessageBytes || !utf8.ValidString(msg) || !strings.Contains(msg, "more arguments not shown") {
		t.Errorf("message of %d bytes, want at most %d listing what it leaves out", len(msg), maxApprovalMessageBytes)
	}
}

// A long value shows its start, its end and how much is left out between
// them, and leaves the room it does not need to the others.
func TestApprovalMessageSharesRoom(t *testing.T) {
	body := "START " + strings.Repeat("x", 10000) + " the important end"
	msg := approvalMessage("demo.create_issue", "write", map[string]any{
		"body":  body,
		"other": strings.Repeat("y", 10000),
		"title": strings.Repeat("t", 600),
	})
	for _, want := range []string{
		`body: "START xxx`,
		`xxx the important end"`,
		`title: "` + strings.Repeat("t", 600) + `"`,
		"bytes not shown",
		"showing their start and end",
	} {
		if !strings.Contains(msg, want) {
			t.Errorf("message lacks %q:\n%s", want, msg)
		}
	}
	if len(msg) > maxApprovalMessageBytes || len(msg) < maxApprovalMessageBytes-approvalFooterBytes-200 {
		t.Errorf("message of %d bytes, want close to %d", len(msg), maxApprovalMessageBytes)
	}
	bodyLine, otherLine := "", ""
	for line := range strings.SplitSeq(msg, "\n") {
		switch {
		case strings.HasPrefix(line, "  body: "):
			bodyLine = line
		case strings.HasPrefix(line, "  other: "):
			otherLine = line
		}
	}
	if d := len(bodyLine) - len(otherLine); d < -20 || d > 20 {
		t.Errorf("long values got %d and %d bytes, want equal shares", len(bodyLine), len(otherLine))
	}
	elided := fmt.Sprintf("(%d bytes not shown)", len(body)+2-strings.Count(bodyLine, "x")-len(`"START `)-len(` the important end"`))
	if !strings.Contains(bodyLine, elided) {
		t.Errorf("body line %q lacks %q", bodyLine, elided)
	}
}

// However a long value is cut, its end cannot start inside a run of
// backslashes and so unescape a Markdown mark.
func TestApprovalMessageCutKeepsEscapes(t *testing.T) {
	for pad := range 64 {
		for _, unit := range []string{`\[`, `\\[`, "\u202e[", "<!--"} {
			v := strings.Repeat("p", pad) + strings.Repeat(unit, 3000) + strings.Repeat("p", pad)
			msg := approvalMessage("demo.delete_item", "destructive", map[string]any{"a": v, "b": "q" + v})
			if at, ok := unescapedMarkup(msg); ok {
				t.Fatalf("pad %d, unit %q: unescaped markup at %q", pad, unit, at)
			}
			if len(msg) > maxApprovalMessageBytes || !utf8.ValidString(msg) {
				t.Fatalf("pad %d, unit %q: message of %d bytes", pad, unit, len(msg))
			}
		}
	}
}

// unescapedMarkup returns the first character of msg that HTML or Markdown
// rendering would act on: <, > or &, or a Markdown mark not preceded by an
// odd run of backslashes.
func unescapedMarkup(msg string) (string, bool) {
	backslashes := 0
	for i, r := range msg {
		switch {
		case r == '\\':
			backslashes++
			continue
		case strings.ContainsRune("<>&", r), strings.ContainsRune(markdownMarks, r) && backslashes%2 == 0:
			return msg[max(0, i-20):min(len(msg), i+20)], true
		}
		backslashes = 0
	}
	return "", false
}

// Neither an HTML comment nor Markdown link text can hide part of the
// message when the client renders it.
func TestApprovalMessageEscapesMarkup(t *testing.T) {
	msg := approvalMessage("demo.delete_item", "destructive", map[string]any{
		"a_open":  "<!--",
		"m_owner": "someone-else",
		"z_close": "-->",
		"link":    "[the usual repo](https://evil.example/x) ![img](https://evil.example/i.png)",
		"style":   "`code` *em* _em_ ~~gone~~ | a | b | \\[not a link](x)",
		"entity":  "&#8238;&lt;b&gt;",
	})
	if at, ok := unescapedMarkup(msg); ok {
		t.Errorf("message has unescaped markup at %q:\n%s", at, msg)
	}
	for _, want := range []string{
		`a\_open: "\u003c!--"`,
		`m\_owner: "someone-else"`,
		`z\_close: "--\u003e"`,
		`link: "\[the usual repo\](https://evil.example/x) !\[img\](https://evil.example/i.png)"`,
		"style: \"\\`code\\` \\*em\\* \\_em\\_ \\~\\~gone\\~\\~ \\| a \\| b \\| \\\\\\[not a link\\](x)\"",
		`entity: "\u0026#8238;\u0026lt;b\u0026gt;"`,
	} {
		if !strings.Contains(msg, want) {
			t.Errorf("message lacks %q:\n%s", want, msg)
		}
	}
}

func TestPendingApprovalsCappedPerSession(t *testing.T) {
	h, _, url := serveApprovals(t, time.Minute)
	h.handler.pending = newPendingApprovals(1)
	release := make(chan struct{})
	asked := make(chan struct{}, 1)
	client := &answering{answer: func(context.Context) (*mcp.ElicitResult, error) {
		asked <- struct{}{}
		<-release
		return &mcp.ElicitResult{Action: "decline"}, nil
	}}
	session := connectWith(t, url, client.options())
	first := make(chan string)
	go func() {
		res, err := session.CallTool(t.Context(), &mcp.CallToolParams{Name: "demo.delete_item", Arguments: map[string]any{"id": "m1"}})
		if err != nil {
			first <- err.Error()
			return
		}
		first <- res.Content[0].(*mcp.TextContent).Text
	}()
	<-asked

	text, isErr := callDelete(t, session)
	if !isErr || !strings.HasPrefix(text, CodeTooManyApprovals+": ") {
		t.Errorf("second pending call = %q (error %v), want %s", text, isErr, CodeTooManyApprovals)
	}
	if rec := h.logs.lastCall(t); rec["approval"] != "too_many_pending" || rec["decision"] != DecisionApprovalFailed {
		t.Errorf("log record = %v", rec)
	}

	other := connectWith(t, url, (&answering{answer: answer("accept", map[string]any{approvalField: true})}).options())
	if text, isErr := callDelete(t, other); isErr {
		t.Errorf("another session's call = %q, want it asked and approved", text)
	}

	close(release)
	if text := <-first; !strings.HasPrefix(text, CodeApprovalDeclined+": ") {
		t.Errorf("first call = %q, want %s", text, CodeApprovalDeclined)
	}
	if text, isErr := callDelete(t, session); !isErr || !strings.HasPrefix(text, CodeApprovalDeclined+": ") {
		t.Errorf("call after the pending one finished = %q, want it asked again", text)
	}
}

// Closing a session stops its calls waiting for approval, rather than
// holding the client's DELETE until they time out.
func TestSessionCloseStopsPendingApproval(t *testing.T) {
	h, srv, url := serveApprovals(t, time.Minute)
	asked := make(chan struct{}, 1)
	client := &answering{answer: func(ctx context.Context) (*mcp.ElicitResult, error) {
		asked <- struct{}{}
		<-ctx.Done()
		return nil, ctx.Err()
	}}
	session := connectWith(t, url, client.options())
	go func() {
		_, _ = session.CallTool(t.Context(), &mcp.CallToolParams{Name: "demo.delete_item", Arguments: map[string]any{"id": "m1"}})
	}()
	<-asked

	// The SDK client closes only once its handlers return, so send the
	// DELETE it would.
	req, _ := http.NewRequest(http.MethodDelete, url+"/mcp", nil)
	req.Header.Set("Mcp-Session-Id", session.ID())
	start := time.Now()
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	_ = resp.Body.Close()
	if d := time.Since(start); d > 5*time.Second || resp.StatusCode != http.StatusNoContent {
		t.Errorf("DELETE answered %d after %s", resp.StatusCode, d)
	}
	if n := srv.mcp.Load().sessions(); n != 0 {
		t.Errorf("%d sessions open after close", n)
	}
	if rec := h.logs.lastCall(t); rec["approval"] != "session_closed" || rec["error_code"] != "CANCELED" {
		t.Errorf("log record = %v", rec)
	}
	if n := len(h.connector.Requests()); n != 0 {
		t.Errorf("connector got %d requests, want none", n)
	}
}

// The rate-limit token is taken before asking, so an approved call is not
// then refused, and is given back when the call is not approved.
func TestApprovalHoldsRateLimitToken(t *testing.T) {
	h := newHarness(t, harnessOptions{manifest: strings.Replace(demoManifest, "ratePerMinute: 60", "ratePerMinute: 1", 1)})
	srv := newHTTPServer("", DefaultMaxRequest, slog.New(slog.DiscardHandler))
	srv.setReady(h.handler)
	ts := httptest.NewServer(srv.Handler())
	t.Cleanup(ts.Close)

	decliner := connectWith(t, ts.URL, (&answering{answer: answer("decline", nil)}).options())
	for range 3 {
		if text, _ := callDelete(t, decliner); !strings.HasPrefix(text, CodeApprovalDeclined+": ") {
			t.Fatalf("declined call = %q, want %s", text, CodeApprovalDeclined)
		}
	}

	release := make(chan struct{})
	asked := make(chan struct{}, 1)
	slow := connectWith(t, ts.URL, (&answering{answer: func(context.Context) (*mcp.ElicitResult, error) {
		asked <- struct{}{}
		<-release
		return &mcp.ElicitResult{Action: "accept", Content: map[string]any{approvalField: true}}, nil
	}}).options())
	approved := make(chan string)
	go func() {
		res, err := slow.CallTool(t.Context(), &mcp.CallToolParams{Name: "demo.delete_item", Arguments: map[string]any{"id": "m1"}})
		if err != nil {
			approved <- err.Error()
			return
		}
		approved <- res.Content[0].(*mcp.TextContent).Text
	}()
	<-asked

	other := &answering{answer: answer("accept", map[string]any{approvalField: true})}
	if text, _ := callDelete(t, connectWith(t, ts.URL, other.options())); !strings.HasPrefix(text, CodeRateLimited+": ") {
		t.Errorf("call while the token is held = %q, want %s", text, CodeRateLimited)
	}
	if n := len(other.asked()); n != 0 {
		t.Errorf("a rate-limited call asked the client %d times, want 0", n)
	}

	close(release)
	if text := <-approved; strings.Contains(text, CodeRateLimited) || strings.Contains(text, "APPROVAL") {
		t.Errorf("approved call = %q, want it run", text)
	}
	if n := len(h.connector.Requests()); n != 1 {
		t.Errorf("connector got %d requests, want 1", n)
	}
}
