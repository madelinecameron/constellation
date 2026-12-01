package cli

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestConnectorsListsEveryConnector(t *testing.T) {
	ta := newTestApp(t)
	ta.env[repoEnv] = fakeRepo(t)
	if code := ta.run("connectors"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	want := "CONNECTOR  CATEGORY\ndemo       demo\nother      other\n"
	if got := ta.stdout.String(); got != want {
		t.Errorf("stdout = %q, want %q", got, want)
	}
}

func TestConnectorsFiltersByNameOrCategory(t *testing.T) {
	ta := newTestApp(t)
	ta.env[repoEnv] = fakeRepo(t)
	if code := ta.run("connectors", "OTH"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if got := ta.stdout.String(); strings.Contains(got, "demo") || !strings.Contains(got, "other") {
		t.Errorf("stdout = %q, want only other", got)
	}
}

func TestConnectorsReportsNoMatch(t *testing.T) {
	ta := newTestApp(t)
	ta.env[repoEnv] = fakeRepo(t)
	if code := ta.run("connectors", "nope"); code != ExitError {
		t.Fatalf("exit = %d, want %d", code, ExitError)
	}
	if !strings.Contains(ta.stderr.String(), `no connector matches "nope"`) {
		t.Errorf("stderr = %q", ta.stderr)
	}
}

func TestInitWithoutConnectorAsksForOne(t *testing.T) {
	ta, p := newInitApp(t, map[string]any{"Connector": "demo/demo"})
	runInit(t, ta, "init")
	if p.asked[0] != "Connector" {
		t.Errorf("first question = %q, want Connector", p.asked[0])
	}
}

func TestInitSuggestsSimilarConnectors(t *testing.T) {
	ta, _ := newInitApp(t, nil)
	if code := ta.run("init", "dem"); code != ExitError {
		t.Fatalf("exit = %d, want %d", code, ExitError)
	}
	if !strings.Contains(ta.stderr.String(), "did you mean demo?") {
		t.Errorf("stderr = %q", ta.stderr)
	}
}

func addConnector(t *testing.T, repo, svc, name string) {
	t.Helper()
	dir := filepath.Join(repo, "connectors", svc, name)
	if err := os.MkdirAll(dir, 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "main.py"), nil, 0o644); err != nil {
		t.Fatal(err)
	}
}

func TestSharedConnectorNamesNeedTheirCategory(t *testing.T) {
	ta, _ := newInitApp(t, nil)
	addConnector(t, ta.env[repoEnv], "svc-other", "connector-demo")

	if code := ta.run("connectors", "demo"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if got := ta.stdout.String(); !strings.Contains(got, "demo/demo ") || !strings.Contains(got, "other/demo ") {
		t.Errorf("stdout = %q, want both demo connectors by category", got)
	}

	if code := ta.run("init", "demo"); code != ExitError {
		t.Fatalf("exit = %d, want %d", code, ExitError)
	}
	if !strings.Contains(ta.stderr.String(), "name one of demo/demo, other/demo") {
		t.Errorf("stderr = %q", ta.stderr)
	}

	ta.stderr.Reset()
	runInit(t, ta, "init", "demo/demo")
}
