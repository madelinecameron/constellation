package cli

import (
	"os"
	"reflect"
	"slices"
	"strings"
	"testing"

	"google.golang.org/protobuf/encoding/protojson"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/manifest"
)

const (
	repoRoleSchema   = `{"type": "object", "properties": {"owner": {"type": "string", "x-scope": "account"}, "repo": {"type": "string", "x-scope": "repository"}}, "required": ["owner", "repo"]}`
	orgRoleSchema    = `{"type": "object", "properties": {"org": {"type": "string", "x-scope": "account"}, "page": {"type": "integer"}}}`
	userRoleSchema   = `{"type": "object", "properties": {"username": {"type": "string", "x-scope": "account"}}}`
	searchRoleSchema = `{"type": "object", "properties": {"q": {"type": "string"}}}`
	issueRoleSchema  = `{"type": "object", "properties": {"owner": {"type": "string", "x-scope": "account"}, "repo": {"type": "string", "x-scope": "repository"}, "title": {"type": "string"}}, "required": ["owner", "repo"]}`
)

var (
	read        = connectorv1.Effect_EFFECT_READ
	write       = connectorv1.Effect_EFFECT_WRITE
	destructive = connectorv1.Effect_EFFECT_DESTRUCTIVE
)

func roleDecls(t *testing.T, repositoryIgnoresCase bool) []byte {
	t.Helper()
	decl := func(id string, effect connectorv1.Effect, schema string) *connectorv1.CapabilityDeclaration {
		return &connectorv1.CapabilityDeclaration{CapabilityId: id, Provider: "github", Description: id + ".", Effect: effect, ParameterSchemaJson: schema}
	}
	rateLimit := decl("github.get_rate_limit", read, `{}`)
	rateLimit.Unscoped = true
	resp := &connectorv1.GetCapabilitiesResponse{
		Capabilities: []*connectorv1.CapabilityDeclaration{
			decl("github.get_repo", read, repoRoleSchema),
			decl("github.list_org_members", read, orgRoleSchema),
			decl("github.get_user", read, userRoleSchema),
			rateLimit,
			decl("github.search_code", read, searchRoleSchema),
			decl("github.list_public_gists", read, `{}`),
			decl("github.create_issue", write, issueRoleSchema),
			decl("github.create_gist", write, searchRoleSchema),
			decl("github.delete_repo", destructive, repoRoleSchema),
		},
		ScopeRoles: []*connectorv1.ScopeRole{
			{Name: "account", Label: "GitHub account", Description: "The user or organization the tools act on.", CaseInsensitive: true},
			{Name: "repository", Label: "Repository", Description: "A repository name within the account.", CaseInsensitive: repositoryIgnoresCase},
		},
	}
	out, err := protojson.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	return out
}

var (
	accountPin         = map[string]any{"inFold": []any{"madelinecameron", "6rhinos"}, "present": "required"}
	optionalAccountPin = map[string]any{"inFold": []any{"madelinecameron", "6rhinos"}}
)

func TestInitAsksOncePerScopeRole(t *testing.T) {
	ta, p := newInitAppWith(t, map[string]any{"Limit GitHub account": "madelinecameron, 6rhinos"}, roleDecls(t, true))
	m := runInit(t, ta, "init", "demo")

	if want := []string{"Limit GitHub account", "Limit Repository", "Access", "Write"}; !slices.Equal(p.asked, want) {
		t.Fatalf("asked %q, want %q", p.asked, want)
	}
	want := []manifest.Capability{
		{Name: "github.get_rate_limit", Effect: manifest.EffectRead},
		{Name: "github.get_repo", Effect: manifest.EffectRead, Pins: map[string]any{"owner": accountPin}},
		{Name: "github.get_user", Effect: manifest.EffectRead, Pins: map[string]any{"username": optionalAccountPin}},
		{Name: "github.list_org_members", Effect: manifest.EffectRead, Pins: map[string]any{"org": optionalAccountPin}},
	}
	if !reflect.DeepEqual(m.Capabilities, want) {
		t.Fatalf("capabilities = %+v", m.Capabilities)
	}
	stderr := ta.stderr.String()
	if !strings.Contains(stderr, "Left out 2 tools that cannot be limited to GitHub account. Add them with Pick tools:\n  github.list_public_gists, github.search_code\n") {
		t.Fatalf("stderr = %s", stderr)
	}
}

