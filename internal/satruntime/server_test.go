package satruntime

import (
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"os"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"github.com/madelinecameron/constellation/internal/manifest"
)

type bearerTransport struct{ bearer string }

func (b bearerTransport) RoundTrip(r *http.Request) (*http.Response, error) {
	r = r.Clone(r.Context())
	r.Header.Set("Authorization", "Bearer "+b.bearer)
	return http.DefaultTransport.RoundTrip(r)
}

// serveMCP serves the harness's handler over HTTP the way Run does.
func serveMCP(t *testing.T, bearer string) (*harness, string) {
	t.Helper()
	h := newHarness(t, harnessOptions{})
	srv := newHTTPServer(bearer, DefaultMaxRequest, slog.New(slog.DiscardHandler))
	srv.setReady(h.handler)
	ts := httptest.NewServer(srv.Handler())
	t.Cleanup(ts.Close)
	return h, ts.URL
}

func connectMCP(t *testing.T, url, bearer string) (*mcp.ClientSession, error) {
	t.Helper()
	httpClient := &http.Client{}
	if bearer != "" {
		httpClient.Transport = bearerTransport{bearer}
	}
	client := mcp.NewClient(&mcp.Implementation{Name: "test", Version: "0"}, nil)
	session, err := client.Connect(t.Context(), &mcp.StreamableClientTransport{Endpoint: url + "/mcp", HTTPClient: httpClient}, nil)
	if err == nil {
		t.Cleanup(func() { _ = session.Close() })
	}
	return session, err
}

func TestDestructivePrefixMatchesPythonSDK(t *testing.T) {
	src, err := os.ReadFile("../../sdk/python/constellation_connector/servicer.py")
	if err != nil {
		t.Fatal(err)
	}
	if want := `_DESTRUCTIVE_PREFIX = "` + manifest.DestructivePrefix + `"`; !strings.Contains(string(src), want) {
		t.Errorf("servicer.py does not contain %s", want)
	}
}

func TestMCPListTools(t *testing.T) {
	_, url := serveMCP(t, "")
	session, err := connectMCP(t, url, "")
	if err != nil {
		t.Fatal(err)
	}
	res, err := session.ListTools(t.Context(), nil)
	if err != nil {
		t.Fatal(err)
	}
	var names []string
	byName := map[string]*mcp.Tool{}
	for _, tool := range res.Tools {
		names = append(names, tool.Name)
		byName[tool.Name] = tool
	}
	if want := []string{"demo.delete_item", "demo.label_item", "demo.list_items"}; !slices.Equal(names, want) {
		t.Fatalf("tools = %v, want %v", names, want)
	}

	read, write, destructive := byName["demo.list_items"], byName["demo.label_item"], byName["demo.delete_item"]
	for tool, want := range map[*mcp.Tool]string{
		read:        "List items.",
		write:       "Label an item.",
		destructive: manifest.DestructivePrefix + "Delete an item.",
	} {
		if tool.Description != want {
			t.Errorf("%s description = %q, want %q", tool.Name, tool.Description, want)
		}
	}
	if a := read.Annotations; a == nil || !a.ReadOnlyHint {
		t.Errorf("read annotations = %+v, want readOnlyHint", a)
	}
	if a := write.Annotations; a == nil || a.ReadOnlyHint || a.DestructiveHint == nil || *a.DestructiveHint {
		t.Errorf("write annotations = %+v, want readOnlyHint false, destructiveHint false", a)
	}
	if a := destructive.Annotations; a == nil || a.DestructiveHint == nil || !*a.DestructiveHint {
		t.Errorf("destructive annotations = %+v, want destructiveHint true", a)
	}

	schema, err := json.Marshal(read.InputSchema)
	if err != nil {
		t.Fatal(err)
	}
	var doc map[string]any
	if err := json.Unmarshal(schema, &doc); err != nil {
		t.Fatal(err)
	}
	props, _ := doc["properties"].(map[string]any)
	if doc["type"] != "object" || doc["additionalProperties"] != false || props["limit"] == nil {
		t.Errorf("input schema = %s, want the connector's schema, closed", schema)
	}
}

