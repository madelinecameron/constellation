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

func TestConnectClaudeCode(t *testing.T) {
	ta := newTestApp(t)
	ta.saveEndpoints(t, Endpoints{"demo": {Port: 8081, Token: bearerFixture}, "other": {Port: 8082, Token: bearerFixture}})
	ta.runner.answers["claude mcp remove"] = func(c call) ([]byte, error) {
		return nil, errors.New(`claude mcp remove: exit status 1: No MCP server named "sat-demo" in user scope`)
	}
	ta.runner.answers["claude mcp add"] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("connect", "claude-code"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	want := []string{
		"claude mcp remove --scope user sat-demo",
		"claude mcp add --transport http --scope user sat-demo http://127.0.0.1:8081/mcp --header Authorization: Bearer " + bearerFixture,
		"claude mcp remove --scope user sat-other",
		"claude mcp add --transport http --scope user sat-other http://127.0.0.1:8082/mcp --header Authorization: Bearer " + bearerFixture,
	}
	if got := ta.commands(); !slices.Equal(got, want) {
		t.Errorf("commands:\n%s\nwant:\n%s", strings.Join(got, "\n"), strings.Join(want, "\n"))
	}
	if !strings.Contains(ta.stderr.String(), "added demo to Claude Code as sat-demo") {
		t.Errorf("stderr = %s", ta.stderr)
	}
}

func TestConnectClaudeCodeNamedSat(t *testing.T) {
	ta := newTestApp(t)
	ta.saveEndpoints(t, Endpoints{"demo": {Port: 8081, Token: bearerFixture}, "other": {Port: 8082, Token: bearerFixture}})
	ta.runner.answers["claude mcp"] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("connect", "claude-code", "other"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if ta.runner.ran("claude mcp add --transport http --scope user sat-demo") {
		t.Error("added a sat that was not named")
	}
}

func TestConnectClaudeCodeErrorHidesToken(t *testing.T) {
	ta := newTestApp(t)
	ta.saveEndpoints(t, Endpoints{"demo": {Port: 8081, Token: bearerFixture}})
	ta.runner.answers["claude mcp remove"] = func(call) ([]byte, error) { return nil, nil }
	ta.runner.answers["claude mcp add"] = func(c call) ([]byte, error) {
		return nil, errors.New(c.String() + ": exit status 1: boom")
	}
	if code := ta.run("connect", "claude-code"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if strings.Contains(ta.stderr.String(), bearerFixture) || !strings.Contains(ta.stderr.String(), "boom") {
		t.Errorf("stderr = %s", ta.stderr)
	}
}

func TestConnectRemoveFailureStops(t *testing.T) {
	ta := newTestApp(t)
	ta.saveEndpoints(t, Endpoints{"demo": {Port: 8081, Token: bearerFixture}})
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
	if len(ta.runner.calls) != 0 {
		t.Errorf("ran %v", ta.commands())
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
