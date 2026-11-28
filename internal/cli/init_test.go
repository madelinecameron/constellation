package cli

import (
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"reflect"
	"slices"
	"strconv"
	"strings"
	"testing"

	"google.golang.org/protobuf/encoding/protojson"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// scriptedPrompter answers by prompt title and otherwise takes each prompt's
// default, recording every title it was asked and the defaults of selects
// and inputs.
type scriptedPrompter struct {
	t        *testing.T
	answers  map[string]any
	asked    []string
	defaults map[string]string
}

func (p *scriptedPrompter) recordDefault(title, def string) {
	if p.defaults == nil {
		p.defaults = map[string]string{}
	}
	p.defaults[title] = def
}

func (p *scriptedPrompter) answer(title string) (any, bool) {
	p.asked = append(p.asked, title)
	v, ok := p.answers[title]
	return v, ok
}

func (p *scriptedPrompter) Select(title, _ string, options []choice, def string) (string, error) {
	p.recordDefault(title, def)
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
	p.recordDefault(title, def)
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

// Confirm answers a "Write <path>?" question from the answer "Write" and
// records its default under that name too.
func (p *scriptedPrompter) Confirm(title, _ string, def bool) (bool, error) {
	if strings.HasPrefix(title, "Write ") {
		title = "Write"
	}
	p.recordDefault(title, strconv.FormatBool(def))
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

const (
	scopedListSchema = `{"type": "object", "properties": {"project": {"type": "string", "description": "Project key."}, "page": {"type": "integer"}}}`
	scopedGetSchema  = `{"type": "object", "properties": {"project": {"type": "string"}, "id": {"type": "string"}}, "required": ["project", "id"]}`
	scopedNewSchema  = `{"type": "object", "properties": {"project": {"type": "string"}, "title": {"type": "string"}}}`
)

func initCapabilities(t *testing.T) []byte {
	t.Helper()
	resp := &connectorv1.GetCapabilitiesResponse{Capabilities: []*connectorv1.CapabilityDeclaration{
		{CapabilityId: "demo.list", Provider: "demo", Description: "List items.", ParameterSchemaJson: scopedListSchema},
		{CapabilityId: "demo.get", Provider: "demo", Description: "Get an item.", ParameterSchemaJson: scopedGetSchema},
		{CapabilityId: "demo.get_user", Provider: "demo", Description: "Who the token belongs to.", ParameterSchemaJson: `{}`},
		{CapabilityId: "demo.create", Provider: "demo", Description: "Create an item.", ParameterSchemaJson: scopedNewSchema},
		{CapabilityId: "demo.delete", Provider: "demo", Description: manifest.DestructivePrefix + "Delete an item.", ParameterSchemaJson: scopedGetSchema},
	}}
	out, err := protojson.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	return out
}

func newInitApp(t *testing.T, answers map[string]any) (*testApp, *scriptedPrompter) {
	t.Helper()
	return newInitAppWith(t, answers, initCapabilities(t))
}

// newInitAppWith is an app whose connector-demo image prints capabilities.
func newInitAppWith(t *testing.T, answers map[string]any, capabilities []byte) (*testApp, *scriptedPrompter) {
	t.Helper()
	ta := newTestApp(t)
	p := &scriptedPrompter{t: t, answers: answers}
	ta.Prompter = p
	ta.env[repoEnv] = fakeRepo(t)
	ta.answer("docker image inspect", nil)
	ta.answer("docker run --rm --network none --entrypoint python constellation/connector-demo:dev main.py --print-capabilities", capabilities)
	return ta, p
}

func runInit(t *testing.T, ta *testApp, args ...string) *manifest.Manifest {
	t.Helper()
	if code := ta.run(args...); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	name := "demo"
	if args[0] == "edit" {
		name = args[1]
	}
	m, err := manifest.Load(ta.home.ManifestPath(name))
	if err != nil {
		t.Fatal(err)
	}
	l, err := manifest.LoadLock(ta.home.LockPath(name))
	if err != nil {
		t.Fatal(err)
	}
	if err := l.Check(m); err != nil {
		t.Fatal(err)
	}
	return m
}

func capabilityNames(m *manifest.Manifest) []string {
	var names []string
	for _, c := range m.Capabilities {
		names = append(names, c.Name)
	}
	return names
}

func TestInitDefaultsToReadOnly(t *testing.T) {
	ta, p := newInitApp(t, nil)
	m := runInit(t, ta, "init", "demo")

	want := &manifest.Manifest{
		Name:        "demo",
		Version:     "0.1.0",
		Description: "Reads demo. Cannot change or delete anything.",
		Connector:   manifest.Connector{Svc: "svc-demo", Name: "connector-demo", Provider: "demo", Image: "constellation/connector-demo:dev"},
		Capabilities: []manifest.Capability{
			{Name: "demo.get", Effect: manifest.EffectRead},
			{Name: "demo.get_user", Effect: manifest.EffectRead},
			{Name: "demo.list", Effect: manifest.EffectRead},
		},
		Credentials: []manifest.Credential{{Kind: manifest.CredentialAPIKey, Provider: "demo"}},
		Egress:      []string{"api.demo.dev"},
		Limits:      manifest.Limits{RatePerMinute: 60, Memory: "256Mi", CPU: "500m"},
	}
	if !reflect.DeepEqual(m, want) {
		data, _ := os.ReadFile(ta.home.ManifestPath("demo"))
		t.Fatalf("sat.yaml:\n%s", data)
	}
	if wantAsked := []string{"Access", "Limit project", "Write"}; !slices.Equal(p.asked, wantAsked) {
		t.Fatalf("asked %q, want %q", p.asked, wantAsked)
	}
	if p.defaults["Access"] != string(accessRead) {
		t.Fatalf("Access default = %q", p.defaults["Access"])
	}
	if ta.runner.ran("docker build") {
		t.Fatal("rebuilt images that exist")
	}
	if !strings.Contains(ta.stderr.String(), "sat auth demo\n") || !strings.Contains(ta.stderr.String(), "sat up") {
		t.Fatalf("no next steps: %s", ta.stderr)
	}
}

func TestInitReadAndWriteAsksForApproval(t *testing.T) {
	ta, _ := newInitApp(t, map[string]any{"Access": string(accessReadWrite)})
	m := runInit(t, ta, "init", "demo")
	if got := capabilityNames(m); !slices.Equal(got, []string{"demo.create", "demo.get", "demo.get_user", "demo.list"}) {
		t.Fatalf("capabilities = %v", got)
	}
	create, _ := m.Capability("demo.create")
	if create.Effect != manifest.EffectWrite || !create.RequireApproval {
		t.Fatalf("demo.create = %+v", create)
	}
	if list, _ := m.Capability("demo.list"); list.RequireApproval {
		t.Fatal("a read needs approval")
	}
	if !strings.Contains(m.Description, "approve each change") {
		t.Fatalf("description = %q", m.Description)
	}
}

func TestInitPinsAScopeAcrossTools(t *testing.T) {
	for answer, leaf := range map[string]map[string]any{
		"alpha":        {"eq": "alpha"},
		" alpha, beta": {"in": []any{"alpha", "beta"}},
	} {
		t.Run(answer, func(t *testing.T) {
			ta, p := newInitApp(t, map[string]any{"Access": string(accessReadWrite), "Limit project": answer})
			m := runInit(t, ta, "init", "demo")
			for _, c := range m.Capabilities {
				var want map[string]any
				if c.Name != "demo.get_user" {
					want = map[string]any{"project": leaf}
				}
				if !reflect.DeepEqual(c.Pins, want) {
					t.Errorf("%s pins = %v, want %v", c.Name, c.Pins, want)
				}
			}
			if n := strings.Count(strings.Join(p.asked, "\n"), "Limit "); n != 1 {
				t.Fatalf("asked %q", p.asked)
			}
		})
	}
}

func TestInitPickTools(t *testing.T) {
	ta, p := newInitApp(t, map[string]any{"Access": string(accessPick), "Capabilities": []string{"demo.delete"}})
	m := runInit(t, ta, "init", "demo")
	if !reflect.DeepEqual(m.Capabilities, []manifest.Capability{{Name: "demo.delete", Effect: manifest.EffectDestructive, RequireApproval: true}}) {
		t.Fatalf("capabilities = %+v", m.Capabilities)
	}
	if slices.Contains(p.asked, "demo.delete") || slices.Contains(p.asked, "Pins") {
		t.Fatalf("asked %q", p.asked)
	}
}

func TestInitAsksForEgressOnlyWhenNoneIsFound(t *testing.T) {
	ta, p := newInitApp(t, map[string]any{"Egress hosts": "api.other.dev"})
	ta.answer("docker run --rm --network none --entrypoint python constellation/connector-other:dev", initCapabilities(t))
	if code := ta.run("init", "other", "--name", "demo"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	m, err := manifest.Load(ta.home.ManifestPath("demo"))
	if err != nil {
		t.Fatal(err)
	}
	if !slices.Equal(m.Egress, []string{"api.other.dev"}) || !slices.Contains(p.asked, "Egress hosts") {
		t.Fatalf("egress %v, asked %q", m.Egress, p.asked)
	}
}

func scopedDecls(t *testing.T, provider string) []byte {
	t.Helper()
	resp := &connectorv1.GetCapabilitiesResponse{Capabilities: []*connectorv1.CapabilityDeclaration{
		{CapabilityId: provider + ".get_repo", Provider: provider, ParameterSchemaJson: `{}`, RequiredScopes: []string{"repo"}},
		{CapabilityId: provider + ".delete_repo", Provider: provider, Description: manifest.DestructivePrefix, ParameterSchemaJson: `{}`, RequiredScopes: []string{"delete_repo"}},
	}}
	out, err := protojson.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	return out
}

func TestInitInfersOAuthCredentials(t *testing.T) {
	ta, p := newInitAppWith(t, nil, scopedDecls(t, "dropbox"))
	m := runInit(t, ta, "init", "demo")
	want := []manifest.Credential{{Kind: manifest.CredentialOAuth2, Provider: "dropbox", Scopes: []string{"repo"}}}
	if !reflect.DeepEqual(m.Credentials, want) {
		t.Fatalf("credentials = %+v", m.Credentials)
	}
	if !slices.Contains(m.Egress, "api.dropboxapi.com") {
		t.Fatalf("egress %v lacks the token host", m.Egress)
	}
	if len(p.asked) != 2 {
		t.Fatalf("asked %q", p.asked)
	}
}

func TestInitUsesAPIKeyWhereATokenWorks(t *testing.T) {
	ta, _ := newInitAppWith(t, nil, scopedDecls(t, "github"))
	m := runInit(t, ta, "init", "demo")
	want := []manifest.Credential{{Kind: manifest.CredentialAPIKey, Provider: "github"}}
	if !reflect.DeepEqual(m.Credentials, want) {
		t.Fatalf("credentials = %+v", m.Credentials)
	}
	if slices.Contains(m.Egress, "github.com") {
		t.Fatalf("egress %v has the OAuth token host", m.Egress)
	}

	ta, p := newInitAppWith(t, map[string]any{"Capabilities": []string{"github.get_repo"}}, scopedDecls(t, "github"))
	runInit(t, ta, "init", "demo", "--advanced")
	if p.defaults["Credentials"] != "api_key" {
		t.Fatalf("advanced default = %q", p.defaults["Credentials"])
	}
}

func TestInitAdvancedAsksEverything(t *testing.T) {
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
	m := runInit(t, ta, "init", "demo", "--advanced")
	want := []manifest.Capability{
		{Name: "demo.create", Effect: manifest.EffectWrite, Pins: map[string]any{"project": map[string]any{"in": []any{"alpha", "beta"}}}},
		{Name: "demo.list", Effect: manifest.EffectRead, Pins: map[string]any{"page": map[string]any{"gte": json.Number("1")}}},
	}
	if !reflect.DeepEqual(m.Capabilities, want) || m.Description != "Create and list demo items." {
		data, _ := os.ReadFile(ta.home.ManifestPath("demo"))
		t.Fatalf("sat.yaml:\n%s", data)
	}
	for _, title := range []string{"demo.create", "Credentials", "Egress hosts", "Other egress hosts"} {
		if !slices.Contains(p.asked, title) {
			t.Errorf("did not ask %q", title)
		}
	}
	if slices.Contains(p.asked, "Access") || slices.Contains(p.asked, "demo.list") {
		t.Fatalf("asked %q", p.asked)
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
	ta, _ := newInitApp(t, nil)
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
	ta, _ := newInitApp(t, nil)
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
func TestEditStartsFromTheSat(t *testing.T) {
	ta, p := newInitApp(t, map[string]any{
		"Capabilities": []string{"demo.create", "demo.delete"},
		"Write":        true,
	})
	ta.addSat(t, demoSat)
	m := runInit(t, ta, "edit", "demo")
	if p.defaults["Write"] != "false" {
		t.Errorf("a widening edit defaults Write to %s, want false", p.defaults["Write"])
	}

	if p.defaults["Access"] != string(accessPick) || p.defaults["Limit project"] != "alpha" {
		t.Fatalf("defaults = %v", p.defaults)
	}
	create, _ := m.Capability("demo.create")
	if create.Effect != manifest.EffectWrite || create.RequireApproval ||
		!reflect.DeepEqual(create.Pins, map[string]any{"project": map[string]any{"eq": "alpha"}}) {
		t.Fatalf("demo.create = %+v", create)
	}
	del, ok := m.Capability("demo.delete")
	if !ok || del.Effect != manifest.EffectDestructive || !del.RequireApproval ||
		!reflect.DeepEqual(del.Pins, map[string]any{"project": map[string]any{"eq": "alpha"}}) {
		t.Fatalf("demo.delete = %+v", del)
	}
	if _, ok := m.Capability("demo.list"); ok {
		t.Fatal("demo.list was kept after being deselected")
	}
	if m.Limits != (manifest.Limits{Memory: "128Mi", CPU: "250m"}) || !slices.Equal(m.Egress, []string{"api.demo.example"}) {
		t.Fatalf("limits %+v, egress %v", m.Limits, m.Egress)
	}
	if !reflect.DeepEqual(m.Credentials, []manifest.Credential{{Kind: manifest.CredentialAPIKey, Provider: "demo"}}) {
		t.Fatalf("credentials = %+v", m.Credentials)
	}
	if m.Connector.Image != connectorImage("demo") {
		t.Fatalf("image = %s", m.Connector.Image)
	}
	out := ta.stdout.String()
	if !strings.Contains(out, "WIDENS") || !strings.Contains(out, "demo.delete") {
		t.Fatalf("no widening diff shown: %s", out)
	}
}

func TestEditDefaultsToTheSatsAccessLevel(t *testing.T) {
	ta, p := newInitApp(t, map[string]any{"Limit project": "", "Write": true})
	ta.addSat(t, `name: demo
version: 0.1.0
connector: {svc: svc-demo, name: connector-demo, provider: demo, image: constellation/connector-demo:dev}
capabilities:
  - {name: demo.get, effect: read, pins: {project: {in: [alpha, beta]}}}
  - {name: demo.list, effect: read, pins: {project: {in: [alpha, beta]}, page: {gte: 1}}}
  - {name: demo.get_user, effect: read}
credentials:
  - {kind: api_key, provider: demo}
egress: [api.demo.dev]
`)
	m := runInit(t, ta, "edit", "demo")
	if p.defaults["Access"] != string(accessRead) || p.defaults["Limit project"] != "alpha, beta" {
		t.Fatalf("defaults = %v", p.defaults)
	}
	get, _ := m.Capability("demo.get")
	list, _ := m.Capability("demo.list")
	if get.Pins != nil || !reflect.DeepEqual(list.Pins, map[string]any{"page": map[string]any{"gte": json.Number("1")}}) {
		t.Fatalf("pins: get %v, list %v", get.Pins, list.Pins)
	}
	if !strings.Contains(ta.stdout.String(), "WIDENS") {
		t.Fatalf("no widening diff shown: %s", ta.stdout)
	}
}

func TestEditAdvanced(t *testing.T) {
	ta, p := newInitApp(t, map[string]any{
		"Capabilities": []string{"demo.create", "demo.delete"},
		"Write":        true,
	})
	ta.addSat(t, demoSat)
	m := runInit(t, ta, "edit", "demo", "--advanced")
	create, _ := m.Capability("demo.create")
	if !reflect.DeepEqual(create.Pins, map[string]any{"project": map[string]any{"eq": "alpha"}}) {
		t.Fatalf("demo.create pins = %v", create.Pins)
	}
	del, ok := m.Capability("demo.delete")
	if !ok || del.Effect != manifest.EffectDestructive || !del.RequireApproval || del.Pins != nil {
		t.Fatalf("demo.delete = %+v", del)
	}
	if !slices.Contains(p.asked, "demo.delete") || !slices.Contains(p.asked, "Reconfigure") {
		t.Fatalf("asked %q", p.asked)
	}
	if !strings.Contains(ta.stdout.String(), "WIDENS") {
		t.Fatalf("no widening diff shown: %s", ta.stdout)
	}
}

// newGitHubEditApp is an app holding the reference github-issues sat, whose
// connector-github image declares the capabilities it uses and one that
// deletes.
func newGitHubEditApp(t *testing.T, answers map[string]any) *testApp {
	t.Helper()
	const (
		repoSchema    = `{"type": "object", "properties": {"owner": {"type": "string"}, "repo": {"type": "string"}}}`
		issueSchema   = `{"type": "object", "properties": {"owner": {"type": "string"}, "repo": {"type": "string"}, "number": {"type": "integer"}}}`
		createSchema  = `{"type": "object", "properties": {"owner": {"type": "string"}, "repo": {"type": "string"}, "title": {"type": "string"}, "assignees": {"type": "array"}}}`
		commentSchema = `{"type": "object", "properties": {"owner": {"type": "string"}, "repo": {"type": "string"}, "number": {"type": "integer"}, "body": {"type": "string"}}}`
	)
	resp := &connectorv1.GetCapabilitiesResponse{Capabilities: []*connectorv1.CapabilityDeclaration{
		{CapabilityId: "github.get_authenticated_user", Provider: "github", ParameterSchemaJson: `{}`},
		{CapabilityId: "github.get_repo", Provider: "github", ParameterSchemaJson: repoSchema},
		{CapabilityId: "github.list_issues", Provider: "github", ParameterSchemaJson: repoSchema},
		{CapabilityId: "github.get_issue", Provider: "github", ParameterSchemaJson: issueSchema},
		{CapabilityId: "github.create_issue", Provider: "github", ParameterSchemaJson: createSchema},
		{CapabilityId: "github.create_issue_comment", Provider: "github", ParameterSchemaJson: commentSchema},
		{CapabilityId: "github.delete_repo", Provider: "github", Description: manifest.DestructivePrefix + "Delete a repository.", ParameterSchemaJson: repoSchema},
	}}
	caps, err := protojson.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	ta, _ := newInitAppWith(t, answers, nil)
	ta.answer("docker run --rm --network none --entrypoint python constellation/connector-github:dev main.py --print-capabilities", caps)
	if err := os.MkdirAll(filepath.Join(ta.env[repoEnv], "connectors", "svc-developer-tools", "connector-github"), 0o755); err != nil {
		t.Fatal(err)
	}
	data, err := os.ReadFile("../../sats/github-issues/sat.yaml")
	if err != nil {
		t.Fatal(err)
	}
	ta.addSat(t, string(data))
	return ta
}

func TestEditWithSameAnswersChangesNothing(t *testing.T) {
	ta := newGitHubEditApp(t, nil)
	old, err := manifest.Load(ta.home.ManifestPath("github-issues"))
	if err != nil {
		t.Fatal(err)
	}
	slices.SortFunc(old.Capabilities, func(a, b manifest.Capability) int { return strings.Compare(a.Name, b.Name) })
	m := runInit(t, ta, "edit", "github-issues")
	if !reflect.DeepEqual(m, old) {
		data, _ := os.ReadFile(ta.home.ManifestPath("github-issues"))
		t.Fatalf("sat.yaml rewritten:\n%s", data)
	}
	if !strings.Contains(ta.stdout.String(), "no changes") {
		t.Fatalf("diff = %s", ta.stdout)
	}
}

func TestEditChangingTheScopeReportsIt(t *testing.T) {
	for _, tt := range []struct {
		answer, message string
		class           Class
	}{
		{"other-repo", `added ["other-repo"], removed ["example-repo"]`, Widens},
		{"example-repo, other-repo", `added ["other-repo"]`, Widens},
	} {
		t.Run(tt.answer, func(t *testing.T) {
			ta := newGitHubEditApp(t, map[string]any{"Limit repo": tt.answer, "Write": true})
			old, err := manifest.Load(ta.home.ManifestPath("github-issues"))
			if err != nil {
				t.Fatal(err)
			}
			m := runInit(t, ta, "edit", "github-issues")
			changes := Diff(old, m)
			if len(changes) != 5 {
				t.Fatalf("changes = %+v", changes)
			}
			for _, c := range changes {
				if c.Class != tt.class || !strings.HasSuffix(c.Path, ".pins.repo.in") || c.Message != tt.message {
					t.Fatalf("change = %+v", c)
				}
			}
			if !strings.Contains(ta.stdout.String(), "5 widening, 0 narrowing, 0 neutral") {
				t.Fatalf("diff = %s", ta.stdout)
			}
		})
	}
}

func TestEditWideningDefaultsToNotWriting(t *testing.T) {
	ta := newGitHubEditApp(t, map[string]any{"Limit repo": "other-repo"})
	before, err := os.ReadFile(ta.home.ManifestPath("github-issues"))
	if err != nil {
		t.Fatal(err)
	}
	if code := ta.run("edit", "github-issues"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if !strings.Contains(ta.stderr.String(), "more access") || !strings.Contains(ta.stderr.String(), "nothing written") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
	after, _ := os.ReadFile(ta.home.ManifestPath("github-issues"))
	if string(after) != string(before) {
		t.Fatal("sat.yaml written although the widening confirm defaults to no")
	}
}

func TestEditShowsSchemaChanges(t *testing.T) {
	ta := newGitHubEditApp(t, nil)
	runInit(t, ta, "edit", "github-issues")
	lock, err := manifest.LoadLock(ta.home.LockPath("github-issues"))
	if err != nil {
		t.Fatal(err)
	}
	for i, c := range lock.Capabilities {
		if c.Name == "github.create_issue_comment" {
			lock.Capabilities[i].SchemaSHA256 = strings.Repeat("0", 64)
		}
	}
	if err := manifest.WriteLock(ta.home.LockPath("github-issues"), lock); err != nil {
		t.Fatal(err)
	}
	ta.stdout.Reset()
	if code := ta.run("edit", "github-issues"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if !strings.Contains(ta.stdout.String(), "WIDENS   capabilities[github.create_issue_comment].schema") {
		t.Fatalf("schema change not shown: %s", ta.stdout)
	}
	if strings.Contains(ta.stdout.String(), "no changes") {
		t.Fatalf("a schema change shows as no changes: %s", ta.stdout)
	}
	if !strings.Contains(ta.stderr.String(), "nothing written") {
		t.Fatalf("stderr = %s", ta.stderr)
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
	ta, _ := newInitApp(t, map[string]any{})
	ta.Prompter.(*scriptedPrompter).answers["Write"] = false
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

func TestDeclaredEffectBeatsTheName(t *testing.T) {
	for _, tt := range []struct {
		d     *connectorv1.CapabilityDeclaration
		want  manifest.Effect
		label string
	}{
		{&connectorv1.CapabilityDeclaration{CapabilityId: "x.get_token", Effect: connectorv1.Effect_EFFECT_WRITE}, manifest.EffectWrite, "[write]"},
		{&connectorv1.CapabilityDeclaration{CapabilityId: "x.sync", Effect: connectorv1.Effect_EFFECT_READ}, manifest.EffectRead, "[read]"},
		{&connectorv1.CapabilityDeclaration{CapabilityId: "x.get_thing", Effect: connectorv1.Effect_EFFECT_DESTRUCTIVE}, manifest.EffectDestructive, "[destructive]"},
		{&connectorv1.CapabilityDeclaration{CapabilityId: "x.purge", Description: manifest.DestructivePrefix + "Purge."}, manifest.EffectDestructive, "[destructive]"},
		{&connectorv1.CapabilityDeclaration{CapabilityId: "x.get_thing"}, manifest.EffectRead, "[read] (guessed)"},
		{&connectorv1.CapabilityDeclaration{CapabilityId: "x.sync"}, manifest.EffectWrite, "[write] (guessed)"},
	} {
		if got := guessEffect(tt.d); got != tt.want {
			t.Errorf("%s effect = %s, want %s", tt.d.GetCapabilityId(), got, tt.want)
		}
		if got := effectLabel(tt.d); got != tt.label {
			t.Errorf("%s label = %q, want %q", tt.d.GetCapabilityId(), got, tt.label)
		}
	}
}