func TestInitLimitingEveryRoleLeavesOutWhatCannotBeLimited(t *testing.T) {
	ta, _ := newInitAppWith(t, map[string]any{
		"Limit GitHub account": "madelinecameron, 6rhinos",
		"Limit Repository":     "constellation",
		"Access":               string(accessReadWrite),
	}, roleDecls(t, true))
	m := runInit(t, ta, "init", "demo")

	repoPin := map[string]any{"inFold": []any{"constellation"}, "present": "required"}
	want := []manifest.Capability{
		{Name: "github.create_issue", Effect: manifest.EffectWrite, RequireApproval: true, Pins: map[string]any{"owner": accountPin, "repo": repoPin}},
		{Name: "github.get_rate_limit", Effect: manifest.EffectRead},
		{Name: "github.get_repo", Effect: manifest.EffectRead, Pins: map[string]any{"owner": accountPin, "repo": repoPin}},
	}
	if !reflect.DeepEqual(m.Capabilities, want) {
		t.Fatalf("capabilities = %+v", m.Capabilities)
	}
	stderr := ta.stderr.String()
	for _, s := range []string{"Left out 5 tools that cannot be limited to GitHub account and Repository", "github.create_gist", "github.get_user", "github.list_org_members"} {
		if !strings.Contains(stderr, s) {
			t.Errorf("stderr lacks %q: %s", s, stderr)
		}
	}
	if strings.Contains(stderr, "github.delete_repo") {
		t.Errorf("a destructive tool is listed as left out: %s", stderr)
	}
}

func TestInitCaseSensitiveRolePinsWithEqOrIn(t *testing.T) {
	for answer, leaf := range map[string]map[string]any{
		"constellation":       {"eq": "constellation", "present": "required"},
		"constellation, sats": {"in": []any{"constellation", "sats"}, "present": "required"},
	} {
		t.Run(answer, func(t *testing.T) {
			ta, _ := newInitAppWith(t, map[string]any{"Limit Repository": answer}, roleDecls(t, false))
			m := runInit(t, ta, "init", "demo")
			repo, _ := m.Capability("github.get_repo")
			if !reflect.DeepEqual(repo.Pins, map[string]any{"repo": leaf}) {
				t.Fatalf("pins = %v", repo.Pins)
			}
		})
	}
}

func TestInitNoRoleLimitKeepsEveryTool(t *testing.T) {
	ta, _ := newInitAppWith(t, nil, roleDecls(t, true))
	m := runInit(t, ta, "init", "demo")
	if got := capabilityNames(m); len(got) != 6 {
		t.Fatalf("capabilities = %v", got)
	}
	for _, c := range m.Capabilities {
		if c.Pins != nil {
			t.Errorf("%s pins = %v", c.Name, c.Pins)
		}
	}
	if strings.Contains(ta.stderr.String(), "Left out") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
}

func TestInitPickToolsWarnsAboutUnlimitedTools(t *testing.T) {
	ta, _ := newInitAppWith(t, map[string]any{
		"Limit GitHub account": "madelinecameron",
		"Access":               string(accessPick),
		"Capabilities":         []string{"github.get_repo", "github.search_code"},
	}, roleDecls(t, true))
	m := runInit(t, ta, "init", "demo")
	if got := capabilityNames(m); !slices.Equal(got, []string{"github.get_repo", "github.search_code"}) {
		t.Fatalf("capabilities = %v", got)
	}
	search, _ := m.Capability("github.search_code")
	if search.Pins != nil {
		t.Fatalf("search_code pins = %v", search.Pins)
	}
	stderr := ta.stderr.String()
	if !strings.Contains(stderr, "Warning: 1 picked tool cannot be limited to GitHub account and can act outside it:\n  github.search_code\n") {
		t.Fatalf("stderr = %s", stderr)
	}
	if strings.Contains(stderr, "Left out") {
		t.Fatalf("stderr = %s", stderr)
	}
}