func TestMCPCallTool(t *testing.T) {
	h, url := serveMCP(t, "")
	session, err := connectMCP(t, url, "")
	if err != nil {
		t.Fatal(err)
	}
	tests := []struct {
		name    string
		tool    string
		args    any
		isError bool
		text    string
	}{
		{"allowed", "demo.label_item", map[string]any{"id": "m1", "label": "INBOX"}, false, `{"id":"m1","label":"INBOX"}`},
		{"pin violation", "demo.label_item", map[string]any{"id": "m1", "label": "SPAM"}, true, CodePolicyDenied},
		{"undeclared", "demo.send_message", map[string]any{"to": "x"}, true, CodePolicyDenied},
		{"duplicate keys", "demo.label_item", json.RawMessage(`{"id":"m1","label":"INBOX","label":"SPAM"}`), true, CodeInvalidArguments},
		{"extra property", "demo.list_items", map[string]any{"extra": 1}, true, CodeInvalidArguments},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			res, err := session.CallTool(t.Context(), &mcp.CallToolParams{Name: tt.tool, Arguments: tt.args})
			if err != nil {
				t.Fatalf("CallTool: %v", err)
			}
			text := resultText(t, res)
			if res.IsError != tt.isError || !strings.HasPrefix(text, tt.text) {
				t.Errorf("result = %q (error %v), want %q (error %v)", text, res.IsError, tt.text, tt.isError)
			}
		})
	}
	if n := len(h.connector.Requests()); n != 1 {
		t.Errorf("connector got %d requests, want only the allowed call", n)
	}
	if n := len(h.logs.records(t, "tool call")); n != len(tests) {
		t.Errorf("logged %d calls, want %d", n, len(tests))
	}
}

func TestMCPBearerAuth(t *testing.T) {
	const bearer = testBearer
	_, url := serveMCP(t, bearer)

	if _, err := connectMCP(t, url, ""); err == nil {
		t.Error("connected without a bearer")
	}
	if _, err := connectMCP(t, url, "wrong-bearer"); err == nil {
		t.Error("connected with the wrong bearer")
	}
	session, err := connectMCP(t, url, bearer)
	if err != nil {
		t.Fatalf("connect with bearer: %v", err)
	}
	if _, err := session.ListTools(t.Context(), nil); err != nil {
		t.Errorf("ListTools: %v", err)
	}

	resp, err := http.Get(url + "/healthz")
	if err != nil {
		t.Fatal(err)
	}
	_ = resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		t.Errorf("/healthz without a bearer = %d, want 200", resp.StatusCode)
	}
	resp, err = http.Post(url+"/mcp", "application/json", strings.NewReader(`{}`))
	if err != nil {
		t.Fatal(err)
	}
	_ = resp.Body.Close()
	if resp.StatusCode != http.StatusUnauthorized || !strings.HasPrefix(resp.Header.Get("WWW-Authenticate"), "Bearer") {
		t.Errorf("/mcp without a bearer = %d %q, want 401 with a Bearer challenge", resp.StatusCode, resp.Header.Get("WWW-Authenticate"))
	}
}

