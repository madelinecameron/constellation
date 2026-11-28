// Package e2e runs the reference sats the way a user would, with sat up in
// a fresh home, and checks what an agent can and cannot do through them.
// Run it with `make e2e`.
package e2e

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"maps"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/credstore"
	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// Every argument value the calls send contains marker, and no log line may.
const marker = "e2e-marker"

// fakePrefix starts every fake credential, and no log line may contain it.
const fakePrefix = "fake-"

type call struct {
	tool string
	args string
	// want is the code the tool error must start with.
	want string
	// approve, if set, is the client's answer when the call asks for
	// approval: "accept" or "decline". Without it the client does not
	// support elicitation.
	approve string
}

type sat struct {
	name  string
	calls []call
}

const issueArgs = `{"owner":"example-org","repo":"example-repo","title":"e2e-marker"}`

var sats = []sat{
	{
		name: "gmail-triage",
		calls: []call{
			{"gmail.modify_labels", `{"message_id":"e2e-marker","add_labels":["trash"]}`, "POLICY_DENIED", ""},
			{"gmail.modify_labels", `{"message_id":"e2e-marker","remove_labels":["IMPORTANT"]}`, "POLICY_DENIED", ""},
			{"gmail.send_message", `{"to":"e2e-marker@example.com"}`, "POLICY_DENIED", ""},
			{"gmail.get_profile", `{"extra":"e2e-marker"}`, "INVALID_ARGUMENTS", ""},
			// Gmail rejects the fake token, so the runtime tries to refresh it
			// at Google, which rejects the fake client.
			{"gmail.get_profile", `{}`, "CREDENTIAL_REFRESH_FAILED", ""},
		},
	},
	{
		name: "github-issues",
		calls: []call{
			{"github.list_issues", `{"owner":"e2e-marker","repo":"example-repo"}`, "POLICY_DENIED", ""},
			{"github.search_issues", `{"q":"e2e-marker"}`, "POLICY_DENIED", ""},
			{"github.get_authenticated_user", `{"extra":"e2e-marker"}`, "INVALID_ARGUMENTS", ""},
			{"github.get_issue", `{"owner":"example-org","repo":"example-repo","number":"7/../e2e-marker"}`, "INVALID_ARGUMENTS", ""},
			{"github.list_issues", `{"owner":"example-org","repo":"example-repo"}`, "INVALID_TOKEN", ""},
			{"github.create_issue", issueArgs, "APPROVAL_REQUIRED", ""},
			{"github.create_issue", issueArgs, "APPROVAL_DECLINED", "decline"},
			// Approved, the call reaches GitHub, which rejects the fake token.
			{"github.create_issue", issueArgs, "INVALID_TOKEN", "accept"},
		},
	},
	{
		name: "calendar-scheduler",
		calls: []call{
			{"calendly.list_event_types", `{"user":"https://api.calendly.com/users/e2e-marker","organization":"https://api.calendly.com/organizations/e2e-marker"}`, "POLICY_DENIED", ""},
			{"calendly.cancel_event", `{"uuid":"e2e-marker"}`, "POLICY_DENIED", ""},
			{"calendly.get_current_user", `{"extra":"e2e-marker"}`, "INVALID_ARGUMENTS", ""},
			{"calendly.get_current_user", `{}`, "INVALID_TOKEN", ""},
		},
	},
}

// tempDirMark is in the path of every directory t.TempDir makes for
// TestE2E, so leftovers of interrupted runs can be told apart from the
// user's own sats.
const tempDirMark = string(filepath.Separator) + "TestE2E"

