package cli

import (
	"flag"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

var update = flag.Bool("update", false, "rewrite golden files")

func golden(t *testing.T, name string, got []byte) {
	t.Helper()
	path := filepath.Join("testdata", name)
	if *update {
		if err := os.WriteFile(path, got, 0o644); err != nil {
			t.Fatal(err)
		}
	}
	want, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	if string(got) != string(want) {
		t.Fatalf("%s differs (run go test -update):\n--- got\n%s\n--- want\n%s", path, got, want)
	}
}

var referenceSats = []string{"testdata/sats/gmail-triage", "testdata/sats/github-issues", "testdata/sats/calendar-scheduler"}

func TestComposeGolden(t *testing.T) {
	ta := newTestApp(t)
	digest := "ghcr.io/clawband/sat-github-issues@sha256:" + strings.Repeat("a", 64)
	args := append([]string{"compose"}, referenceSats...)
	args = append(args, "--image", "github-issues="+digest)
	if code := ta.run(args...); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	golden(t, "compose.golden.yaml", ta.stdout.Bytes())
}

func TestComposeSingleSatOptions(t *testing.T) {
	ta := newTestApp(t)
	noCreds := strings.Replace(demoSat, "credentials:\n  - kind: api_key\n    provider: demo\n", "", 1)
	code := ta.run("compose", satDir(t, noCreds), "--image-prefix", "ghcr.io/acme", "--tag", "1.2.3", "--port-base", "0", "--project", "acme")
	if code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	golden(t, "compose-single.golden.yaml", ta.stdout.Bytes())
}

func TestComposeBareImageForOneSat(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("compose", satDir(t, demoSat), "--image", "example.com/sat-demo@sha256:"+strings.Repeat("b", 64)); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if !strings.Contains(ta.stdout.String(), "image: example.com/sat-demo@sha256:"+strings.Repeat("b", 64)) {
		t.Fatalf("stdout = %s", ta.stdout)
	}
}

func TestComposeErrors(t *testing.T) {
	demo := satDir(t, demoSat)
	for name, args := range map[string][]string{
		"no sats":          {"compose"},
		"duplicate sat":    {"compose", demo, demo},
		"unknown image":    {"compose", demo, "--image", "other=img"},
		"ambiguous image":  {"compose", referenceSats[0], referenceSats[1], "--image", "img"},
		"invalid manifest": {"compose", satDir(t, "name: x\n")},
	} {
		t.Run(name, func(t *testing.T) {
			ta := newTestApp(t)
			if code := ta.run(args...); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
		})
	}
}

func TestComposeQuantities(t *testing.T) {
	for in, want := range map[string]string{"256Mi": "256m", "1Gi": "1g", "512Ki": "512k", "": ""} {
		if got, err := composeMemory(in); err != nil || got != want {
			t.Errorf("composeMemory(%q) = %q, %v; want %q", in, got, err, want)
		}
	}
	for in, want := range map[string]float64{"500m": 0.5, "1": 1, "1.5": 1.5, "250m": 0.25, "": 0} {
		if got, err := composeCPUs(in); err != nil || got != want {
			t.Errorf("composeCPUs(%q) = %v, %v; want %v", in, got, err, want)
		}
	}
	if _, err := composeMemory("256M"); err == nil {
		t.Error("composeMemory accepted 256M")
	}
}