func TestMCPRequestBodyCap(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	srv := newHTTPServer("", 4096, slog.New(slog.DiscardHandler))
	srv.setReady(h.handler)
	ts := httptest.NewServer(srv.Handler())
	t.Cleanup(ts.Close)

	session, err := connectMCP(t, ts.URL, "")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := session.CallTool(t.Context(), &mcp.CallToolParams{Name: "demo.list_items", Arguments: map[string]any{"query": "small"}}); err != nil {
		t.Errorf("small call: %v", err)
	}
	_, err = session.CallTool(t.Context(), &mcp.CallToolParams{Name: "demo.list_items", Arguments: map[string]any{"query": strings.Repeat("x", 8192)}})
	if err == nil {
		t.Error("oversized call succeeded")
	}

	body := `{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{"pad":"` + strings.Repeat("x", 8192) + `"}}`
	for _, chunked := range []bool{false, true} {
		req, _ := http.NewRequest(http.MethodPost, ts.URL+"/mcp", strings.NewReader(body))
		if chunked {
			req.ContentLength = -1
		}
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("Accept", "application/json, text/event-stream")
		resp, err := http.DefaultClient.Do(req)
		if err != nil {
			t.Fatal(err)
		}
		_ = resp.Body.Close()
		if resp.StatusCode != http.StatusRequestEntityTooLarge {
			t.Errorf("chunked=%v: status %d, want 413", chunked, resp.StatusCode)
		}
	}
	if n := len(h.connector.Requests()); n != 1 {
		t.Errorf("connector got %d requests, want only the small call", n)
	}
}

// A connection that never finishes its body, or idles between requests,
// must not hold a goroutine and a descriptor forever.
func TestHTTPServerTimeouts(t *testing.T) {
	srv := newServer(http.NotFoundHandler())
	if srv.ReadHeaderTimeout <= 0 || srv.ReadTimeout <= 0 || srv.IdleTimeout <= 0 {
		t.Errorf("timeouts: header %s, read %s, idle %s; want all set", srv.ReadHeaderTimeout, srv.ReadTimeout, srv.IdleTimeout)
	}
	if srv.WriteTimeout != 0 {
		t.Errorf("write timeout %s would cut off slow tool calls", srv.WriteTimeout)
	}
}

// Anyone who can reach the port can send unauthorized requests, so they
// must not be able to flood the log.
func TestUnauthorizedLogRateLimited(t *testing.T) {
	logs := &syncBuffer{}
	clock := &fakeClock{t: time.Date(2026, 11, 8, 12, 0, 0, 0, time.UTC)}
	srv := newHTTPServer(testBearer, DefaultMaxRequest, slog.New(slog.NewJSONHandler(logs, nil)))
	srv.now = clock.now
	ts := httptest.NewServer(srv.Handler())
	t.Cleanup(ts.Close)
	post := func() {
		resp, err := http.Post(ts.URL+"/mcp", "application/json", strings.NewReader(`{}`))
		if err != nil {
			t.Fatal(err)
		}
		_ = resp.Body.Close()
		if resp.StatusCode != http.StatusUnauthorized {
			t.Fatalf("status %d, want 401", resp.StatusCode)
		}
	}
	for range 20 {
		post()
	}
	if n := len(logs.records(t, "unauthorized mcp request")); n != 1 {
		t.Fatalf("logged %d unauthorized requests in one window, want 1", n)
	}
	clock.advance(unauthorizedLogEvery)
	post()
	recs := logs.records(t, "unauthorized mcp request")
	if len(recs) != 2 || recs[1]["suppressed"] != float64(19) {
		t.Errorf("records = %v, want a second one reporting 19 suppressed", recs)
	}
}

func TestSessionCap(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	srv := newHTTPServer("", DefaultMaxRequest, slog.New(slog.DiscardHandler))
	srv.maxSessions = 2
	srv.setReady(h.handler)
	ts := httptest.NewServer(srv.Handler())
	t.Cleanup(ts.Close)
	url := ts.URL
	connect := func() (*mcp.ClientSession, error) {
		client := mcp.NewClient(&mcp.Implementation{Name: "test", Version: "0"}, nil)
		s, err := client.Connect(t.Context(), &mcp.StreamableClientTransport{Endpoint: url + "/mcp"}, nil)
		if err == nil {
			t.Cleanup(func() { _ = s.Close() })
		}
		return s, err
	}
	first, err := connect()
	if err != nil {
		t.Fatal(err)
	}
	if _, err := connect(); err != nil {
		t.Fatal(err)
	}
	if _, err := connect(); err == nil {
		t.Fatal("opened a third session over the cap of 2")
	}
	if _, err := first.ListTools(t.Context(), nil); err != nil {
		t.Errorf("open session stopped working: %v", err)
	}
	_ = first.Close()
	if _, err := connect(); err != nil {
		t.Fatalf("closing a session did not free its slot: %v", err)
	}
}