func TestE2E(t *testing.T) {
	if os.Getenv("SAT_E2E") != "1" {
		t.Skip("set SAT_E2E=1 to run against the images make e2e builds")
	}
	root, err := filepath.Abs("..")
	if err != nil {
		t.Fatal(err)
	}
	removeLeftovers(t)

	dir := t.TempDir()
	satBin := filepath.Join(dir, "sat")
	run(t, root, nil, "", "go", "build", "-o", satBin, "./cmd/sat")
	h := home.Home{Root: filepath.Join(dir, "home")}
	env := []string{home.Env + "=" + h.Root, "CONSTELLATION_REPO=" + root}
	satCmd := func(t *testing.T, args ...string) []byte {
		t.Helper()
		return run(t, dir, env, "", satBin, args...)
	}

	for _, s := range sats {
		copySat(t, filepath.Join(root, "sats", s.name), h.SatDir(s.name))
		writeFakeCredentials(t, h, s.name)
	}

	compose := func(t *testing.T, args ...string) []byte {
		return run(t, dir, nil, "", "docker", append([]string{"compose", "--file", h.ComposePath()}, args...)...)
	}
	// Cleanup must reach sat down even when logs fails, so it does not use
	// run, which stops the test.
	t.Cleanup(func() {
		if t.Failed() {
			logs, _ := command(dir, nil, "", "docker", "compose", "--file", h.ComposePath(), "logs", "--no-color")
			t.Logf("logs:\n%s", logs)
		}
		if _, err := command(dir, env, "", satBin, "down"); err != nil {
			t.Errorf("sat down: %v", err)
		}
	})
	up := satCmd(t, "up")
	t.Logf("sat up:\n%s", up)

	var config struct {
		MCPServers map[string]struct {
			Type    string
			URL     string
			Headers map[string]string
		} `json:"mcpServers"`
	}
	if err := json.Unmarshal(satCmd(t, "connect", "--json"), &config); err != nil {
		t.Fatal(err)
	}
	urls := map[string]string{}
	bearers := map[string]string{}
	for _, s := range sats {
		server, ok := config.MCPServers["sat-"+s.name]
		if !ok {
			t.Fatalf("sat connect --json has no sat-%s: %+v", s.name, config)
		}
		urls[s.name] = server.URL
		bearers[s.name] = strings.TrimPrefix(server.Headers["Authorization"], "Bearer ")
		var helped map[string]string
		if err := json.Unmarshal(satCmd(t, "token", s.name), &helped); err != nil {
			t.Fatal(err)
		}
		if helped["Authorization"] != server.Headers["Authorization"] {
			t.Errorf("sat token %s prints a different Authorization header than sat connect --json", s.name)
		}
		if !strings.Contains(string(up), server.URL) {
			t.Errorf("sat up did not print %s", server.URL)
		}
	}
	checkLs(t, satCmd(t, "ls"), urls)

	for _, s := range sats {
		t.Run(s.name, func(t *testing.T) {
			checkUnauthorized(t, urls[s.name])
			checkCalls(t, s, urls[s.name], bearers[s.name], root)
			checkLogs(t, compose(t, "logs", "--no-log-prefix", "--no-color", s.name), s, slices.Collect(maps.Values(bearers)))
			container := strings.TrimSpace(string(compose(t, "ps", "-q", s.name)))
			checkUsers(t, container)
			checkSecretsInMemory(t, container)
			checkEgress(t, container, h.ManifestPath(s.name))
		})
	}

	satCmd(t, "down")
	if left := strings.TrimSpace(string(compose(t, "ps", "--all", "--quiet"))); left != "" {
		t.Errorf("containers left after sat down: %s", left)
	}
}

// checkLs wants every sat listed with stored credentials, running and
// healthy, at its URL.
func checkLs(t *testing.T, out []byte, urls map[string]string) {
	t.Helper()
	listed := map[string]bool{}
	for line := range strings.Lines(string(out)) {
		fields := strings.Fields(line)
		if len(fields) == 0 || fields[0] == "NAME" {
			continue
		}
		url, ok := urls[fields[0]]
		if !ok {
			t.Errorf("sat ls lists an unknown sat: %s", line)
			continue
		}
		listed[fields[0]] = true
		want := []string{fields[0], fields[1], "stored", "running", "(healthy)", url}
		if !slices.Equal(fields, want) {
			t.Errorf("sat ls line %q, want %q", strings.Join(fields, " "), strings.Join(want, " "))
		}
	}
	if len(listed) != len(urls) {
		t.Errorf("sat ls lists %d sats, want %d:\n%s", len(listed), len(urls), out)
	}
}

