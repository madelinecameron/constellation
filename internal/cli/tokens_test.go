package cli

import (
	"testing"

	"github.com/madelinecameron/constellation/internal/manifest"
)

func noScopes(t *testing.T) func() []string {
	return func() []string {
		t.Fatal("asked for the connector's scopes")
		return nil
	}
}

func TestGitHubTokenPageForTheReferenceSat(t *testing.T) {
	m, err := manifest.Load("../../sats/github-issues/sat.yaml")
	if err != nil {
		t.Fatal(err)
	}
	page := githubTokenPage(tokenRequest{Manifest: m, Scopes: noScopes(t)})
	const want = "https://github.com/settings/personal-access-tokens/new?description=Used+by+the+github-issues+sat.&expires_in=90&issues=write&metadata=read&name=sat+github-issues&target_name=example-org"
	if page.URL != want {
		t.Fatalf("URL = %s\nwant  %s", page.URL, want)
	}
	const hint = "Under Repository access choose Only select repositories and pick example-org/example-repo. The permissions are filled in. Generate the token and paste it below."
	if page.Hint != hint {
		t.Fatalf("hint = %s", page.Hint)
	}
}

func TestGitHubTokenPageReadOnlyWithoutOwner(t *testing.T) {
	m := &manifest.Manifest{Name: "gh", Capabilities: []manifest.Capability{
		{Name: "github.get_authenticated_user"},
		{Name: "github.list_issues", Pins: map[string]any{"owner": map[string]any{"in": []any{"a", "b"}}}},
		{Name: "github.get_file_contents"},
	}}
	page := githubTokenPage(tokenRequest{Manifest: m, Scopes: noScopes(t)})
	const want = "https://github.com/settings/personal-access-tokens/new?contents=read&description=Used+by+the+gh+sat.&expires_in=90&issues=read&metadata=read&name=sat+gh"
	if page.URL != want {
		t.Fatalf("URL = %s", page.URL)
	}
}

func TestGitHubTokenPageFallsBackToAClassicToken(t *testing.T) {
	m := &manifest.Manifest{Name: "gh", Capabilities: []manifest.Capability{
		{Name: "github.list_issues"},
		{Name: "github.merge_pull"},
	}}
	page := githubTokenPage(tokenRequest{Manifest: m, Scopes: func() []string { return []string{"read:org", "repo"} }})
	const want = "https://github.com/settings/tokens/new?description=sat+gh&scopes=read%3Aorg%2Crepo"
	if page.URL != want {
		t.Fatalf("URL = %s", page.URL)
	}
}

func TestGitLabTokenPage(t *testing.T) {
	m := &manifest.Manifest{Name: "gl", Capabilities: []manifest.Capability{{Name: "gitlab.list_issues", Effect: manifest.EffectRead}}}
	const read = "https://gitlab.com/-/user_settings/personal_access_tokens?description=Used+by+the+gl+sat.&name=sat+gl&scopes=read_api"
	if got := gitlabTokenPage(tokenRequest{Manifest: m}).URL; got != read {
		t.Fatalf("URL = %s", got)
	}
	m.Capabilities = append(m.Capabilities, manifest.Capability{Name: "gitlab.create_issue", Effect: manifest.EffectWrite})
	const write = "https://gitlab.com/-/user_settings/personal_access_tokens?description=Used+by+the+gl+sat.&name=sat+gl&scopes=api"
	if got := gitlabTokenPage(tokenRequest{Manifest: m}).URL; got != write {
		t.Fatalf("URL = %s", got)
	}
}
