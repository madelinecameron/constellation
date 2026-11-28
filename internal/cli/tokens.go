package cli

import (
	"fmt"
	"maps"
	"net/url"
	"slices"
	"strings"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// tokenPage is where a user creates a personal token for a sat, with as
// much of the form filled in as the provider allows, and what is left to
// do there.
type tokenPage struct {
	URL  string
	Hint string
}

// tokenRequest is what a personalToken needs to know about a sat.
type tokenRequest struct {
	Manifest *manifest.Manifest
	// Scopes returns the OAuth scopes the connector declares for the sat's
	// capabilities, or nil when they cannot be read.
	Scopes func() []string
}

// personalTokens are the providers whose connectors accept a personal
// token as access_token, so sat init uses an api_key credential for them
// rather than OAuth.
var personalTokens = map[string]func(tokenRequest) tokenPage{
	"github": githubTokenPage,
	"gitlab": gitlabTokenPage,
	"asana":  staticTokenPage("https://app.asana.com/0/my-apps", "Create a personal access token and paste it below."),
	"todoist": staticTokenPage("https://app.todoist.com/app/settings/integrations",
		"Copy your API token from the Developer section and paste it below."),
	"notion": staticTokenPage("https://www.notion.so/profile/integrations",
		"Create an internal integration, share the pages the sat may reach with it, and paste its secret below."),
	"slack": staticTokenPage("https://api.slack.com/apps",
		"Create an app, add the bot token scopes its tools need under OAuth & Permissions, install it to your workspace, and paste its Bot User OAuth Token (xoxb-...) below."),
}

func staticTokenPage(u, hint string) func(tokenRequest) tokenPage {
	return func(tokenRequest) tokenPage { return tokenPage{URL: u, Hint: hint} }
}

func tokenName(m *manifest.Manifest) string {
	name := "sat " + m.Name
	return name[:min(len(name), 40)]
}

func tokenDescription(m *manifest.Manifest) string {
	return "Used by the " + m.Name + " sat."
}

// githubTokenExpiryDays is how long a prefilled GitHub token lasts.
const githubTokenExpiryDays = "90"

type githubPermission struct {
	name  string
	level string
}

// githubPermissions maps GitHub connector capabilities to the fine-grained
// token permission their endpoint needs. A capability absent here sends the
// user to a classic token instead. get_authenticated_user needs none.
var githubPermissions = map[string]githubPermission{
	"github.get_authenticated_user": {},
	"github.get_repo":               {"metadata", "read"},
	"github.list_contributors":      {"metadata", "read"},
	"github.list_languages":         {"metadata", "read"},
	"github.list_collaborators":     {"metadata", "read"},
	"github.list_tags":              {"metadata", "read"},

	"github.list_issues":          {"issues", "read"},
	"github.get_issue":            {"issues", "read"},
	"github.list_issue_comments":  {"issues", "read"},
	"github.get_issue_comment":    {"issues", "read"},
	"github.list_issue_events":    {"issues", "read"},
	"github.list_issue_timeline":  {"issues", "read"},
	"github.list_labels":          {"issues", "read"},
	"github.get_label":            {"issues", "read"},
	"github.list_milestones":      {"issues", "read"},
	"github.get_milestone":        {"issues", "read"},
	"github.list_assignees":       {"issues", "read"},
	"github.create_issue":         {"issues", "write"},
	"github.update_issue":         {"issues", "write"},
	"github.create_issue_comment": {"issues", "write"},
	"github.update_issue_comment": {"issues", "write"},
	"github.add_issue_labels":     {"issues", "write"},
	"github.remove_issue_label":   {"issues", "write"},
	"github.add_assignees":        {"issues", "write"},
	"github.remove_assignees":     {"issues", "write"},
	"github.lock_issue":           {"issues", "write"},
	"github.unlock_issue":         {"issues", "write"},

	"github.get_file_contents":  {"contents", "read"},
	"github.get_readme":         {"contents", "read"},
	"github.list_commits":       {"contents", "read"},
	"github.get_commit":         {"contents", "read"},
	"github.compare_commits":    {"contents", "read"},
	"github.list_branches":      {"contents", "read"},
	"github.get_branch":         {"contents", "read"},
	"github.list_releases":      {"contents", "read"},
	"github.get_release":        {"contents", "read"},
	"github.get_latest_release": {"contents", "read"},
}

// githubTokenPage prefills a fine-grained token with the least permissions
// the sat's capabilities need, owned by the sat's owner pin. When a
// capability has no known permission it prefills a classic token with the
// scopes the connector declares instead.
func githubTokenPage(r tokenRequest) tokenPage {
	m := r.Manifest
	perms := map[string]string{}
	for _, c := range m.Capabilities {
		p, ok := githubPermissions[c.Name]
		if !ok {
			return githubClassicTokenPage(r)
		}
		if p.name != "" && perms[p.name] != "write" {
			perms[p.name] = p.level
		}
	}
	if len(perms) > 0 {
		perms["metadata"] = "read"
	}
	q := url.Values{
		"name":        {tokenName(m)},
		"description": {tokenDescription(m)},
		"expires_in":  {githubTokenExpiryDays},
	}
	for name, level := range perms {
		q.Set(name, level)
	}
	owner := pinnedValues(m, "owner")
	if len(owner) == 1 {
		q.Set("target_name", owner[0])
	}
	repos := "the repositories the sat may reach"
	if names := pinnedValues(m, "repo"); len(names) > 0 {
		if len(owner) == 1 {
			for i, n := range names {
				names[i] = owner[0] + "/" + n
			}
		}
		repos = strings.Join(names, ", ")
	}
	return tokenPage{
		URL: "https://github.com/settings/personal-access-tokens/new?" + q.Encode(),
		Hint: fmt.Sprintf("Under Repository access choose Only select repositories and pick %s. "+
			"The permissions are filled in. Generate the token and paste it below.", repos),
	}
}

func githubClassicTokenPage(r tokenRequest) tokenPage {
	q := url.Values{"description": {tokenName(r.Manifest)}}
	if scopes := r.Scopes(); len(scopes) > 0 {
		q.Set("scopes", strings.Join(scopes, ","))
	}
	return tokenPage{
		URL:  "https://github.com/settings/tokens/new?" + q.Encode(),
		Hint: "Some of the sat's tools need permissions a fine-grained token cannot be prefilled with, so this is a classic token with the scopes they need. Generate it and paste it below.",
	}
}

// gitlabTokenPage prefills a token with read_api for a read-only sat and
// api otherwise.
func gitlabTokenPage(r tokenRequest) tokenPage {
	scope := "read_api"
	for _, c := range r.Manifest.Capabilities {
		if c.Effect != manifest.EffectRead {
			scope = "api"
		}
	}
	q := url.Values{
		"name":        {tokenName(r.Manifest)},
		"description": {tokenDescription(r.Manifest)},
		"scopes":      {scope},
	}
	return tokenPage{
		URL:  "https://gitlab.com/-/user_settings/personal_access_tokens?" + q.Encode(),
		Hint: "The name and scope are filled in. Pick an expiry date, create the token and paste it below.",
	}
}

// pinnedValues are the values every capability that pins arg allows, when
// they all pin it with eq or in and agree.
func pinnedValues(m *manifest.Manifest, arg string) []string {
	var values []string
	for _, c := range m.Capabilities {
		raw, ok := c.Pins[arg]
		if !ok {
			continue
		}
		v, ok := renderRoleScope(raw)
		if !ok {
			return nil
		}
		got := splitList(v)
		if values != nil && !slices.Equal(values, got) {
			return nil
		}
		values = got
	}
	return values
}

// declaredScopes is the sorted union of the scopes decls require for m's
// capabilities.
func declaredScopes(m *manifest.Manifest, decls map[string]*connectorv1.CapabilityDeclaration) []string {
	set := map[string]bool{}
	for _, c := range m.Capabilities {
		for _, s := range decls[c.Name].GetRequiredScopes() {
			set[s] = true
		}
	}
	return slices.Sorted(maps.Keys(set))
}