func checkUnauthorized(t *testing.T, url string) {
	for _, auth := range []string{"", "Bearer " + randomHex(t)} {
		req, err := http.NewRequest(http.MethodPost, url, strings.NewReader(`{"jsonrpc":"2.0","id":1,"method":"tools/list"}`))
		if err != nil {
			t.Fatal(err)
		}
		req.Header.Set("Content-Type", "application/json")
		if auth != "" {
			req.Header.Set("Authorization", auth)
		}
		resp, err := (&http.Client{Timeout: 30 * time.Second}).Do(req)
		if err != nil {
			t.Fatal(err)
		}
		_ = resp.Body.Close()
		if resp.StatusCode != http.StatusUnauthorized {
			t.Errorf("POST /mcp with Authorization %q: status %d, want 401", auth, resp.StatusCode)
		}
	}
}

// checkCalls wants tools/list to return exactly the declared capabilities
// and each call to fail with its code.
func checkCalls(t *testing.T, s sat, url, bearerToken, root string) {
	ctx, cancel := context.WithTimeout(t.Context(), 2*time.Minute)
	defer cancel()
	sessions := map[string]*mcp.ClientSession{}
	connect := func(approve string) *mcp.ClientSession {
		if s, ok := sessions[approve]; ok {
			return s
		}
		var opts *mcp.ClientOptions
		if approve != "" {
			opts = &mcp.ClientOptions{ElicitationHandler: func(context.Context, *mcp.ElicitRequest) (*mcp.ElicitResult, error) {
				return &mcp.ElicitResult{Action: approve, Content: map[string]any{"approve": approve == "accept"}}, nil
			}}
		}
		client := mcp.NewClient(&mcp.Implementation{Name: "e2e", Version: "0"}, opts)
		session, err := client.Connect(ctx, &mcp.StreamableClientTransport{
			Endpoint:             url,
			HTTPClient:           &http.Client{Transport: bearer(bearerToken)},
			DisableStandaloneSSE: true,
		}, nil)
		if err != nil {
			t.Fatal(err)
		}
		t.Cleanup(func() { _ = session.Close() })
		sessions[approve] = session
		return session
	}

	list, err := connect("").ListTools(ctx, nil)
	if err != nil {
		t.Fatal(err)
	}
	var got []string
	for _, tool := range list.Tools {
		got = append(got, tool.Name)
	}
	m, err := manifest.Load(filepath.Join(root, "sats", s.name, "sat.yaml"))
	if err != nil {
		t.Fatal(err)
	}
	var want []string
	for _, c := range m.Capabilities {
		want = append(want, c.Name)
	}
	slices.Sort(got)
	slices.Sort(want)
	if !slices.Equal(got, want) {
		t.Errorf("tools/list = %v, want %v", got, want)
	}

	for _, c := range s.calls {
		res, err := connect(c.approve).CallTool(ctx, &mcp.CallToolParams{Name: c.tool, Arguments: json.RawMessage(c.args)})
		if err != nil {
			t.Errorf("%s %s: %v", c.tool, c.args, err)
			continue
		}
		text := ""
		if len(res.Content) > 0 {
			if tc, ok := res.Content[0].(*mcp.TextContent); ok {
				text = tc.Text
			}
		}
		if !res.IsError || !strings.HasPrefix(text, c.want+":") {
			t.Errorf("%s %s = %q (error %v), want %s", c.tool, c.args, text, res.IsError, c.want)
		}
	}
}

// checkLogs wants one JSON line per call and no line carrying an argument
// value, a bearer token or a credential.
func checkLogs(t *testing.T, logs []byte, s sat, bearers []string) {
	forbidden := append([]string{marker, fakePrefix}, bearers...)
	calls := 0
	for line := range strings.Lines(string(logs)) {
		for _, f := range forbidden {
			if strings.Contains(line, f) {
				t.Errorf("log line contains %q: %s", f, line)
			}
		}
		if !strings.HasPrefix(line, "{") {
			continue
		}
		var rec struct{ Msg string }
		if err := json.Unmarshal([]byte(line), &rec); err != nil {
			t.Errorf("log line is not JSON: %s", line)
		} else if rec.Msg == "tool call" {
			calls++
		}
	}
	if calls != len(s.calls) {
		t.Errorf("%d tool call log lines, want %d", calls, len(s.calls))
	}
}