func TestSessionIdleExpiry(t *testing.T) {
	h := newHarness(t, harnessOptions{})
	srv := newHTTPServer("", DefaultMaxRequest, slog.New(slog.DiscardHandler))
	srv.sessionIdle = 100 * time.Millisecond
	srv.setReady(h.handler)
	ts := httptest.NewServer(srv.Handler())
	t.Cleanup(ts.Close)

	session, err := connectMCP(t, ts.URL, "")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := session.ListTools(t.Context(), nil); err != nil {
		t.Fatal(err)
	}
	open := func() int {
		n := 0
		for range srv.mcp.Load().server.Sessions() {
			n++
		}
		return n
	}
	deadline := time.Now().Add(5 * time.Second)
	for open() > 0 && time.Now().Before(deadline) {
		time.Sleep(20 * time.Millisecond)
	}
	if n := open(); n != 0 {
		t.Fatalf("%d sessions still open after the idle timeout", n)
	}
	req, _ := http.NewRequest(http.MethodPost, ts.URL+"/mcp", strings.NewReader(`{"jsonrpc":"2.0","id":2,"method":"tools/list"}`))
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("Accept", "application/json, text/event-stream")
	req.Header.Set("Mcp-Session-Id", session.ID())
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	_ = resp.Body.Close()
	if resp.StatusCode != http.StatusNotFound {
		t.Errorf("expired session answered %d, want 404", resp.StatusCode)
	}
}

// A request without a session ID holds the session lock, so it may only
// be an initialize: a batch could carry a call that waits for approval.
func TestOpeningSessionOnlyInitializes(t *testing.T) {
	_, _, url := serveApprovals(t, time.Minute)
	initialize := `{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{"elicitation":{}},"clientInfo":{"name":"x","version":"0"}}}`
	for _, body := range []string{
		"[" + initialize + `,{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"demo.delete_item","arguments":{"id":"m1"}}}]`,
		`{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"demo.delete_item","arguments":{"id":"m1"}}}`,
		`{"jsonrpc":"2.0","id":1,"method":"ping"}`,
	} {
		req, _ := http.NewRequest(http.MethodPost, url+"/mcp", strings.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("Accept", "application/json, text/event-stream")
		resp, err := http.DefaultClient.Do(req)
		if err != nil {
			t.Fatal(err)
		}
		_ = resp.Body.Close()
		if resp.StatusCode != http.StatusBadRequest {
			t.Errorf("%s: status %d, want 400", body, resp.StatusCode)
		}
	}
	if _, err := connectMCP(t, url, ""); err != nil {
		t.Errorf("initialize: %v", err)
	}

	discover := `{"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientInfo":{"name":"x","version":"0"},"io.modelcontextprotocol/clientCapabilities":{}}}}`
	req, _ := http.NewRequest(http.MethodPost, url+"/mcp", strings.NewReader(discover))
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("Accept", "application/json, text/event-stream")
	req.Header.Set("Mcp-Protocol-Version", "2026-07-28")
	req.Header.Set("Mcp-Method", "server/discover")
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	body, _ := io.ReadAll(resp.Body)
	_ = resp.Body.Close()
	if resp.StatusCode != http.StatusOK || !strings.Contains(string(body), `"supportedVersions":["2025-11-25"`) {
		t.Errorf("server/discover answered %d %s, want the versions this server supports", resp.StatusCode, body)
	}
}
