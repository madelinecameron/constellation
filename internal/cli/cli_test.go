package cli

import (
	"bytes"
	"context"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
)

// call is one command a fakeRunner saw.
type call struct {
	dir  string
	args []string
}

func (c call) String() string { return strings.Join(c.args, " ") }

// fakeRunner answers commands by the first matching prefix of their
// arguments, joined with spaces.
type fakeRunner struct {
	mu      sync.Mutex
	calls   []call
	answers map[string]func(c call) ([]byte, error)
}

func (f *fakeRunner) Run(_ context.Context, dir, name string, args ...string) ([]byte, error) {
	c := call{dir: dir, args: append([]string{name}, args...)}
	f.mu.Lock()
	f.calls = append(f.calls, c)
	f.mu.Unlock()
	line := c.String()
	for prefix, answer := range f.answers {
		if strings.HasPrefix(line, prefix) {
			return answer(c)
		}
	}
	return nil, fmt.Errorf("unexpected command %q", line)
}

func (f *fakeRunner) ran(prefix string) bool {
	f.mu.Lock()
	defer f.mu.Unlock()
	for _, c := range f.calls {
		if strings.HasPrefix(c.String(), prefix) {
			return true
		}
	}
	return false
}

type testApp struct {
	*App
	stdout, stderr *bytes.Buffer
	runner         *fakeRunner
}

func newTestApp(t *testing.T) *testApp {
	t.Helper()
	ta := &testApp{stdout: &bytes.Buffer{}, stderr: &bytes.Buffer{}, runner: &fakeRunner{answers: map[string]func(call) ([]byte, error){}}}
	ta.App = &App{
		Stdout: ta.stdout,
		Stderr: ta.stderr,
		Runner: ta.runner,
		ReadSecret: func(string) (string, error) {
			t.Fatal("unexpected secret prompt")
			return "", nil
		},
		OpenBrowser: func(string) error {
			t.Fatal("unexpected browser")
			return nil
		},
		Getenv: func(string) string { return "" },
	}
	return ta
}

func (ta *testApp) run(args ...string) int {
	return ta.Run(context.Background(), args)
}

// satDir writes manifest to a new directory as sat.yaml.
func satDir(t *testing.T, manifest string) string {
	t.Helper()
	dir := t.TempDir()
	if err := os.WriteFile(filepath.Join(dir, "sat.yaml"), []byte(manifest), 0o644); err != nil {
		t.Fatal(err)
	}
	return dir
}

const demoSat = `name: demo
version: 0.1.0
connector: {svc: svc-demo, name: connector-demo, provider: demo, image: example.com/connector-demo:1}
capabilities:
  - name: demo.list
    effect: read
  - name: demo.create
    effect: write
    pins:
      project: {eq: alpha}
credentials:
  - kind: api_key
    provider: demo
egress: [api.demo.example]
limits: {memory: 128Mi, cpu: 250m}
`

func TestRunUnknownCommand(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("frobnicate"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), `unknown command "frobnicate"`) {
		t.Fatalf("stderr = %s", ta.stderr)
	}
}

func TestRunNoArgsPrintsUsage(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run(); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	for _, name := range []string{"lock", "diff", "auth", "policy", "compose", "version"} {
		if !strings.Contains(ta.stderr.String(), name) {
			t.Errorf("usage does not mention %s", name)
		}
	}
}

func TestCommandHelpExitsZero(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("lock", "-h"); code != ExitOK {
		t.Fatalf("exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), "--image") && !strings.Contains(ta.stderr.String(), "-image") {
		t.Fatalf("help = %s", ta.stderr)
	}
}

func TestParseInterleavedFlags(t *testing.T) {
	ta := newTestApp(t)
	fs := ta.flagSet("x", "")
	b := fs.Bool("b", false, "")
	s := fs.String("s", "", "")
	pos, err := parse(fs, []string{"one", "-b", "two", "-s", "v", "three"})
	if err != nil {
		t.Fatal(err)
	}
	if strings.Join(pos, ",") != "one,two,three" || !*b || *s != "v" {
		t.Fatalf("pos=%v b=%v s=%q", pos, *b, *s)
	}
}

func TestVersion(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("version"); code != ExitOK {
		t.Fatalf("exit = %d", code)
	}
	if !strings.HasPrefix(ta.stdout.String(), "sat ") || !strings.Contains(ta.stdout.String(), "lockfile version 2") {
		t.Fatalf("stdout = %q", ta.stdout)
	}
}

func TestPolicyPrintsCedar(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("policy", satDir(t, demoSat)); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	out := ta.stdout.String()
	for _, want := range []string{`resource == Tool::"demo.list"`, `resource == Tool::"demo.create"`, `context.arg_project == "alpha"`} {
		if !strings.Contains(out, want) {
			t.Errorf("policy lacks %s:\n%s", want, out)
		}
	}
}

func TestPolicyRejectsInvalidManifest(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("policy", satDir(t, "name: x\n")); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
}
