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

func loadSats(t *testing.T, dirs ...string) []*manifest.Manifest {
	t.Helper()
	var sats []*manifest.Manifest
	for _, dir := range dirs {
		m, err := manifest.Load(filepath.Join(dir, "sat.yaml"))
		if err != nil {
			t.Fatal(err)
		}
		sats = append(sats, m)
	}
	return sats
}

// devOptions are the options the sat compose command defaulted to.
func devOptions() ComposeOptions {
	return ComposeOptions{ImagePrefix: "constellation", Tag: "dev", SecretsDir: "./secrets", PortBase: 8081, AllowUnpinned: true}
}

func mustCompose(t *testing.T, sats []*manifest.Manifest, opts ComposeOptions) []byte {
	t.Helper()
	out, err := Compose(sats, opts)
	if err != nil {
		t.Fatal(err)
	}
	return out
}

func TestComposeGolden(t *testing.T) {
	opts := devOptions()
	opts.Images = map[string]string{"github-issues": "ghcr.io/clawband/sat-github-issues@sha256:" + strings.Repeat("a", 64)}
	golden(t, "compose.golden.yaml", mustCompose(t, loadSats(t, referenceSats...), opts))
}

func TestComposeLeavesProjectNameToComposeByDefault(t *testing.T) {
	var got map[string]any
	if err := yaml.Unmarshal(mustCompose(t, loadSats(t, referenceSats[0]), devOptions()), &got); err != nil {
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
	var got struct {
		Services map[string]map[string]any `yaml:"services"`
		Networks map[string]any            `yaml:"networks"`
		Secrets  map[string]any            `yaml:"secrets"`
	}
	if err := yaml.Unmarshal(mustCompose(t, loadSats(t, referenceSats...), devOptions()), &got); err != nil {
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
		outs = append(outs, string(mustCompose(t, loadSats(t, sats...), devOptions())))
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
	noCreds := strings.Replace(demoSat, "credentials:\n  - kind: api_key\n    provider: demo\n", "", 1)
	opts := ComposeOptions{ImagePrefix: "ghcr.io/acme", Tag: "1.2.3", Project: "acme", AllowUnpinned: true}
	golden(t, "compose-single.golden.yaml", mustCompose(t, []*manifest.Manifest{parseManifest(t, noCreds)}, opts))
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

func TestComposeErrors(t *testing.T) {
	demo := parseManifest(t, demoSat)
	pinned := func(opts ComposeOptions) ComposeOptions { opts.AllowUnpinned = false; return opts }
	for name, tt := range map[string]struct {
		sats []*manifest.Manifest
		opts ComposeOptions
	}{
		"duplicate sat":    {[]*manifest.Manifest{demo, demo}, devOptions()},
		"unknown image":    {[]*manifest.Manifest{demo}, ComposeOptions{AllowUnpinned: true, Images: map[string]string{"other": "img"}}},
		"unpinned default": {[]*manifest.Manifest{demo}, pinned(devOptions())},
		"unpinned image":   {[]*manifest.Manifest{demo}, ComposeOptions{Images: map[string]string{"demo": "example.com/sat-demo:1"}}},
		"invalid image":    {[]*manifest.Manifest{demo}, ComposeOptions{AllowUnpinned: true, Images: map[string]string{"demo": "--privileged"}}},
		"invalid prefix":   {[]*manifest.Manifest{demo}, ComposeOptions{AllowUnpinned: true, ImagePrefix: "Bad Prefix", Tag: "dev"}},
	} {
		t.Run(name, func(t *testing.T) {
			if _, err := Compose(tt.sats, tt.opts); err == nil {
				t.Fatal("no error")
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
