package cli

import (
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"reflect"
	"slices"
	"strings"
	"testing"

	"google.golang.org/protobuf/encoding/protojson"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// scriptedPrompter answers by prompt title and otherwise takes each prompt's
// default, recording every title it was asked.
type scriptedPrompter struct {
	t       *testing.T
	answers map[string]any
	asked   []string
}

func (p *scriptedPrompter) answer(title string) (any, bool) {
	p.asked = append(p.asked, title)
	v, ok := p.answers[title]
	return v, ok
}

func (p *scriptedPrompter) Select(title, _ string, options []choice, def string) (string, error) {
	if v, ok := p.answer(title); ok {
		return v.(string), nil
	}
	return def, nil
}

func (p *scriptedPrompter) MultiSelect(title, _ string, options []choice, validate func([]string) error) ([]string, error) {
	v, ok := p.answer(title)
	var picked []string
	if ok {
		picked = v.([]string)
	} else {
		for _, o := range options {
			if o.Selected {
				picked = append(picked, o.Value)
			}
		}
	}
	if validate != nil {
		if err := validate(picked); err != nil {
			p.t.Fatalf("%s: %v", title, err)
		}
	}
	return picked, nil
}

func (p *scriptedPrompter) Input(title, _, def string, validate func(string) error) (string, error) {
	v := def
	if a, ok := p.answer(title); ok {
		v = a.(string)
	}
	if validate != nil {
		if err := validate(v); err != nil {
			p.t.Fatalf("%s: %v", title, err)
		}
	}
	return v, nil
}

func (p *scriptedPrompter) Confirm(title, _ string, def bool) (bool, error) {
	if v, ok := p.answer(title); ok {
		return v.(bool), nil
	}
	return def, nil
}

// fakeRepo is a checkout with one connector, connectors/svc-demo/connector-demo.
func fakeRepo(t *testing.T) string {
	t.Helper()
	repo := t.TempDir()
	files := map[string]string{
		"images/sat/Dockerfile":                                "FROM scratch\n",
		"connectors/svc-demo/connector-demo/main.py":           "",
		"connectors/svc-demo/connector-demo/adapter.py":        `BASE = "https://api.demo.dev/v1"` + "\n",
		"connectors/svc-demo/connector-demo/test_adapter.py":   `URL = "https://evil.test.dev"` + "\n",
		"connectors/svc-demo/connector-demo/fixtures/x.py":     `URL = "https://fixture.demo.dev"` + "\n",
		"connectors/svc-other/connector-other/main.py":         "",
		"connectors/svc-other/connector-other/docs_example.py": `URL = "https://docs.example.com"` + "\n",
	}
	for name, body := range files {
		path := filepath.Join(repo, name)
		if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(path, []byte(body), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	return repo
}

func initCapabilities(t *testing.T) []byte {
	t.Helper()
	resp := &connectorv1.GetCapabilitiesResponse{Capabilities: []*connectorv1.CapabilityDeclaration{
		{CapabilityId: "demo.list", Provider: "demo", Description: "List items.", ParameterSchemaJson: listSchema},
		{CapabilityId: "demo.create", Provider: "demo", Description: "Create an item.", ParameterSchemaJson: createSchema},
		{CapabilityId: "demo.delete", Provider: "demo", Description: manifest.DestructivePrefix + "Delete an item.", ParameterSchemaJson: `{}`},
	}}
	out, err := protojson.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	return out
}

func newInitApp(t *testing.T, answers map[string]any) (*testApp, *scriptedPrompter) {
	t.Helper()
	ta := newTestApp(t)
	p := &scriptedPrompter{t: t, answers: answers}
	ta.Prompter = p
	ta.env[repoEnv] = fakeRepo(t)
	ta.answer("docker image inspect", nil)
	ta.answer("docker run --rm --network none --entrypoint python constellation/connector-demo:dev main.py --print-capabilities", initCapabilities(t))
	return ta, p
}

func TestInitWritesAndLocksANewSat(t *testing.T) {
	ta, p := newInitApp(t, map[string]any{
		"Description":                     "Create and list demo items.",
		"Capabilities":                    []string{"demo.list", "demo.create"},
		"Pins":                            []string{"demo.create", "demo.list"},
		"Arguments of demo.create to pin": []string{"project"},
		"How to pin demo.create.project":  []string{"in"},
		"demo.create.project in":          "alpha, beta",
		"Arguments of demo.list to pin":   []string{"page"},
		"How to pin demo.list.page":       []string{"gte"},
		"demo.list.page gte":              "1",
	})
	if code := ta.run("init", "demo"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}

	m, err := manifest.Load(ta.home.ManifestPath("demo"))
	if err != nil {
		t.Fatal(err)
	}
	want := &manifest.Manifest{
		Name:        "demo",
		Version:     "0.1.0",
		Description: "Create and list demo items.",
		Connector:   manifest.Connector{Svc: "svc-demo", Name: "connector-demo", Provider: "demo", Image: "constellation/connector-demo:dev"},
		Capabilities: []manifest.Capability{
			{Name: "demo.create", Effect: manifest.EffectWrite, Pins: map[string]any{"project": map[string]any{"in": []any{"alpha", "beta"}}}},
			{Name: "demo.list", Effect: manifest.EffectRead, Pins: map[string]any{"page": map[string]any{"gte": json.Number("1")}}},
		},
		Credentials: []manifest.Credential{{Kind: manifest.CredentialAPIKey, Provider: "demo"}},
		Egress:      []string{"api.demo.dev"},
		Limits:      manifest.Limits{RatePerMinute: 60, Memory: "256Mi", CPU: "500m"},
	}
	if !reflect.DeepEqual(m, want) {
		data, _ := os.ReadFile(ta.home.ManifestPath("demo"))
		t.Fatalf("sat.yaml:\n%s", data)
	}

	l, err := manifest.LoadLock(ta.home.LockPath("demo"))
	if err != nil {
		t.Fatal(err)
	}
	if h, _ := l.SchemaSHA256("demo.create"); h != mustHash(t, createSchema) {
		t.Fatalf("demo.create locked to %s", h)
	}
	if err := l.Check(m); err != nil {
		t.Fatal(err)
	}
	if ta.runner.ran("docker build") {
		t.Fatal("rebuilt images that exist")
	}
	if slices.Contains(p.asked, "demo.list") {
		t.Fatal("asked about a capability named as a read")
	}
	if !slices.Contains(p.asked, "demo.create") {
		t.Fatal("did not ask to confirm the guessed effect of demo.create")
	}
	if !strings.Contains(ta.stderr.String(), "sat auth demo\n") || !strings.Contains(ta.stderr.String(), "sat up") {
		t.Fatalf("no next steps: %s", ta.stderr)
	}
}

func TestInitNamesTheSat(t *testing.T) {
	ta, _ := newInitApp(t, map[string]any{"Capabilities": []string{"demo.list"}})
	if code := ta.run("init", "connector-demo", "--name", "demo-reader"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	m, err := manifest.Load(ta.home.ManifestPath("demo-reader"))
	if err != nil {
		t.Fatal(err)
	}
	if m.Name != "demo-reader" {
		t.Fatalf("name = %s", m.Name)
	}
}

func dockerBuilds(ta *testApp) []string {
	var builds []string
	for _, c := range ta.runner.calls {
		if s := c.String(); strings.HasPrefix(s, "docker build") {
			builds = append(builds, s)
		}
	}
	return builds
}

func TestInitBuildsMissingImages(t *testing.T) {
	ta, _ := newInitApp(t, map[string]any{"Capabilities": []string{"demo.list"}})
	ta.runner.answers["docker image inspect"] = func(call) ([]byte, error) { return nil, errors.New("no such image") }
	ta.answer("docker build", nil)
	if code := ta.run("init", "demo"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	builds := dockerBuilds(ta)
	if len(builds) != 2 {
		t.Fatalf("builds = %q", builds)
	}
	if !strings.Contains(builds[0], "-t constellation/sat-base:dev") {
		t.Errorf("first build = %s", builds[0])
	}
	want := "docker build -f images/sat/Dockerfile --build-arg BASE=constellation/sat-base:dev -t constellation/connector-demo:dev " + filepath.Join(ta.env[repoEnv], "connectors/svc-demo/connector-demo")
	if builds[1] != want {
		t.Errorf("second build = %s, want %s", builds[1], want)
	}
	for _, c := range ta.runner.calls {
		if strings.HasPrefix(c.String(), "docker build") && c.dir != ta.env[repoEnv] {
			t.Errorf("built in %s", c.dir)
		}
	}
}

func TestInitRebuild(t *testing.T) {
	ta, _ := newInitApp(t, map[string]any{"Capabilities": []string{"demo.list"}})
	ta.answer("docker build", nil)
	if code := ta.run("init", "demo", "--rebuild"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if builds := dockerBuilds(ta); len(builds) != 2 {
		t.Fatalf("builds = %q", builds)
	}
}

func TestInitRefusesAnExistingSat(t *testing.T) {
	ta, _ := newInitApp(t, nil)
	ta.addSat(t, demoSat)
	if code := ta.run("init", "demo"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), "sat edit demo") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
}

func TestInitErrors(t *testing.T) {
	for name, args := range map[string][]string{
		"no connector":      {"init"},
		"unknown connector": {"init", "nope"},
		"bad name":          {"init", "demo", "--name", "Demo"},
	} {
		t.Run(name, func(t *testing.T) {
			ta, _ := newInitApp(t, nil)
			if code := ta.run(args...); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
		})
	}
}

func TestEditKeepsUnchangedCapabilities(t *testing.T) {
	ta, p := newInitApp(t, map[string]any{
		"Capabilities": []string{"demo.create", "demo.delete"},
	})
	ta.addSat(t, demoSat)
	if code := ta.run("edit", "demo"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	m, err := manifest.Load(ta.home.ManifestPath("demo"))
	if err != nil {
		t.Fatal(err)
	}
	create, _ := m.Capability("demo.create")
	if !reflect.DeepEqual(create.Pins, map[string]any{"project": map[string]any{"eq": "alpha"}}) {
		t.Fatalf("demo.create pins = %v", create.Pins)
	}
	del, ok := m.Capability("demo.delete")
	if !ok || del.Effect != manifest.EffectDestructive || !del.RequireApproval {
		t.Fatalf("demo.delete = %+v", del)
	}
	if _, ok := m.Capability("demo.list"); ok {
		t.Fatal("demo.list was kept after being deselected")
	}
	if !slices.Contains(p.asked, "demo.delete") {
		t.Fatal("did not ask whether demo.delete needs approval")
	}
	if m.Limits != (manifest.Limits{Memory: "128Mi", CPU: "250m"}) || !slices.Equal(m.Egress, []string{"api.demo.example"}) {
		t.Fatalf("limits %+v, egress %v", m.Limits, m.Egress)
	}
	if !strings.Contains(ta.stdout.String(), "WIDENS") {
		t.Fatalf("no widening diff shown: %s", ta.stdout)
	}
	l, err := manifest.LoadLock(ta.home.LockPath("demo"))
	if err != nil {
		t.Fatal(err)
	}
	if err := l.Check(m); err != nil {
		t.Fatal(err)
	}
}

func TestEditUnknownSat(t *testing.T) {
	ta, _ := newInitApp(t, nil)
	if code := ta.run("edit", "demo"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), "sat init <connector> --name demo") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
}

func TestInitWritesNothingWhenDeclined(t *testing.T) {
	ta, _ := newInitApp(t, map[string]any{"Capabilities": []string{"demo.list"}})
	ta.Prompter.(*scriptedPrompter).answers["Write "+ta.home.ManifestPath("demo")+"?"] = false
	if code := ta.run("init", "demo"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if _, err := os.Stat(ta.home.SatDir("demo")); !os.IsNotExist(err) {
		t.Fatalf("sat directory created: %v", err)
	}
}

func TestInitAndEditNeedATerminal(t *testing.T) {
	for _, args := range [][]string{{"init", "demo"}, {"edit", "demo"}} {
		ta := newTestApp(t)
		if code := ta.run(args...); code != ExitError {
			t.Fatalf("%v exit = %d", args, code)
		}
		if !strings.Contains(ta.stderr.String(), "interactive terminal") {
			t.Fatalf("stderr = %s", ta.stderr)
		}
	}
}

func TestConnectorHostsSkipsTestsAndExamples(t *testing.T) {
	repo := fakeRepo(t)
	hosts, err := connectorHosts(filepath.Join(repo, "connectors", "svc-demo", "connector-demo"))
	if err != nil {
		t.Fatal(err)
	}
	if !slices.Equal(hosts, []string{"api.demo.dev"}) {
		t.Fatalf("hosts = %v", hosts)
	}
}
