// Package e2e runs the reference sats the way an operator would, from the
// images `make images` builds, and checks what an agent can and cannot do
// through them. Run it with `make e2e`.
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
	"strconv"
	"strings"
	"testing"
	"time"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"github.com/madelinecameron/constellation/internal/credentials"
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
	name string
	// oauth sats get a hand-written OAuth credentials file; the others get
	// an API key through `sat auth`.
	oauth bool
	calls []call
}

const issueArgs = `{"owner":"example-org","repo":"example-repo","title":"e2e-marker"}`

var sats = []sat{
	{
		name:  "gmail-triage",
		oauth: true,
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

func TestE2E(t *testing.T) {
	if os.Getenv("SAT_E2E") != "1" {
		t.Skip("set SAT_E2E=1 to run against the images make images builds")
	}
	root, err := filepath.Abs("..")
	if err != nil {
		t.Fatal(err)
	}
	prefix := envOr("SAT_E2E_IMAGE_PREFIX", "constellation")
	tag := envOr("SAT_E2E_TAG", "dev")
	portBase, err := strconv.Atoi(envOr("SAT_E2E_PORT_BASE", "18081"))
	if err != nil {
		t.Fatal(err)
	}
	// A fresh project per run keeps concurrent runs off each other's
	// containers. Its name carries the port base, so a run can find what
	// interrupted runs on its ports left behind.
	leftovers := fmt.Sprintf("e2e-constellation-%d-", portBase)
	project := envOr("SAT_E2E_PROJECT", leftovers+randomHex(t)[:12])
	t.Logf("compose project %s", project)
	image := func(name string) string { return fmt.Sprintf("%s/sat-%s:%s", prefix, name, tag) }

	dir := t.TempDir()
	removeProjects(t, dir, leftovers)
	satBin := filepath.Join(dir, "sat")
	run(t, root, nil, "", "go", "build", "-o", satBin, "./cmd/sat")

	for _, s := range sats {
		run(t, root, nil, "", satBin, "lock", "sats/"+s.name, "--image", image(s.name), "--check")
	}

	secrets := filepath.Join(dir, "secrets")
	if err := os.Mkdir(secrets, 0o700); err != nil {
		t.Fatal(err)
	}
	for _, s := range sats {
		out := filepath.Join(secrets, s.name+".json")
		if s.oauth {
			writeFakeOAuth(t, out)
			continue
		}
		run(t, root, nil, fake(t)+"\n", satBin, "auth", "sats/"+s.name, "--no-verify", "--out", out)
	}
	// What `sudo chown 10001` and `sudo chmod 0400` do, without sudo.
	run(t, dir, nil, "", "docker", "run", "--rm", "--user", "0", "--network", "none", "-v", secrets+":/s",
		"--entrypoint", "sh", image(sats[0].name), "-c", "chown 10001 /s/*.json && chmod 0400 /s/*.json")

	args := []string{"compose", "--allow-unpinned", "--project", project,
		"--image-prefix", prefix, "--tag", tag, "--port-base", strconv.Itoa(portBase)}
	for _, s := range sats {
		args = append(args, filepath.Join(root, "sats", s.name))
	}
	if err := os.WriteFile(filepath.Join(dir, "docker-compose.yaml"), run(t, dir, nil, "", satBin, args...), 0o600); err != nil {
		t.Fatal(err)
	}

	bearers := map[string]string{}
	var env []string
	for _, s := range sats {
		bearers[s.name] = randomHex(t)
		env = append(env, authVariable(s.name)+"="+bearers[s.name])
	}
	compose := func(t *testing.T, args ...string) []byte {
		return run(t, dir, env, "", "docker", append([]string{"compose"}, args...)...)
	}
	// Cleanup must reach down even when logs fails, so it does not use run,
	// which stops the test.
	t.Cleanup(func() {
		if t.Failed() {
			logs, _ := command(dir, env, "", "docker", "compose", "logs", "--no-color")
			t.Logf("logs:\n%s", logs)
		}
		if _, err := command(dir, env, "", "docker", "compose", "down", "--timeout", "10"); err != nil {
			t.Errorf("docker compose down: %v", err)
		}
	})
	// Remove what an interrupted run under the same SAT_E2E_PROJECT left
	// behind.
	compose(t, "down", "--timeout", "10")
	compose(t, "up", "-d", "--wait", "--wait-timeout", "120")

	for _, s := range sats {
		t.Run(s.name, func(t *testing.T) {
			url := fmt.Sprintf("http://%s/mcp", strings.TrimSpace(string(compose(t, "port", s.name, "8080"))))
			checkUnauthorized(t, url)
			checkCalls(t, s, url, bearers[s.name], root)
			checkLogs(t, compose(t, "logs", "--no-log-prefix", "--no-color", s.name), s, slices.Collect(maps.Values(bearers)))
			container := strings.TrimSpace(string(compose(t, "ps", "-q", s.name)))
			checkUsers(t, container)
			checkEgress(t, container, filepath.Join(root, "sats", s.name, "sat.yaml"))
		})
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

func writeFakeOAuth(t *testing.T, path string) {
	f := credentials.File{
		Version:  credentials.Version,
		Provider: "google",
		Kind:     manifest.CredentialOAuth2,
		OAuth: &credentials.OAuth{
			AccessToken:  fake(t),
			RefreshToken: fake(t),
			TokenType:    "Bearer",
			Expiry:       time.Now().Add(24 * time.Hour),
			ClientID:     fake(t),
			ClientSecret: fake(t),
		},
	}
	if err := f.Write(path); err != nil {
		t.Fatal(err)
	}
}

func authVariable(sat string) string {
	return "SAT_" + strings.ToUpper(strings.ReplaceAll(sat, "-", "_")) + "_AUTH_TOKEN"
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
func removeProjects(t *testing.T, dir, prefix string) {
	var projects []struct{ Name string }
	if err := json.Unmarshal(run(t, dir, nil, "", "docker", "compose", "ls", "--all", "--format", "json"), &projects); err != nil {
		t.Fatal(err)
	}
	for _, p := range projects {
		if strings.HasPrefix(p.Name, prefix) {
			t.Logf("removing compose project %s left by an earlier run", p.Name)
			run(t, dir, nil, "", "docker", "compose", "--project-name", p.Name, "down", "--timeout", "10")
		}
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

func envOr(key, def string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return def
}
