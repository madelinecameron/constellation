package satruntime

import (
	"bytes"
	"context"
	"encoding/base64"
	"fmt"
	"net/http"
	"net/url"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"
	"unicode/utf8"

	"google.golang.org/protobuf/proto"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/connectorclient"
)

func TestCallAllowed(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	text, isErr := h.call(t, "demo.label_item", `{"id":"m1","label":"DONE"}`)
	if isErr {
		t.Fatalf("call failed: %s", text)
	}
	if text != `{"id":"m1","label":"DONE"}` {
		t.Errorf("result = %s, want the echoed parameters", text)
	}
	reqs := h.connector.Requests()
	if len(reqs) != 1 {
		t.Fatalf("connector got %d requests, want 1", len(reqs))
	}
	if got := reqs[0].GetToken().GetAccessToken(); got != accessOne {
		t.Errorf("connector got access token %q, want the credentials file's", got)
	}
	if reqs[0].GetRequestId() == "" {
		t.Error("connector got no request id")
	}
	rec := h.logs.lastCall(t)
	if rec["decision"] != DecisionAllow || rec["outcome"] != "ok" || rec["request_id"] != reqs[0].GetRequestId() {
		t.Errorf("log record = %v", rec)
	}
	if args, _ := rec["args"].([]any); !slices.Equal(args, []any{"id", "label"}) {
		t.Errorf("logged args = %v, want [id label]", rec["args"])
	}
}

func TestCallRejected(t *testing.T) {
	tests := []struct {
		name     string
		tool     string
		args     string
		code     string
		decision string
		message  string
	}{
		{"undeclared tool", "demo.send_message", `{"to":"x"}`, CodePolicyDenied, DecisionDeny, "not declared"},
		{"unknown tool", "nope.nothing", `{}`, CodePolicyDenied, DecisionDeny, "not declared"},
		{"schema type", "demo.list_items", `{"limit":"ten"}`, CodeInvalidArguments, DecisionInvalid, "/limit"},
		{"schema minimum", "demo.list_items", `{"limit":0}`, CodeInvalidArguments, DecisionInvalid, "/limit"},
		{"missing required", "demo.label_item", `{"id":"m1"}`, CodeInvalidArguments, DecisionInvalid, "label"},
		{"extra property", "demo.list_items", `{"query":"a","debug":true}`, CodeInvalidArguments, DecisionInvalid, "debug"},
		{"duplicate keys", "demo.label_item", `{"id":"m1","label":"DONE","label":"SPAM"}`, CodeInvalidArguments, DecisionInvalid, "duplicate"},
		{"not an object", "demo.list_items", `["a"]`, CodeInvalidArguments, DecisionInvalid, "JSON object"},
		{"trailing data", "demo.list_items", `{} {}`, CodeInvalidArguments, DecisionInvalid, "JSON object"},
		{"pin violation", "demo.label_item", `{"id":"m1","label":"SPAM"}`, CodePolicyDenied, DecisionDeny, "allowed list"},
		{"approval required", "demo.delete_item", `{"id":"m1"}`, CodeApprovalRequired, DecisionApprovalRequired, "requires approval"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			h := newHarness(t, harnessOptions{})
			text, isErr := h.call(t, tt.tool, tt.args)
			if !isErr {
				t.Fatalf("call succeeded: %s", text)
			}
			if !strings.HasPrefix(text, tt.code+": ") || !strings.Contains(text, tt.message) {
				t.Errorf("error = %q, want code %s mentioning %q", text, tt.code, tt.message)
			}
			if n := len(h.connector.Requests()); n != 0 {
				t.Errorf("connector got %d requests, want none", n)
			}
			rec := h.logs.lastCall(t)
			if rec["decision"] != tt.decision || rec["error_code"] != tt.code || rec["outcome"] != "rejected" {
				t.Errorf("log record = %v", rec)
			}
		})
	}
}

func TestCallEmptyArguments(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	for _, args := range []string{"", "null", "{}"} {
		if text, isErr := h.call(t, "demo.list_items", args); isErr {
			t.Errorf("args %q: %s", args, text)
		}
	}
	for _, r := range h.connector.Requests() {
		if r.GetParametersJson() != "{}" {
			t.Errorf("connector got parameters %q, want {}", r.GetParametersJson())
		}
	}
}