func TestEditRoleQuestionsDefaultToTheSatsPins(t *testing.T) {
	ta, p := newInitAppWith(t, map[string]any{"Limit GitHub account": "madelinecameron, 6rhinos"}, roleDecls(t, true))
	runInit(t, ta, "init", "demo")
	ta.stdout.Reset()

	p.answers = nil
	p.asked = nil
	m := runInit(t, ta, "edit", "demo")
	if p.defaults["Limit GitHub account"] != "madelinecameron, 6rhinos" || p.defaults["Limit Repository"] != "" {
		t.Fatalf("defaults = %v", p.defaults)
	}
	if p.defaults["Access"] != string(accessRead) {
		t.Fatalf("Access default = %q", p.defaults["Access"])
	}
	if !strings.Contains(ta.stdout.String(), "no changes") {
		t.Fatalf("diff = %s", ta.stdout)
	}
	if got := capabilityNames(m); len(got) != 4 {
		t.Fatalf("capabilities = %v", got)
	}

	p.answers = map[string]any{"Limit GitHub account": "", "Write": true}
	m = runInit(t, ta, "edit", "demo")
	repo, _ := m.Capability("github.get_repo")
	if repo.Pins != nil {
		t.Fatalf("pins = %v", repo.Pins)
	}
}

func TestWrapNames(t *testing.T) {
	got := wrapNames([]string{"aaaa", "bbbb", "cccc"}, 14)
	if want := "  aaaa, bbbb,\n  cccc"; got != want {
		t.Fatalf("got %q, want %q", got, want)
	}
}

func TestPinnedValuesReadsRolePins(t *testing.T) {
	m := parseManifest(t, parts{capabilities: pinned("      owner: {inFold: [madelinecameron], present: required}\n")}.yaml())
	if got := pinnedValues(m, "owner"); !slices.Equal(got, []string{"madelinecameron"}) {
		t.Fatalf("owner = %v", got)
	}
}

func TestInitAlternativeRoleArgumentsRequireOne(t *testing.T) {
	resp := &connectorv1.GetCapabilitiesResponse{
		Capabilities: []*connectorv1.CapabilityDeclaration{
			{CapabilityId: "github.list_repos", Provider: "github", Description: "List repos.", Effect: read,
				ParameterSchemaJson: `{"type": "object", "properties": {"org": {"type": "string", "x-scope": "account"}, "username": {"type": "string", "x-scope": "account"}}}`},
			{CapabilityId: "github.create_fork", Provider: "github", Description: "Fork.", Effect: read,
				ParameterSchemaJson: `{"type": "object", "properties": {"owner": {"type": "string", "x-scope": "account"}, "organization": {"type": "string", "x-scope": "account"}}, "required": ["owner"]}`},
			{CapabilityId: "github.compare", Provider: "github", Description: "Compare.", Effect: read,
				ParameterSchemaJson: `{"type": "object", "properties": {"org": {"type": "string", "x-scope": "account"}, "username": {"type": "string", "x-scope": "account"}, "repo": {"type": "string", "x-scope": "repository"}, "fork": {"type": "string", "x-scope": "repository"}}}`},
		},
		ScopeRoles: []*connectorv1.ScopeRole{
			{Name: "account", Label: "GitHub account", CaseInsensitive: true},
			{Name: "repository", Label: "Repository", CaseInsensitive: true},
		},
	}
	decls, err := protojson.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	ta, p := newInitAppWith(t, map[string]any{"Limit GitHub account": "madelinecameron, 6rhinos"}, decls)
	m := runInit(t, ta, "init", "demo")

	anyOf := map[string]any{"inFold": []any{"madelinecameron", "6rhinos"}, "present": "anyOf"}
	want := []manifest.Capability{
		{Name: "github.compare", Effect: manifest.EffectRead, Pins: map[string]any{"org": accountPin, "username": accountPin}},
		{Name: "github.create_fork", Effect: manifest.EffectRead, Pins: map[string]any{"owner": accountPin, "organization": optionalAccountPin}},
		{Name: "github.list_repos", Effect: manifest.EffectRead, Pins: map[string]any{"org": anyOf, "username": anyOf}},
	}
	if !reflect.DeepEqual(m.Capabilities, want) {
		t.Fatalf("capabilities = %+v", m.Capabilities)
	}

	ta.stdout.Reset()
	p.answers = nil
	runInit(t, ta, "edit", "demo")
	if p.defaults["Limit GitHub account"] != "madelinecameron, 6rhinos" {
		t.Fatalf("Limit GitHub account default = %q", p.defaults["Limit GitHub account"])
	}
	if !strings.Contains(ta.stdout.String(), "no changes") {
		t.Fatalf("diff = %s", ta.stdout)
	}
}

