package cli

import (
	"flag"
	"maps"
	"os"
	"path/filepath"
	"reflect"
	"slices"
	"strings"
	"testing"

	"go.yaml.in/yaml/v3"

	"github.com/madelinecameron/constellation/internal/manifest"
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

var referenceSats = []string{"../../sats/gmail-triage", "../../sats/github-issues", "../../sats/calendar-scheduler"}

func TestComposeGolden(t *testing.T) {
	ta := newTestApp(t)
	digest := "ghcr.io/clawband/sat-github-issues@sha256:" + strings.Repeat("a", 64)
	args := append([]string{"compose", "--allow-unpinned"}, referenceSats...)
	args = append(args, "--image", "github-issues="+digest)
	if code := ta.run(args...); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	golden(t, "compose.golden.yaml", ta.stdout.Bytes())
}

func TestComposeLeavesProjectNameToComposeByDefault(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("compose", "--allow-unpinned", referenceSats[0]); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	var got map[string]any
	if err := yaml.Unmarshal(ta.stdout.Bytes(), &got); err != nil {
		t.Fatal(err)
	}
	if name, ok := got["name"]; ok {
		t.Errorf("name = %v, want no name so Compose uses the file's directory", name)
	}
}

// TestComposeMatchesReferenceDeployment checks that sat compose applies every
// setting of deploy/compose to every reference sat.
func TestComposeMatchesReferenceDeployment(t *testing.T) {
	data, err := os.ReadFile("../../deploy/compose/docker-compose.yaml")
	if err != nil {
		t.Fatal(err)
	}
	var reference struct {
		Sat      map[string]any            `yaml:"x-sat"`
		Services map[string]map[string]any `yaml:"services"`
		Networks map[string]any            `yaml:"networks"`
		Secrets  map[string]any            `yaml:"secrets"`
	}
	if err := yaml.Unmarshal(data, &reference); err != nil {
		t.Fatal(err)
	}
	ta := newTestApp(t)
	if code := ta.run(append([]string{"compose", "--allow-unpinned"}, referenceSats...)...); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	var got struct {
		Services map[string]map[string]any `yaml:"services"`
		Networks map[string]any            `yaml:"networks"`
		Secrets  map[string]any            `yaml:"secrets"`
	}
	if err := yaml.Unmarshal(ta.stdout.Bytes(), &got); err != nil {
		t.Fatal(err)
	}
	if len(got.Services) != len(reference.Services) {
		t.Fatalf("services = %d, reference has %d", len(got.Services), len(reference.Services))
	}
	for name, ref := range reference.Services {
		svc, ok := got.Services[name]
		if !ok {
			t.Errorf("service %s missing", name)
			continue
		}
		want := maps.Clone(reference.Sat)
		maps.Copy(want, ref)
		delete(want, "<<")
		for key, value := range want {
			if !reflect.DeepEqual(svc[key], value) {
				t.Errorf("%s.%s = %v, reference has %v", name, key, svc[key], value)
			}
		}
	}
	for name := range reference.Networks {
		if _, ok := got.Networks[name]; !ok {
			t.Errorf("network %s missing", name)
		}
	}
	if !reflect.DeepEqual(got.Secrets, reference.Secrets) {
		t.Errorf("secrets = %v, reference has %v", got.Secrets, reference.Secrets)
	}
}

func TestComposePortsFollowNames(t *testing.T) {
	reversed := slices.Clone(referenceSats)
	slices.Reverse(reversed)
	var outs []string
	for _, sats := range [][]string{referenceSats, reversed} {
		ta := newTestApp(t)
		if code := ta.run(append([]string{"compose", "--allow-unpinned"}, sats...)...); code != ExitOK {
			t.Fatalf("exit = %d: %s", code, ta.stderr)
		}
		outs = append(outs, ta.stdout.String())
	}
	if outs[0] != outs[1] {
		t.Errorf("output depends on argument order:\n--- %v\n%s\n--- %v\n%s", referenceSats, outs[0], reversed, outs[1])
	}
	var got struct {
		Services map[string]struct{ Ports []string } `yaml:"services"`
	}
	if err := yaml.Unmarshal([]byte(outs[0]), &got); err != nil {
		t.Fatal(err)
	}
	for name, port := range map[string]string{"calendar-scheduler": "8081", "github-issues": "8082", "gmail-triage": "8083"} {
		if want := []string{"127.0.0.1:" + port + ":8080"}; !slices.Equal(got.Services[name].Ports, want) {
			t.Errorf("%s ports = %v, want %v", name, got.Services[name].Ports, want)
		}
	}
}

func TestComposeAuthTokenVariable(t *testing.T) {
	want := "${SAT_1PASSWORD_SYNC_AUTH_TOKEN:?set SAT_1PASSWORD_SYNC_AUTH_TOKEN to the bearer token agents use for 1password-sync}"
	if got := authTokenVariable("1password-sync"); got != want {
		t.Errorf("authTokenVariable = %q, want %q", got, want)
	}
}

func TestComposeSingleSatOptions(t *testing.T) {
	ta := newTestApp(t)
	noCreds := strings.Replace(demoSat, "credentials:\n  - kind: api_key\n    provider: demo\n", "", 1)
	code := ta.run("compose", satDir(t, noCreds), "--image-prefix", "ghcr.io/acme", "--tag", "1.2.3", "--port-base", "0", "--project", "acme", "--allow-unpinned")
	if code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	golden(t, "compose-single.golden.yaml", ta.stdout.Bytes())
}

func TestComposeDefaultLimits(t *testing.T) {
	noLimits := strings.Replace(demoSat, "limits: {memory: 128Mi, cpu: 250m}\n", "", 1)
	out, err := Compose([]*manifest.Manifest{parseManifest(t, noLimits)}, ComposeOptions{Project: "p", ImagePrefix: "i", Tag: "t", AllowUnpinned: true})
	if err != nil {
		t.Fatal(err)
	}
	var got struct {
		Services map[string]map[string]any `yaml:"services"`
	}
	if err := yaml.Unmarshal(out, &got); err != nil {
		t.Fatal(err)
	}
	svc := got.Services["demo"]
	for key, want := range map[string]any{"mem_limit": "256m", "cpus": 0.5, "pids_limit": 512} {
		if svc[key] != want {
			t.Errorf("%s = %v, want %v", key, svc[key], want)
		}
	}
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
		"unpinned default": {"compose", demo},
		"unpinned image":   {"compose", demo, "--image", "example.com/sat-demo:1"},
		"invalid image":    {"compose", demo, "--image", "--privileged", "--allow-unpinned"},
		"invalid prefix":   {"compose", demo, "--image-prefix", "Bad Prefix", "--allow-unpinned"},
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
	for in, want := range map[string]string{"256Mi": "256m", "1Gi": "1g", "512Ki": "512k", "": "256m"} {
		if got, err := composeMemory(in); err != nil || got != want {
			t.Errorf("composeMemory(%q) = %q, %v; want %q", in, got, err, want)
		}
	}
	for in, want := range map[string]float64{"500m": 0.5, "1": 1, "1.5": 1.5, "250m": 0.25, "": 0.5, "0": 0.5} {
		if got, err := composeCPUs(in); err != nil || got != want {
			t.Errorf("composeCPUs(%q) = %v, %v; want %v", in, got, err, want)
		}
	}
	if _, err := composeCPUs("0.0000000001"); err == nil {
		t.Error("composeCPUs accepted a limit Compose rounds to zero, which is unlimited")
	}
	if _, err := composeMemory("256M"); err == nil {
		t.Error("composeMemory accepted 256M")
	}
}