// The connector gets the arguments as the runtime decoded and checked
// them, so a lone surrogate, which Go reads as U+FFFD and Python keeps,
// cannot mean one thing to the policy and another to the connector.
func TestCallForwardsCheckedArguments(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	if text, isErr := h.call(t, "demo.list_items", `{ "query" : "a\ud800b", "limit": 2 }`); isErr {
		t.Fatalf("call failed: %s", text)
	}
	reqs := h.connector.Requests()
	if len(reqs) != 1 {
		t.Fatalf("connector got %d requests, want 1", len(reqs))
	}
	if got, want := reqs[0].GetParametersJson(), "{\"limit\":2,\"query\":\"a\uFFFDb\"}"; got != want {
		t.Errorf("connector got parameters %q, want %q", got, want)
	}
}

func TestPinViolationLogsNoValues(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	h.call(t, "demo.label_item", `{"id":"private-id","label":"VALUE-TO-HIDE"}`)
	logs := h.logs.String()
	for _, v := range []string{"VALUE-TO-HIDE", "private-id"} {
		if strings.Contains(logs, v) {
			t.Errorf("logs contain argument value %q:\n%s", v, logs)
		}
	}
	violations, _ := h.logs.lastCall(t)["violations"].([]any)
	if len(violations) != 1 {
		t.Fatalf("logged violations = %v, want one", violations)
	}
	if v, _ := violations[0].(map[string]any); v["param"] != "label" || v["rule"] != "in" {
		t.Errorf("logged violation = %v, want label/in", v)
	}
}

func TestAgentNamesLoggedSafely(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	long := strings.Repeat("é", 200)
	h.call(t, "demo."+long+"\xff", `{}`)
	rec := h.logs.lastCall(t)
	tool, _ := rec["tool"].(string)
	if len(tool) > maxLoggedName+len("…") || !strings.HasSuffix(tool, "…") || !utf8.ValidString(tool) {
		t.Errorf("logged tool = %q, want valid UTF-8 truncated to %d bytes", tool, maxLoggedName)
	}
	for _, r := range rec["reasons"].([]any) {
		if len(r.(string)) > maxLoggedName+len("…") {
			t.Errorf("logged reason is %d bytes", len(r.(string)))
		}
	}

	var args strings.Builder
	args.WriteString("{")
	for i := range 100 {
		if i > 0 {
			args.WriteString(",")
		}
		fmt.Fprintf(&args, `"%s%d":1`, strings.Repeat("k", 300), i)
	}
	args.WriteString("}")
	h.call(t, "demo.list_items", args.String())
	logged, _ := h.logs.lastCall(t)["args"].([]any)
	if len(logged) != maxLoggedArgs+1 || logged[maxLoggedArgs] != "… 36 more" {
		t.Errorf("logged %d args, last %v; want %d and a count of the rest", len(logged), logged[len(logged)-1], maxLoggedArgs+1)
	}
	if len(logged[0].(string)) > maxLoggedName+len("…") {
		t.Errorf("logged arg name is %d bytes", len(logged[0].(string)))
	}
}

func TestConnectorGetsOnlyAccessToken(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	if text, isErr := h.call(t, "demo.list_items", `{}`); isErr {
		t.Fatal(text)
	}
	req := h.connector.Requests()[0]
	if tok := req.GetToken(); tok.GetAccessToken() != accessOne || tok.GetTokenType() != "Bearer" {
		t.Errorf("token = %v, want the access token and type", tok)
	}
	if got := req.GetCredentials(); len(got) != 1 || got["tenant"] != "contoso-tenant" {
		t.Errorf("credentials = %v, want only tenant", got)
	}
	wire, err := proto.Marshal(req)
	if err != nil {
		t.Fatal(err)
	}
	for _, v := range []string{refreshValue, clientValue} {
		if bytes.Contains(wire, []byte(v)) {
			t.Errorf("ExecuteRequest carries %q", v)
		}
	}
}

func TestSchemaViolationLogsNoValues(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	h.call(t, "demo.list_items", `{"limit":"VALUE-TO-HIDE"}`)
	if logs := h.logs.String(); strings.Contains(logs, "VALUE-TO-HIDE") {
		t.Errorf("logs contain an argument value:\n%s", logs)
	}
}