// rewriteSat changes the sat.yaml of demo in ta's home with change.
func rewriteSat(t *testing.T, ta *testApp, change func(m *manifest.Manifest)) {
	t.Helper()
	m, err := manifest.Load(ta.home.ManifestPath("demo"))
	if err != nil {
		t.Fatal(err)
	}
	change(m)
	data, err := m.MarshalYAML()
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(ta.home.ManifestPath("demo"), data, 0o644); err != nil {
		t.Fatal(err)
	}
}

func TestEditRoleQuestionDefaultsToEveryPinnedValue(t *testing.T) {
	ta, p := newInitAppWith(t, map[string]any{"Limit GitHub account": "madelinecameron, 6rhinos"}, roleDecls(t, true))
	runInit(t, ta, "init", "demo")
	rewriteSat(t, ta, func(m *manifest.Manifest) {
		for i, c := range m.Capabilities {
			if c.Name == "github.get_user" {
				m.Capabilities[i].Pins = map[string]any{"username": map[string]any{"inFold": []any{"octocat"}}}
			}
		}
	})
	ta.stdout.Reset()

	p.answers = map[string]any{"Write": true}
	m := runInit(t, ta, "edit", "demo")
	if got := p.defaults["Limit GitHub account"]; got != "madelinecameron, 6rhinos, octocat" {
		t.Fatalf("Limit GitHub account default = %q", got)
	}
	if !strings.Contains(ta.stdout.String(), "WIDENS   capabilities[github.get_repo].pins.owner.inFold: added [\"octocat\"]") {
		t.Fatalf("diff = %s", ta.stdout)
	}
	user, _ := m.Capability("github.get_user")
	want := map[string]any{"username": map[string]any{"inFold": []any{"madelinecameron", "6rhinos", "octocat"}}}
	if !reflect.DeepEqual(user.Pins, want) {
		t.Fatalf("get_user pins = %v", user.Pins)
	}
}

func TestEditRaisesEffectToTheConnectors(t *testing.T) {
	ta, p := newInitAppWith(t, map[string]any{"Access": string(accessReadWrite)}, roleDecls(t, true))
	runInit(t, ta, "init", "demo")
	rewriteSat(t, ta, func(m *manifest.Manifest) {
		for i, c := range m.Capabilities {
			if c.Name == "github.create_issue" {
				m.Capabilities[i].Effect = manifest.EffectRead
				m.Capabilities[i].RequireApproval = false
			}
		}
	})
	ta.stdout.Reset()

	p.answers = map[string]any{"Write": true}
	m := runInit(t, ta, "edit", "demo")
	if !strings.Contains(ta.stdout.String(), "WIDENS   capabilities[github.create_issue].effect: effect changed from read to write") {
		t.Fatalf("diff = %s", ta.stdout)
	}
	issue, _ := m.Capability("github.create_issue")
	if issue.Effect != manifest.EffectWrite || !issue.RequireApproval {
		t.Fatalf("create_issue = %+v", issue)
	}
}