// checkUsers wants the runtime running as UID 10001 and the connector as
// UID 10002.
func checkUsers(t *testing.T, container string) {
	out := run(t, "", nil, "", "docker", "top", container, "-eo", "uid,pid,args")
	want := map[string]string{"/usr/local/bin/sat-runtime": "10001", "python main.py": "10002"}
	for line := range strings.Lines(string(out)) {
		fields := strings.Fields(line)
		if len(fields) < 3 {
			continue
		}
		uid, args := fields[0], strings.Join(fields[2:], " ")
		if w, ok := want[args]; ok {
			if uid != w {
				t.Errorf("%s runs as UID %s, want %s", args, uid, w)
			}
			delete(want, args)
		}
	}
	for args := range want {
		t.Errorf("no %s process in:\n%s", args, out)
	}
}

// checkSecretsInMemory wants the credentials file on a tmpfs, owned by the
// runtime's user with mode 0400, and nowhere on disk: no volume is mounted
// and the container's writable layer does not hold it.
func checkSecretsInMemory(t *testing.T, container string) {
	var mounts []struct{ Type, Destination string }
	if err := json.Unmarshal(run(t, "", nil, "", "docker", "inspect", "--format", "{{json .Mounts}}", container), &mounts); err != nil {
		t.Fatal(err)
	}
	for _, m := range mounts {
		if m.Type != "bind" || m.Destination != "/sat" {
			t.Errorf("unexpected %s mount at %s", m.Type, m.Destination)
		}
	}
	procMounts := run(t, "", nil, "", "docker", "exec", container, "cat", "/proc/mounts")
	if !strings.Contains(string(procMounts), "tmpfs /run/secrets tmpfs ") {
		t.Errorf("/run/secrets is not a tmpfs:\n%s", procMounts)
	}
	stat := run(t, "", nil, "", "docker", "exec", "--user", "10001", container, "stat", "-c", "%u %g %a", "/run/secrets/sat-credentials")
	if got := strings.TrimSpace(string(stat)); got != "10001 10001 400" {
		t.Errorf("credentials file owner and mode = %q, want 10001 10001 400", got)
	}
	if diff := run(t, "", nil, "", "docker", "diff", container); strings.Contains(string(diff), "/run/secrets/") {
		t.Errorf("the container's writable layer holds files under /run/secrets:\n%s", diff)
	}
}

// checkEgress wants the connector's user to reach every host in the sat's
// egress list on port 443 and neither another host nor the runtime on
// loopback, which the runtime's user can.
func checkEgress(t *testing.T, container, manifestPath string) {
	m, err := manifest.Load(manifestPath)
	if err != nil {
		t.Fatal(err)
	}
	const dial = "import socket, sys; socket.create_connection((sys.argv[1], int(sys.argv[2])), timeout=10).close()"
	type probe struct {
		uid, host, port string
		want            bool
	}
	probes := []probe{
		{"10002", "example.com", "443", false},
		{"10002", "127.0.0.1", "8080", false},
		{"10001", "example.com", "443", true},
	}
	for _, h := range m.Egress {
		probes = append(probes, probe{"10002", h, "443", true})
	}
	for _, tt := range probes {
		_, err := command("", nil, "", "docker", "exec", "-u", tt.uid, container, "python", "-c", dial, tt.host, tt.port)
		if (err == nil) != tt.want {
			t.Errorf("uid %s dialing %s:%s: %v, want reached %v", tt.uid, tt.host, tt.port, err, tt.want)
		}
	}
}

