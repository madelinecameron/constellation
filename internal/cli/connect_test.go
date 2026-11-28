package cli

import (
	"encoding/json"
	"errors"
	"slices"
	"strings"
	"testing"
)

// bearerFixture stands in for a sat's bearer token.
var bearerFixture = strings.Repeat("ab", 32)

func (ta *testApp) saveEndpoints(t *testing.T, eps Endpoints) {
	t.Helper()
	if err := eps.save(ta.home); err != nil {
		t.Fatal(err)
	}
}

// answerRunning makes docker ps list names as running and healthy.
func (ta *testApp) answerRunning(names ...string) {
	var out strings.Builder
	for _, name := range names {
		out.WriteString(name + "\trunning\tUp 2 minutes (healthy)\n")
	}
	ta.runner.answers["docker ps --all --filter label=com.docker.compose.project="+ta.project(ta.home)] = func(call) ([]byte, error) {
		return []byte(out.String()), nil
	}
}

func TestConnectClaudeCode(t *testing.T) {
	ta := newTestApp(t)
	ta.saveEndpoints(t, Endpoints{"demo": {Port: 8081, Token: bearerFixture}, "other": {Port: 8082, Token: bearerFixture}})
	ta.answerRunning("demo", "other")
	ta.runner.answers["claude mcp remove"] = func(c call) ([]byte, error) {
		return nil, errors.New(`claude mcp remove: exit status 1: No MCP server named "sat-demo" in user scope`)
	}
	ta.runner.answers["claude mcp add-json"] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("connect", "claude-code"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	helper := func(sat string) string {
		return "CONSTELLATION_HOME='" + ta.home.Root + "' '/opt/bin/sat' token '" + sat + "'"
	}
	want := []string{
		"docker ps --all --filter label=com.docker.compose.project=" + ta.project(ta.home) + " --format {{.Label \"com.docker.compose.service\"}}\t{{.State}}\t{{.Status}}",
		"claude mcp remove --scope user sat-demo",
		`claude mcp add-json --scope user sat-demo {"type":"http","url":"http://127.0.0.1:8081/mcp","headersHelper":"` + helper("demo") + `"}`,
		"claude mcp remove --scope user sat-other",
		`claude mcp add-json --scope user sat-other {"type":"http","url":"http://127.0.0.1:8082/mcp","headersHelper":"` + helper("other") + `"}`,
	}
	if got := ta.commands(); !slices.Equal(got, want) {
		t.Errorf("commands:\n%s\nwant:\n%s", strings.Join(got, "\n"), strings.Join(want, "\n"))
	}
	for _, c := range ta.runner.calls {
		if strings.Contains(c.String(), bearerFixture) {
			t.Errorf("the bearer token is on a command line: %s", c)
		}
	}
	if !strings.Contains(ta.stderr.String(), "added demo to Claude Code as sat-demo") {
		t.Errorf("stderr = %s", ta.stderr)
	}
}

func TestConnectClaudeCodeNamedSat(t *testing.T) {
	ta := newTestApp(t)
	ta.saveEndpoints(t, Endpoints{"demo": {Port: 8081, Token: bearerFixture}, "other": {Port: 8082, Token: bearerFixture}})
	ta.answerRunning("demo", "other")
	ta.runner.answers["claude mcp"] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("connect", "claude-code", "other"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if ta.runner.ran("claude mcp add-json --scope user sat-demo") {
		t.Error("added a sat that was not named")
	}
}

func TestToken(t *testing.T) {
	ta := newTestApp(t)
	ta.saveEndpoints(t, Endpoints{"demo": {Port: 8081, Token: bearerFixture}})
	if code := ta.run("token", "demo"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	var headers map[string]string
	if err := json.Unmarshal(ta.stdout.Bytes(), &headers); err != nil {
		t.Fatal(err)
	}
	if len(headers) != 1 || headers["Authorization"] != "Bearer "+bearerFixture {
		t.Errorf("headers = %v", headers)
	}
	if code := ta.run("token", "other"); code != ExitError {
		t.Errorf("token for a sat never started: exit = %d", code)
	}
	ta.stderr.Reset()
	ta.App.usage()
	if strings.Contains(ta.stderr.String(), "token") {
		t.Errorf("usage lists the hidden token command:\n%s", ta.stderr)
	}
}

func TestShellQuote(t *testing.T) {
	if got := shellQuote("/a b/it's"); got != `'/a b/it'\''s'` {
		t.Errorf("shellQuote = %s", got)
	}
}

func TestConnectRemoveFailureStops(t *testing.T) {
	ta := newTestApp(t)
	ta.saveEndpoints(t, Endpoints{"demo": {Port: 8081, Token: bearerFixture}})
	ta.answerRunning("demo")
	ta.runner.answers["claude mcp remove"] = func(call) ([]byte, error) { return nil, errors.New("claude: not found") }
	if code := ta.run("connect", "claude-code"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if ta.runner.ran("claude mcp add") {
		t.Error("added after remove failed")
	}
}

func TestConnectJSON(t *testing.T) {
	ta := newTestApp(t)
	ta.saveEndpoints(t, Endpoints{"demo": {Port: 8081, Token: bearerFixture}})
	ta.answerRunning("demo")
	if code := ta.run("connect", "--json"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	var got struct {
		MCPServers map[string]mcpServer `json:"mcpServers"`
	}
	if err := json.Unmarshal(ta.stdout.Bytes(), &got); err != nil {
		t.Fatal(err)
	}
	s := got.MCPServers["sat-demo"]
	if len(got.MCPServers) != 1 || s.Type != "http" || s.URL != "http://127.0.0.1:8081/mcp" || s.Headers["Authorization"] != "Bearer "+bearerFixture {
		t.Errorf("config = %+v", got)
	}
	if ta.runner.ran("claude") {
		t.Errorf("ran %v", ta.commands())
	}
}

func TestConnectSkipsSatsThatAreNotRunning(t *testing.T) {
	ta := newTestApp(t)
	ta.saveEndpoints(t, Endpoints{"demo": {Port: 8081, Token: bearerFixture}, "other": {Port: 8082, Token: bearerFixture}})
	ta.answerRunning("other")
	ta.runner.answers["claude mcp"] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("connect", "claude-code"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if ta.runner.ran("claude mcp add-json --scope user sat-demo") || !ta.runner.ran("claude mcp add-json --scope user sat-other") {
		t.Errorf("commands:\n%s", strings.Join(ta.commands(), "\n"))
	}
	if !strings.Contains(ta.stderr.String(), "skipping demo: it is stopped; start it with: sat up demo") {
		t.Errorf("stderr = %s", ta.stderr)
	}

	ta.answerRunning()
	if code := ta.run("connect", "--json"); code != ExitError {
		t.Fatalf("nothing running: exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), "none of these sats are running") {
		t.Errorf("stderr = %s", ta.stderr)
	}
}

func TestConnectErrors(t *testing.T) {
	for name, tt := range map[string]struct {
		args []string
		eps  Endpoints
		want string
	}{
		"no target":       {[]string{"connect"}, nil, "expected claude-code or --json"},
		"unknown target":  {[]string{"connect", "cursor"}, nil, "expected claude-code or --json"},
		"nothing started": {[]string{"connect", "--json"}, nil, "no sats have been started; run: sat up"},
		"sat not started": {[]string{"connect", "claude-code", "demo"}, Endpoints{"other": {Port: 8081, Token: bearerFixture}}, "demo has not been started; run: sat up demo"},
	} {
		t.Run(name, func(t *testing.T) {
			ta := newTestApp(t)
			if tt.eps != nil {
				ta.saveEndpoints(t, tt.eps)
			}
			if code := ta.run(tt.args...); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
			if !strings.Contains(ta.stderr.String(), tt.want) {
				t.Errorf("stderr lacks %q:\n%s", tt.want, ta.stderr)
			}
		})
	}
}