func TestCallRateLimited(t *testing.T) {
	h := newHarness(t, harnessOptions{manifest: strings.Replace(demoManifest, "ratePerMinute: 60", "ratePerMinute: 2", 1)})
	for i := range 2 {
		if text, isErr := h.call(t, "demo.list_items", `{}`); isErr {
			t.Fatalf("call %d: %s", i, text)
		}
	}
	text, isErr := h.call(t, "demo.list_items", `{}`)
	if !isErr || !strings.HasPrefix(text, CodeRateLimited+": ") || !strings.Contains(text, "retry in 30s") {
		t.Fatalf("third call = %q, want a rate limit error", text)
	}
	if rec := h.logs.lastCall(t); rec["decision"] != DecisionRateLimited {
		t.Errorf("log record = %v", rec)
	}
	if text, isErr := h.call(t, "demo.label_item", `{"id":"m1","label":"SPAM"}`); !strings.HasPrefix(text, CodePolicyDenied) || !isErr {
		t.Errorf("denied call = %q; policy should be checked before the rate limit", text)
	}

	h.clock.advance(30 * time.Second)
	if text, isErr := h.call(t, "demo.list_items", `{}`); isErr {
		t.Errorf("call after refill: %s", text)
	}
	if n := len(h.connector.Requests()); n != 3 {
		t.Errorf("connector got %d requests, want 3", n)
	}
}

// invalidUntilRefreshed rejects the initial token like an upstream that
// revoked it.
func invalidUntilRefreshed(_ context.Context, req *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
	if req.GetToken().GetAccessToken() != accessTwo {
		return &connectorv1.ExecuteResponse{Error: &connectorv1.ExecuteError{
			Code:    connectorclient.CodeInvalidToken,
			Message: "upstream rejected Bearer " + req.GetToken().GetAccessToken(),
		}}, nil
	}
	return &connectorv1.ExecuteResponse{ResultJson: `{"ok":true}`}, nil
}

func TestCallRefreshesInvalidToken(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	h.connector.SetExecute(invalidUntilRefreshed)
	text, isErr := h.call(t, "demo.list_items", `{}`)
	if isErr || text != `{"ok":true}` {
		t.Fatalf("call = %q (error %v), want success after refresh", text, isErr)
	}
	if n := h.tokens.calls.Load(); n != 1 {
		t.Errorf("token endpoint called %d times, want 1", n)
	}
	reqs := h.connector.Requests()
	if len(reqs) != 2 || reqs[0].GetRequestId() != reqs[1].GetRequestId() {
		t.Fatalf("connector got %d requests, want one retry under the same request id", len(reqs))
	}
	if rec := h.logs.lastCall(t); rec["token_refreshed"] != true || rec["outcome"] != "ok" {
		t.Errorf("log record = %v", rec)
	}

	if _, isErr := h.call(t, "demo.list_items", `{}`); isErr {
		t.Error("second call failed")
	}
	if n := h.tokens.calls.Load(); n != 1 {
		t.Errorf("token endpoint called %d times after a second call, want the refreshed token kept", n)
	}
}

func TestCallRefreshOnlyOnce(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	h.connector.SetExecute(func(context.Context, *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
		return &connectorv1.ExecuteResponse{Error: &connectorv1.ExecuteError{Code: connectorclient.CodeInvalidToken, Message: "still invalid"}}, nil
	})
	text, isErr := h.call(t, "demo.list_items", `{}`)
	if !isErr || !strings.HasPrefix(text, connectorclient.CodeInvalidToken+": ") {
		t.Errorf("call = %q, want the connector's INVALID_TOKEN after one retry", text)
	}
	if n := len(h.connector.Requests()); n != 2 {
		t.Errorf("connector got %d requests, want 2", n)
	}
	if n := h.tokens.calls.Load(); n != 1 {
		t.Errorf("token endpoint called %d times, want 1", n)
	}
}

func TestCallRefreshFailure(t *testing.T) {
	h := newHarness(t, harnessOptions{tokens: &tokenEndpoint{
		status: 400,
		body:   `{"error":"invalid_grant","error_description":"Token has been expired or revoked."}`,
	}})
	h.connector.SetExecute(invalidUntilRefreshed)
	text, isErr := h.call(t, "demo.list_items", `{}`)
	if !isErr || !strings.HasPrefix(text, CodeRefreshFailed+": ") {
		t.Fatalf("call = %q, want %s", text, CodeRefreshFailed)
	}
	if n := len(h.connector.Requests()); n != 1 {
		t.Errorf("connector got %d requests, want no retry", n)
	}
	rec := h.logs.lastCall(t)
	if rec["error_code"] != CodeRefreshFailed || rec["refresh_error"] != "token_endpoint:invalid_grant" {
		t.Errorf("log record = %v", rec)
	}
}

