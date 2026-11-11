package satruntime

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/connectortest"
	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// Fake credential values the tests check never reach the logs.
const (
	accessOne    = "fake-access-one"
	accessTwo    = "fake-access-two"
	refreshValue = "fake-refresh-value"
	clientValue  = "fake-client-value"
)

var credentialValues = []string{accessOne, accessTwo, refreshValue, clientValue}

const demoManifest = `name: demo
version: 0.1.0
connector:
  svc: svc-demo
  name: connector-demo
  provider: demo
  image: example.com/connector-demo:1
capabilities:
  - name: demo.list_items
    effect: read
  - name: demo.label_item
    effect: write
    pins:
      label:
        in: [INBOX, DONE]
  - name: demo.delete_item
    effect: destructive
    requireApproval: true
credentials:
  - kind: oauth2
    provider: gmail
    scopes: [https://www.googleapis.com/auth/gmail.modify]
limits:
  ratePerMinute: 60
`

func demoCapabilities() []*connectorv1.CapabilityDeclaration {
	return []*connectorv1.CapabilityDeclaration{
		connectortest.Capability("demo.list_items", "List items.",
			`{"type":"object","properties":{"query":{"type":"string"},"limit":{"type":"integer","minimum":1}}}`),
		connectortest.Capability("demo.label_item", manifest.DestructivePrefix+"Label an item.",
			`{"type":"object","properties":{"id":{"type":"string"},"label":{"type":"string"}},"required":["id","label"]}`),
		connectortest.Capability("demo.delete_item", "Delete an item.",
			`{"type":"object","properties":{"id":{"type":"string"}},"required":["id"]}`),
		connectortest.Capability("demo.send_message", "Send a message.",
			`{"type":"object","properties":{"to":{"type":"string"}}}`),
	}
}

type satFiles struct {
	manifest, lock, credentials string
}

// writeSat writes sat.yaml, a sat.lock locking it to decls and an oauth2
// credentials file expiring at expiry.
func writeSat(t *testing.T, yaml string, decls []*connectorv1.CapabilityDeclaration, expiry time.Time) satFiles {
	t.Helper()
	dir := t.TempDir()
	f := satFiles{
		manifest:    filepath.Join(dir, "sat.yaml"),
		lock:        filepath.Join(dir, "sat.lock"),
		credentials: filepath.Join(dir, "sat-credentials"),
	}
	if err := os.WriteFile(f.manifest, []byte(yaml), 0o644); err != nil {
		t.Fatal(err)
	}
	m, err := manifest.Parse([]byte(yaml))
	if err != nil {
		t.Fatal(err)
	}
	sum, err := m.SHA256()
	if err != nil {
		t.Fatal(err)
	}
	lock := &manifest.Lock{LockfileVersion: manifest.LockfileVersion, ManifestSHA256: sum}
	for _, c := range m.Capabilities {
		for _, d := range decls {
			if d.GetCapabilityId() == c.Name {
				hash, err := manifest.SchemaHash([]byte(d.GetParameterSchemaJson()))
				if err != nil {
					t.Fatal(err)
				}
				lock.Capabilities = append(lock.Capabilities, manifest.LockedCapability{Name: c.Name, SchemaSHA256: hash})
			}
		}
	}
	if err := manifest.WriteLock(f.lock, lock); err != nil {
		t.Fatal(err)
	}
	cred := &credentials.File{
		Version:  credentials.Version,
		Provider: "gmail",
		Kind:     manifest.CredentialOAuth2,
		Credentials: map[string]string{
			"tenant":        "contoso-tenant",
			"refresh_token": refreshValue,
			"client_secret": clientValue,
			"renamed":       refreshValue,
		},
		OAuth: &credentials.OAuth{
			AccessToken:  accessOne,
			RefreshToken: refreshValue,
			TokenType:    "Bearer",
			Expiry:       expiry,
			ClientID:     "client-id.example",
			ClientSecret: clientValue,
		},
	}
	if err := cred.Write(f.credentials); err != nil {
		t.Fatal(err)
	}
	return f
}

// tokenEndpoint fakes the OAuth token endpoint. By default it issues
// accessTwo.
type tokenEndpoint struct {
	calls  atomic.Int32
	status int
	body   string
	delay  time.Duration
}

