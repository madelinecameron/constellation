package cli

import (
	"bytes"
	"context"
	"fmt"
	"io"
	"os"
	"strings"
	"sync"
	"testing"

	"github.com/madelinecameron/constellation/internal/home"
)

// call is one command a fakeRunner saw.
type call struct {
	dir   string
	args  []string
	input []byte
}

func (c call) String() string { return strings.Join(c.args, " ") }

// fakeRunner answers commands by the first matching prefix of their
// arguments, joined with spaces.
type fakeRunner struct {
	mu      sync.Mutex
	calls   []call
	answers map[string]func(c call) ([]byte, error)
}

func (f *fakeRunner) Run(ctx context.Context, dir, name string, args ...string) ([]byte, error) {
	return f.RunInput(ctx, nil, dir, name, args...)
}

func (f *fakeRunner) RunInput(_ context.Context, input io.Reader, dir, name string, args ...string) ([]byte, error) {
	c := call{dir: dir, args: append([]string{name}, args...)}
	if input != nil {
		data, err := io.ReadAll(input)
		if err != nil {
			return nil, err
		}
		c.input = data
	}
	f.mu.Lock()
	f.calls = append(f.calls, c)
	f.mu.Unlock()
	line := c.String()
	best := ""
	for prefix := range f.answers {
		if strings.HasPrefix(line, prefix) && len(prefix) > len(best) {
			best = prefix
		}
	}
	if answer, ok := f.answers[best]; ok && best != "" {
		return answer(c)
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
	env            map[string]string
	home           home.Home
}

func newTestApp(t *testing.T) *testApp {
	t.Helper()
	ta := &testApp{
		stdout: &bytes.Buffer{},
		stderr: &bytes.Buffer{},
		runner: &fakeRunner{answers: map[string]func(call) ([]byte, error){}},
		home:   home.Home{Root: t.TempDir()},
	}
	ta.env = map[string]string{home.Env: ta.home.Root}
	ta.App = &App{
		Stdout:     ta.stdout,
		Stderr:     ta.stderr,
		Runner:     ta.runner,
		Executable: func() (string, error) { return "/opt/bin/sat", nil },
		ReadSecret: func(string) (string, error) {
			t.Fatal("unexpected secret prompt")
			return "", nil
		},
		OpenBrowser: func(string) error {
			t.Fatal("unexpected browser")
			return nil
		},
		Getenv: func(k string) string { return ta.env[k] },
	}
	return ta
}

// addSat writes manifest as the sat.yaml of the sat it names in ta's home
// and returns that name.
func (ta *testApp) addSat(t *testing.T, manifest string) string {
	t.Helper()
	name := strings.TrimPrefix(strings.SplitN(manifest, "\n", 2)[0], "name: ")
	if err := os.MkdirAll(ta.home.SatDir(name), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(ta.home.ManifestPath(name), []byte(manifest), 0o644); err != nil {
		t.Fatal(err)
	}
	return name
}

func (ta *testApp) run(args ...string) int {
	return ta.Run(context.Background(), args)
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
	for _, name := range []string{"init", "auth", "inspect", "version"} {
		if !strings.Contains(ta.stderr.String(), name) {
			t.Errorf("usage does not mention %s", name)
		}
	}
}

func TestCommandHelpExitsZero(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("auth", "-h"); code != ExitOK {
		t.Fatalf("exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), "-no-verify") {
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

func TestInspect(t *testing.T) {
	ta := newTestApp(t)
	name := ta.addSat(t, demoSat)
	if code := ta.run("inspect", name); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	out := ta.stdout.String()
	for _, want := range []string{
		"name:        demo 0.1.0",
		"connector:   svc-demo/connector-demo (demo)",
		"demo.create (write, pins project)",
		"credentials: not stored; run: sat auth demo",
		"egress:      api.demo.example",
		`resource == Tool::"demo.list"`,
		`context.arg_project == "alpha"`,
	} {
		if !strings.Contains(out, want) {
			t.Errorf("inspect lacks %q:\n%s", want, out)
		}
	}
}

func TestInspectErrors(t *testing.T) {
	ta := newTestApp(t)
	if err := os.MkdirAll(ta.home.SatDir("x"), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(ta.home.ManifestPath("x"), []byte("name: x\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	misnamed := ta.addSat(t, demoSat)
	if err := os.Rename(ta.home.SatDir(misnamed), ta.home.SatDir("other")); err != nil {
		t.Fatal(err)
	}
	for name, want := range map[string]string{
		"x":       "capabilities",
		"missing": "sat init <connector> --name missing",
		"other":   "names the sat demo",
		"../x":    "sat name",
	} {
		t.Run(name, func(t *testing.T) {
			ta.stderr.Reset()
			if code := ta.run("inspect", name); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
			if !strings.Contains(ta.stderr.String(), want) {
				t.Fatalf("stderr = %s, want %q", ta.stderr, want)
			}
		})
	}
}

func TestHelpSpellsFlagsWithTwoDashes(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("init", "--help"); code != ExitOK {
		t.Fatalf("exit = %d", code)
	}
	help := ta.stderr.String()
	for _, want := range []string{"\n  --advanced\n", "\n  --name string\n", "\n  --rebuild\n"} {
		if !strings.Contains(help, want) {
			t.Errorf("help lacks %q:\n%s", want, help)
		}
	}
	if strings.Contains(help, "\n  -advanced") {
		t.Errorf("help has a single-dash flag:\n%s", help)
	}
}

func TestHelpOmitsFlagsHeaderWithoutFlags(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("ls", "--help"); code != ExitOK {
		t.Fatalf("exit = %d", code)
	}
	if strings.Contains(ta.stderr.String(), "Flags:") {
		t.Errorf("help = %q", ta.stderr)
	}
}
