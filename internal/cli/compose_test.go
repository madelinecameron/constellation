package cli

import (
	"flag"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"go.yaml.in/yaml/v3"

	"github.com/madelinecameron/constellation/internal/home"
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

var referenceSats = []string{"gmail-triage", "github-issues", "calendar-scheduler"}

func loadReferenceSats(t *testing.T) []*manifest.Manifest {
	t.Helper()
	var sats []*manifest.Manifest
	for _, name := range referenceSats {
		m, err := manifest.Load(filepath.Join("../../sats", name, "sat.yaml"))
		if err != nil {
			t.Fatal(err)
		}
		sats = append(sats, m)
	}
	return sats
}

func testComposeOptions(names ...string) ComposeOptions {
	opts := ComposeOptions{
		Project:   "constellation",
		Home:      home.Home{Root: "/home/user/.config/constellation"},
		Endpoints: Endpoints{},
	}
	for i, name := range names {
		opts.Endpoints[name] = Endpoint{Port: firstPort + i, Token: strings.Repeat(string(rune('a'+i)), 64)}
	}
	return opts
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
	golden(t, "compose.golden.yaml", mustCompose(t, loadReferenceSats(t), testComposeOptions(referenceSats...)))
}

func TestComposeDefaultLimits(t *testing.T) {
	noLimits := strings.Replace(demoSat, "limits: {memory: 128Mi, cpu: 250m}\n", "", 1)
	out := mustCompose(t, []*manifest.Manifest{parseManifest(t, noLimits)}, testComposeOptions("demo"))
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

func TestComposeEscapesDollarInSatDir(t *testing.T) {
	opts := testComposeOptions("demo")
	opts.Home = home.Home{Root: "/home/$user"}
	var got struct {
		Services map[string]struct {
			Volumes []composeVolume `yaml:"volumes"`
		} `yaml:"services"`
	}
	if err := yaml.Unmarshal(mustCompose(t, []*manifest.Manifest{parseManifest(t, demoSat)}, opts), &got); err != nil {
		t.Fatal(err)
	}
	if src := got.Services["demo"].Volumes[0].Source; src != "/home/$$user/sats/demo" {
		t.Errorf("sat dir source = %q", src)
	}
}

func TestComposeErrors(t *testing.T) {
	demo := parseManifest(t, demoSat)
	for name, tt := range map[string]struct {
		sats []*manifest.Manifest
		opts ComposeOptions
	}{
		"duplicate sat": {[]*manifest.Manifest{demo, demo}, testComposeOptions("demo")},
		"no endpoint":   {[]*manifest.Manifest{demo}, testComposeOptions("other")},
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
