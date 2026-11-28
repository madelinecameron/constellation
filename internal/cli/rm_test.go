package cli

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/internal/credstore"
)

// confirmPrompter answers every confirmation with answer and fails the test
// on any other question.
type confirmPrompter struct {
	t      *testing.T
	answer bool
}

func (p confirmPrompter) Select(string, string, []choice, string) (string, error) {
	p.t.Fatal("unexpected select")
	return "", nil
}

func (p confirmPrompter) MultiSelect(string, string, []choice, func([]string) error) ([]string, error) {
	p.t.Fatal("unexpected multi-select")
	return nil, nil
}

func (p confirmPrompter) Input(string, string, string, func(string) error) (string, error) {
	p.t.Fatal("unexpected input")
	return "", nil
}

func (p confirmPrompter) Confirm(string, string, bool) (bool, error) { return p.answer, nil }

func TestRm(t *testing.T) {
	ta := newTestApp(t)
	ta.addLockedSat(t, demoSat)
	ta.storeCredentials(t, "demo")
	ta.answerDocker()
	if code := ta.run("up"); code != ExitOK {
		t.Fatalf("up: exit = %d: %s", code, ta.stderr)
	}
	ta.runner.calls = nil
	ta.runner.answers["claude mcp remove"] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("rm", "demo", "--yes"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	want := []string{"down --volumes --timeout 10 demo", "claude mcp remove --scope user sat-demo"}
	if got := ta.commands(); strings.Join(got, "\n") != strings.Join(want, "\n") {
		t.Errorf("commands = %q, want %q", got, want)
	}
	if _, err := os.Stat(ta.home.SatDir("demo")); !errors.Is(err, os.ErrNotExist) {
		t.Errorf("sat dir: %v", err)
	}
	store, err := credstore.For(ta.home, ta.Keyring, "demo")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := store.Get(context.Background(), "demo"); !errors.Is(err, credstore.ErrNotFound) {
		t.Errorf("credentials: %v", err)
	}
	eps, err := loadEndpoints(ta.home)
	if err != nil {
		t.Fatal(err)
	}
	if _, ok := eps["demo"]; ok {
		t.Error("endpoint kept")
	}
}

func TestRmNotStartedAndClaudeMissing(t *testing.T) {
	ta := newTestApp(t)
	ta.addLockedSat(t, demoSat)
	ta.runner.answers["claude mcp remove"] = func(call) ([]byte, error) {
		return nil, errors.New(`exec: "claude": executable file not found in $PATH`)
	}
	if code := ta.run("rm", "demo", "--yes"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if !strings.Contains(ta.stderr.String(), "could not remove sat-demo from Claude Code") {
		t.Errorf("stderr = %s", ta.stderr)
	}
	if _, err := os.Stat(ta.home.SatDir("demo")); !errors.Is(err, os.ErrNotExist) {
		t.Errorf("sat dir: %v", err)
	}
}

func TestRmConfirms(t *testing.T) {
	ta := newTestApp(t)
	ta.addLockedSat(t, demoSat)
	if code := ta.run("rm", "demo"); code != ExitError {
		t.Fatalf("without a terminal: exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), "--yes") {
		t.Errorf("stderr = %s", ta.stderr)
	}
	ta.Prompter = confirmPrompter{t, false}
	if code := ta.run("rm", "demo"); code != ExitOK {
		t.Fatalf("declined: exit = %d: %s", code, ta.stderr)
	}
	if _, err := os.Stat(ta.home.SatDir("demo")); err != nil {
		t.Errorf("declined removal removed the sat: %v", err)
	}
	ta.Prompter = confirmPrompter{t, true}
	ta.runner.answers["claude mcp remove"] = func(call) ([]byte, error) { return nil, nil }
	if code := ta.run("rm", "demo"); code != ExitOK {
		t.Fatalf("confirmed: exit = %d: %s", code, ta.stderr)
	}
	if _, err := os.Stat(ta.home.SatDir("demo")); !errors.Is(err, os.ErrNotExist) {
		t.Errorf("sat dir: %v", err)
	}
}

// refToVault points the sat's credentials at a Vault entry.
func (ta *testApp) refToVault(t *testing.T, sat string) string {
	t.Helper()
	ref := filepath.Join(ta.home.CredentialsDir(), sat+".ref")
	if err := os.MkdirAll(ta.home.CredentialsDir(), 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(ref, []byte("vault://kv/team/app#"+strings.ReplaceAll(sat, "-", "_")+"_credentials\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	return ref
}

func TestRmWhenTheCredentialStoreIsUnreachable(t *testing.T) {
	fakeVaultBinFailing(t, "kv get")
	ta := newTestApp(t)
	ta.addLockedSat(t, demoSat)
	ref := ta.refToVault(t, "demo")
	if err := (Endpoints{"demo": {Port: 20000, Token: bearerFixture}}).save(ta.home); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(ta.home.ComposePath(), []byte("services:\n  demo: {}\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	ta.answerDocker()
	ta.runner.answers["claude mcp remove"] = func(call) ([]byte, error) { return nil, nil }

	if code := ta.run("rm", "demo", "--yes"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	for _, want := range []string{"permission denied", "nothing was removed", "sat rm demo --keep-credentials"} {
		if !strings.Contains(ta.stderr.String(), want) {
			t.Errorf("stderr lacks %q:\n%s", want, ta.stderr)
		}
	}
	if len(ta.runner.calls) != 0 {
		t.Errorf("ran %q before the credentials were deleted", ta.commands())
	}
	if _, err := os.Stat(ta.home.SatDir("demo")); err != nil {
		t.Fatalf("sat removed although its credentials were not: %v", err)
	}

	ta.stderr.Reset()
	if code := ta.run("rm", "demo", "--yes", "--keep-credentials"); code != ExitOK {
		t.Fatalf("--keep-credentials: exit = %d: %s", code, ta.stderr)
	}
	if _, err := os.Stat(ta.home.SatDir("demo")); !errors.Is(err, os.ErrNotExist) {
		t.Errorf("sat dir: %v", err)
	}
	if _, err := os.Stat(ref); err != nil {
		t.Errorf("--keep-credentials removed the reference to them: %v", err)
	}
	if !ta.runner.ran(ta.composePrefix() + " down --volumes --timeout 10 demo") {
		t.Error("did not stop the sat")
	}
	if !strings.Contains(ta.stderr.String(), "leaving demo's credentials in vault://kv/team/app#demo_credentials") {
		t.Errorf("stderr = %s", ta.stderr)
	}
}

func TestRmUnknownSat(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("rm", "nope", "--yes"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if code := ta.run("rm", "../etc", "--yes"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
}
