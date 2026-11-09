package satruntime

import (
	"encoding/json"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"slices"
	"strings"
	"testing"

	"github.com/modelcontextprotocol/go-sdk/mcp"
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
	srv := newHTTPServer(bearer, slog.New(slog.DiscardHandler))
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
	if read.Description != "List items." {
		t.Errorf("description = %q", read.Description)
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
	const bearer = "fake-bearer"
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