func (e *tokenEndpoint) client() *http.Client {
	return &http.Client{Transport: roundTripFunc(func(r *http.Request) (*http.Response, error) {
		e.calls.Add(1)
		time.Sleep(e.delay)
		status, body := e.status, e.body
		if status == 0 {
			status = http.StatusOK
			body = `{"access_token":"` + accessTwo + `","token_type":"Bearer","expires_in":3600}`
		}
		return &http.Response{
			StatusCode: status,
			Header:     http.Header{"Content-Type": {"application/json"}},
			Body:       io.NopCloser(strings.NewReader(body)),
			Request:    r,
		}, nil
	})}
}

type roundTripFunc func(*http.Request) (*http.Response, error)

func (f roundTripFunc) RoundTrip(r *http.Request) (*http.Response, error) { return f(r) }

type fakeClock struct {
	mu sync.Mutex
	t  time.Time
}

func (c *fakeClock) now() time.Time {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.t
}

func (c *fakeClock) advance(d time.Duration) {
	c.mu.Lock()
	defer c.mu.Unlock()
	c.t = c.t.Add(d)
}

// syncBuffer is a log sink safe for concurrent writes.
type syncBuffer struct {
	mu  sync.Mutex
	buf bytes.Buffer
}

func (b *syncBuffer) Write(p []byte) (int, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.buf.Write(p)
}

func (b *syncBuffer) String() string {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.buf.String()
}

// records decodes every JSON log line with the given message.
func (b *syncBuffer) records(t *testing.T, msg string) []map[string]any {
	t.Helper()
	var out []map[string]any
	for line := range strings.Lines(b.String()) {
		var rec map[string]any
		if err := json.Unmarshal([]byte(line), &rec); err != nil {
			t.Fatalf("log line is not JSON: %q", line)
		}
		if rec["msg"] == msg {
			out = append(out, rec)
		}
	}
	return out
}

func (b *syncBuffer) lastCall(t *testing.T) map[string]any {
	t.Helper()
	recs := b.records(t, "tool call")
	if len(recs) == 0 {
		t.Fatal("no tool call logged")
	}
	return recs[len(recs)-1]
}

type harness struct {
	handler   *Handler
	connector *connectortest.Server
	tokens    *tokenEndpoint
	logs      *syncBuffer
	clock     *fakeClock
}

type harnessOptions struct {
	manifest string
	expiry   time.Time
	tokens   *tokenEndpoint
}

// newHarness builds the call pipeline against a fake connector over
// bufconn.
func newHarness(t *testing.T, opts harnessOptions) *harness {
	t.Helper()
	if opts.manifest == "" {
		opts.manifest = demoManifest
	}
	if opts.tokens == nil {
		opts.tokens = &tokenEndpoint{}
	}
	clock := &fakeClock{t: time.Date(2026, 11, 8, 12, 0, 0, 0, time.UTC)}
	if opts.expiry.IsZero() {
		opts.expiry = clock.t.Add(time.Hour)
	}
	decls := demoCapabilities()
	files := writeSat(t, opts.manifest, decls, opts.expiry)
	s, err := loadSat(files.manifest, files.lock, files.credentials, opts.tokens.client(), clock.now)
	if err != nil {
		t.Fatal(err)
	}
	connector := connectortest.NewServer(decls...)
	ctx, cancel := context.WithTimeout(t.Context(), 10*time.Second)
	defer cancel()
	client, closeConn, err := connectortest.Dial(ctx, connector)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(closeConn)
	got, err := client.GetCapabilities(ctx)
	if err != nil {
		t.Fatal(err)
	}
	tools, err := checkCapabilities(s.manifest, s.lock, got)
	if err != nil {
		t.Fatal(err)
	}
	logs := &syncBuffer{}
	log := slog.New(slog.NewJSONHandler(logs, nil))
	return &harness{
		handler:   newHandler(s, tools, client, log, clock.now),
		connector: connector,
		tokens:    opts.tokens,
		logs:      logs,
		clock:     clock,
	}
}

func (h *harness) call(t *testing.T, tool, args string) (string, bool) {
	t.Helper()
	res := h.handler.Call(t.Context(), nil, tool, json.RawMessage(args))
	return resultText(t, res), res.IsError
}

func resultText(t *testing.T, res *mcp.CallToolResult) string {
	t.Helper()
	if len(res.Content) != 1 {
		t.Fatalf("result has %d content items, want 1", len(res.Content))
	}
	text, ok := res.Content[0].(*mcp.TextContent)
	if !ok {
		t.Fatalf("result content is %T, want text", res.Content[0])
	}
	return text.Text
}