func TestCallRefreshesBeforeExpiry(t *testing.T) {
	h := newHarness(t, harnessOptions{expiry: time.Date(2026, 11, 8, 12, 0, 30, 0, time.UTC)})
	h.connector.SetExecute(invalidUntilRefreshed)
	if text, isErr := h.call(t, "demo.list_items", `{}`); isErr {
		t.Fatalf("call failed: %s", text)
	}
	reqs := h.connector.Requests()
	if len(reqs) != 1 || reqs[0].GetToken().GetAccessToken() != accessTwo {
		t.Errorf("connector got %d requests, want one with the refreshed token", len(reqs))
	}
}

func TestProactiveRefreshFailureUsesCurrentToken(t *testing.T) {
	h := newHarness(t, harnessOptions{
		expiry: time.Date(2026, 11, 8, 12, 0, 30, 0, time.UTC),
		tokens: &tokenEndpoint{status: 503, body: "unavailable"},
	})
	if text, isErr := h.call(t, "demo.list_items", `{}`); isErr {
		t.Fatalf("call failed: %s", text)
	}
	if got := h.connector.Requests()[0].GetToken().GetAccessToken(); got != accessOne {
		t.Errorf("connector got %q, want the still-valid current token", got)
	}
	if len(h.logs.records(t, "proactive token refresh failed")) != 1 {
		t.Error("proactive refresh failure not logged")
	}
}

func TestRefreshBacksOffAfterFailure(t *testing.T) {
	h := newHarness(t, harnessOptions{tokens: &tokenEndpoint{
		status: 400,
		body:   `{"error":"invalid_grant"}`,
	}})
	h.connector.SetExecute(invalidUntilRefreshed)
	call := func(wantHits int32) {
		t.Helper()
		text, isErr := h.call(t, "demo.list_items", `{}`)
		if !isErr || !strings.HasPrefix(text, CodeRefreshFailed+": ") {
			t.Errorf("call = %q, want %s", text, CodeRefreshFailed)
		}
		if n := h.tokens.calls.Load(); n != wantHits {
			t.Errorf("token endpoint called %d times, want %d", n, wantHits)
		}
	}
	call(1)
	call(1)
	if text, _ := h.call(t, "demo.list_items", `{}`); !strings.Contains(text, "retry in 5s") {
		t.Errorf("call during backoff = %q, want when to retry", text)
	}
	if rec := h.logs.lastCall(t); rec["refresh_error"] != "backoff" {
		t.Errorf("log record = %v, want refresh_error backoff", rec)
	}
	h.clock.advance(5 * time.Second)
	call(2)
	h.clock.advance(5 * time.Second)
	call(2)
	h.clock.advance(5 * time.Second)
	call(3)
	for range 10 {
		h.clock.advance(refreshBackoffMax)
		h.call(t, "demo.list_items", `{}`)
	}
	hits := h.tokens.calls.Load()
	h.clock.advance(refreshBackoffMax)
	call(hits + 1)

	h.tokens.status = 0
	h.clock.advance(refreshBackoffMax)
	if text, isErr := h.call(t, "demo.list_items", `{}`); isErr {
		t.Errorf("call after the endpoint recovered = %q", text)
	}
}