// copySat copies the files of a reference sat into a home's sat directory.
func copySat(t *testing.T, from, to string) {
	t.Helper()
	if err := os.MkdirAll(to, 0o755); err != nil {
		t.Fatal(err)
	}
	for _, name := range []string{"sat.yaml", "sat.lock"} {
		data, err := os.ReadFile(filepath.Join(from, name))
		if err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(filepath.Join(to, name), data, 0o644); err != nil {
			t.Fatal(err)
		}
	}
}

// writeFakeCredentials stores fake credentials of the kind the sat
// declares.
func writeFakeCredentials(t *testing.T, h home.Home, name string) {
	t.Helper()
	m, err := manifest.Load(h.ManifestPath(name))
	if err != nil {
		t.Fatal(err)
	}
	c := m.Credentials[0]
	f := &credentials.File{Version: credentials.Version, Provider: c.Provider, Kind: c.Kind}
	switch c.Kind {
	case manifest.CredentialOAuth2:
		f.OAuth = &credentials.OAuth{
			AccessToken:  fake(t),
			RefreshToken: fake(t),
			TokenType:    "Bearer",
			Expiry:       time.Now().Add(24 * time.Hour),
			ClientID:     fake(t),
			ClientSecret: fake(t),
		}
	default:
		f.Credentials = map[string]string{"access_token": fake(t)}
	}
	store, err := credstore.For(h, nil, name)
	if err != nil {
		t.Fatal(err)
	}
	if err := store.Put(t.Context(), name, f); err != nil {
		t.Fatal(err)
	}
}

type bearer string

func (b bearer) RoundTrip(r *http.Request) (*http.Response, error) {
	r = r.Clone(r.Context())
	r.Header.Set("Authorization", "Bearer "+string(b))
	return http.DefaultTransport.RoundTrip(r)
}

func run(t *testing.T, dir string, env []string, stdin, name string, args ...string) []byte {
	t.Helper()
	out, err := command(dir, env, stdin, name, args...)
	if err != nil {
		t.Fatalf("%s %s: %v", name, strings.Join(args, " "), err)
	}
	return out
}

// command runs name and returns its stdout, or an error carrying its
// stderr.
func command(dir string, env []string, stdin, name string, args ...string) ([]byte, error) {
	cmd := exec.Command(name, args...)
	cmd.Dir = dir
	cmd.Env = append(os.Environ(), env...)
	cmd.Stdin = strings.NewReader(stdin)
	var stdout, stderr bytes.Buffer
	cmd.Stdout, cmd.Stderr = &stdout, &stderr
	if err := cmd.Run(); err != nil {
		return stdout.Bytes(), fmt.Errorf("%w\n%s", err, stderr.Bytes())
	}
	return stdout.Bytes(), nil
}

// removeProjects takes down every Compose project whose name starts with
// prefix. A run cannot tell whether another run on its port base is still
// going, so it removes them all; two runs on the same ports cannot both
// start anyway. dir must hold no compose file, or Compose would read it.

// removeLeftovers takes down the Compose projects that earlier runs, killed
// before their cleanup, left behind. They are the ones whose compose file
// was in a TestE2E temporary directory that no longer exists; a run still
// going keeps its directory.
func removeLeftovers(t *testing.T) {
	var projects []struct{ Name, ConfigFiles string }
	if err := json.Unmarshal(run(t, "", nil, "", "docker", "compose", "ls", "--all", "--format", "json"), &projects); err != nil {
		t.Fatal(err)
	}
	for _, p := range projects {
		if !strings.HasPrefix(p.Name, "constellation-") || !strings.Contains(p.ConfigFiles, tempDirMark) {
			continue
		}
		if _, err := os.Stat(p.ConfigFiles); err == nil {
			continue
		}
		t.Logf("removing compose project %s left by an earlier run", p.Name)
		run(t, "", nil, "", "docker", "compose", "--project-name", p.Name, "down", "--volumes", "--remove-orphans", "--timeout", "10")
	}
}

func fake(t *testing.T) string { return fakePrefix + randomHex(t) }

func randomHex(t *testing.T) string {
	b := make([]byte, 32)
	if _, err := rand.Read(b); err != nil {
		t.Fatal(err)
	}
	return hex.EncodeToString(b)
}