func TestAtMostOneRefreshPerCall(t *testing.T) {
	expiring := time.Date(2026, 11, 8, 12, 0, 30, 0, time.UTC)
	t.Run("proactive refresh succeeded", func(t *testing.T) {
		h := newHarness(t, harnessOptions{expiry: expiring})
		h.connector.SetExecute(func(context.Context, *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
			return &connectorv1.ExecuteResponse{Error: &connectorv1.ExecuteError{Code: connectorclient.CodeInvalidToken, Message: "still invalid"}}, nil
		})
		text, isErr := h.call(t, "demo.list_items", `{}`)
		if !isErr || !strings.HasPrefix(text, connectorclient.CodeInvalidToken+": ") {
			t.Errorf("call = %q, want the connector's %s", text, connectorclient.CodeInvalidToken)
		}
		if n := h.tokens.calls.Load(); n != 1 {
			t.Errorf("token endpoint called %d times, want 1", n)
		}
	})
	t.Run("proactive refresh failed", func(t *testing.T) {
		h := newHarness(t, harnessOptions{expiry: expiring, tokens: &tokenEndpoint{status: 503, body: "unavailable"}})
		h.connector.SetExecute(invalidUntilRefreshed)
		text, isErr := h.call(t, "demo.list_items", `{}`)
		if !isErr || !strings.HasPrefix(text, CodeRefreshFailed+": ") {
			t.Errorf("call = %q, want %s", text, CodeRefreshFailed)
		}
		if n := h.tokens.calls.Load(); n != 1 {
			t.Errorf("token endpoint called %d times, want 1", n)
		}
	})
}

func TestConcurrentRefreshIsSingleFlight(t *testing.T) {
	h := newHarness(t, harnessOptions{tokens: &tokenEndpoint{delay: 50 * time.Millisecond}})
	h.connector.SetExecute(invalidUntilRefreshed)
	var wg sync.WaitGroup
	for range 10 {
		wg.Go(func() {
			if text, isErr := h.call(t, "demo.list_items", `{}`); isErr {
				t.Errorf("call failed: %s", text)
			}
		})
	}
	wg.Wait()
	if n := h.tokens.calls.Load(); n != 1 {
		t.Errorf("token endpoint called %d times, want 1", n)
	}
}

func TestCredentialsNeverLogged(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	h.connector.SetExecute(invalidUntilRefreshed)
	h.call(t, "demo.list_items", `{}`)

	h.connector.SetExecute(func(_ context.Context, req *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
		return &connectorv1.ExecuteResponse{Error: &connectorv1.ExecuteError{
			Code:    connectorclient.CodeUpstreamError,
			Message: "401 from upstream: token " + req.GetToken().GetAccessToken() + " refresh " + refreshValue + " client " + clientValue,
		}}, nil
	})
	text, isErr := h.call(t, "demo.list_items", `{}`)
	if !isErr {
		t.Fatal("call succeeded")
	}
	for _, v := range credentialValues {
		if strings.Contains(text, v) {
			t.Errorf("tool error carries credential %q: %s", v, text)
		}
	}
	if !strings.Contains(text, "[REDACTED]") {
		t.Errorf("tool error = %q, want credentials redacted", text)
	}

	failing := newHarness(t, harnessOptions{tokens: &tokenEndpoint{status: 400, body: "bad refresh " + refreshValue}})
	failing.connector.SetExecute(invalidUntilRefreshed)
	failing.call(t, "demo.list_items", `{}`)

	for _, logs := range []string{h.logs.String(), failing.logs.String()} {
		for _, v := range credentialValues {
			if strings.Contains(logs, v) {
				t.Errorf("logs contain credential %q:\n%s", v, logs)
			}
		}
	}
}

// rotatingTokens issues an access token with characters that URL encoding
// changes and a new refresh token.
var rotatingTokens = &tokenEndpoint{
	status: http.StatusOK,
	body:   `{"access_token":"fake/access+three","token_type":"Bearer","expires_in":3600,"refresh_token":"fake-refresh-rotated"}`,
}

func TestConnectorNeverGetsRotatedOutRefreshToken(t *testing.T) {
	h := newHarness(t, harnessOptions{tokens: rotatingTokens})
	h.connector.SetExecute(func(_ context.Context, req *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
		if req.GetToken().GetAccessToken() == accessOne {
			return &connectorv1.ExecuteResponse{Error: &connectorv1.ExecuteError{Code: connectorclient.CodeInvalidToken, Message: "revoked"}}, nil
		}
		return &connectorv1.ExecuteResponse{ResultJson: `{}`}, nil
	})
	for range 2 {
		if text, isErr := h.call(t, "demo.list_items", `{}`); isErr {
			t.Fatal(text)
		}
	}
	for _, req := range h.connector.Requests() {
		if got := req.GetCredentials(); len(got) != 1 || got["tenant"] != "contoso-tenant" {
			t.Errorf("credentials = %v, want only tenant", got)
		}
	}
}

func TestConnectorErrorsScrubEncodedSecrets(t *testing.T) {
	h := newHarness(t, harnessOptions{tokens: rotatingTokens})
	h.connector.SetExecute(invalidUntilRefreshed)
	h.call(t, "demo.list_items", `{}`)

	const access = "fake/access+three"
	leaks := []string{
		base64.StdEncoding.EncodeToString([]byte("user:" + access)),
		base64.URLEncoding.EncodeToString([]byte("x" + refreshValue)),
		base64.RawStdEncoding.EncodeToString([]byte(clientValue)),
		url.QueryEscape(access),
		url.PathEscape(access),
		access,
		accessOne,
		refreshValue,
		"fake-refresh-rotated",
	}
	h.connector.SetExecute(func(context.Context, *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
		return &connectorv1.ExecuteResponse{Error: &connectorv1.ExecuteError{
			Code:    connectorclient.CodeUpstreamError,
			Message: "upstream said: " + strings.Join(leaks, " | "),
		}}, nil
	})
	text, isErr := h.call(t, "demo.list_items", `{}`)
	if !isErr {
		t.Fatal("call succeeded")
	}
	for _, leak := range leaks {
		if strings.Contains(text, leak) {
			t.Errorf("tool error carries %q: %s", leak, text)
		}
	}
	if !strings.HasPrefix(text, connectorclient.CodeUpstreamError+": upstream said: ") {
		t.Errorf("tool error = %q, want the rest of the message kept", text)
	}
}

// TestRedactDoesNotWaitForCredentials checks that scrubbing a connector
// error, which takes time in proportion to its length, does not hold up
// calls waiting for the credentials or a token refresh.
func TestRedactDoesNotWaitForCredentials(t *testing.T) {
	s, err := newCredentialSource(nil, nil, time.Now)
	if err != nil {
		t.Fatal(err)
	}
	s.addSecret("fake-secret-value")
	s.mu.Lock()
	defer s.mu.Unlock()
	done := make(chan string, 1)
	go func() { done <- s.redact("said fake-secret-value") }()
	select {
	case got := <-done:
		if got != "said [REDACTED]" {
			t.Errorf("redact = %q", got)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("redact waited for the credentials lock")
	}
}

func nested(depth int) string {
	return strings.Repeat(`{"a":`, depth-1) + `{}` + strings.Repeat("}", depth-1)
}

func TestCallArgumentDepth(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	text, isErr := h.call(t, "demo.list_items", nested(MaxArgumentDepth))
	if strings.Contains(text, "nest") {
		t.Errorf("depth %d rejected for nesting: %s", MaxArgumentDepth, text)
	}
	if !isErr {
		t.Error("nested arguments passed the schema")
	}

	text, isErr = h.call(t, "demo.list_items", nested(MaxArgumentDepth+1))
	if !isErr || !strings.HasPrefix(text, CodeInvalidArguments+": ") || !strings.Contains(text, "nest") {
		t.Errorf("depth %d = %q, want a nesting error", MaxArgumentDepth+1, text)
	}

	deep := `{"query":"{{{{[[[[\\\"","x":` + strings.Repeat("[", 400_000) + strings.Repeat("]", 400_000) + `}`
	start := time.Now()
	text, isErr = h.call(t, "demo.list_items", deep)
	if !isErr || !strings.Contains(text, "nest") {
		t.Errorf("deep arguments = %.80q, want a nesting error", text)
	}
	if d := time.Since(start); d > time.Second {
		t.Errorf("rejecting %d bytes of nesting took %s", len(deep), d)
	}
	if n := len(h.connector.Requests()); n != 0 {
		t.Errorf("connector got %d requests, want none", n)
	}
}

func TestNestingExceeds(t *testing.T) {
	tests := []struct {
		raw  string
		max  int
		want bool
	}{
		{`{}`, 1, false},
		{`{"a":[]}`, 1, true},
		{`{"a":"[[[[{{{{"}`, 1, false},
		{`{"a":"\\\"[[["}`, 1, false},
		{`{"a":"\\"}`, 1, false},
		{`[[["]]]"]]]`, 3, false},
		{`[[[[]]]]`, 3, true},
	}
	for _, tt := range tests {
		if got := nestingExceeds([]byte(tt.raw), tt.max); got != tt.want {
			t.Errorf("nestingExceeds(%s, %d) = %v, want %v", tt.raw, tt.max, got, tt.want)
		}
	}
}
