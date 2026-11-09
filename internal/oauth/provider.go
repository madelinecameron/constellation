// Package oauth runs OAuth 2.0 authorization-code flows and token refreshes
// against the providers Clawband connectors support.
//
// Client IDs and secrets are never part of the registry. Callers supply them
// in a Config, from flags or configuration, or register a per-instance app
// for providers such as Mastodon.
package oauth

import (
	"maps"
	"slices"
	"sort"
)

// AuthStyle says how the client authenticates to the token endpoint.
type AuthStyle int

const (
	// AuthStyleInParams sends client_id and client_secret in the form body.
	AuthStyleInParams AuthStyle = iota
	// AuthStyleInHeader sends them as HTTP Basic credentials.
	AuthStyleInHeader
)

// Provider describes one OAuth authorization server.
//
// AuthorizeURL, TokenURL and RegistrationURL may contain {var} placeholders
// filled from Config.Vars, e.g. Mastodon's {instance}.
type Provider struct {
	ID           string
	AuthorizeURL string
	TokenURL     string
	// ScopeSeparator joins scopes in the authorize URL. Empty means a space.
	ScopeSeparator string
	// RequiredScopes are added to every request, e.g. Microsoft's
	// offline_access, without which no refresh token is issued.
	RequiredScopes []string
	// AuthParams are extra authorize URL parameters the provider needs.
	AuthParams map[string]string
	AuthStyle  AuthStyle
	PKCE       bool
	// Vars names the placeholders the URLs use. A Var with a Default may be
	// omitted from Config.Vars.
	Vars []Var
	// PerInstanceApp marks providers where every instance is its own
	// authorization server. Clients are registered on each instance through
	// RegistrationURL, whose host must be a single placeholder.
	PerInstanceApp  bool
	RegistrationURL string
	// NoRefresh marks providers whose tokens cannot be refreshed.
	NoRefresh bool
}

// Var is a placeholder in a provider's URLs.
type Var struct {
	Name    string
	Default string
}

var googleProvider = Provider{
	AuthorizeURL: "https://accounts.google.com/o/oauth2/v2/auth",
	TokenURL:     "https://oauth2.googleapis.com/token",
	AuthParams:   map[string]string{"access_type": "offline", "prompt": "consent"},
	PKCE:         true,
}

var microsoftProvider = Provider{
	AuthorizeURL:   "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize",
	TokenURL:       "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
	RequiredScopes: []string{"offline_access"},
	AuthParams:     map[string]string{"response_mode": "query"},
	PKCE:           true,
	Vars:           []Var{{Name: "tenant", Default: "common"}},
}

func generic(authorizeURL, tokenURL string, opts ...func(*Provider)) Provider {
	p := Provider{AuthorizeURL: authorizeURL, TokenURL: tokenURL}
	for _, opt := range opts {
		opt(&p)
	}
	return p
}

func pkce(p *Provider)      { p.PKCE = true }
func basicAuth(p *Provider) { p.AuthStyle = AuthStyleInHeader }

func params(kv ...string) func(*Provider) {
	return func(p *Provider) {
		p.AuthParams = map[string]string{}
		for i := 0; i+1 < len(kv); i += 2 {
			p.AuthParams[kv[i]] = kv[i+1]
		}
	}
}

func vars(names ...string) func(*Provider) {
	return func(p *Provider) {
		for _, n := range names {
			p.Vars = append(p.Vars, Var{Name: n})
		}
	}
}

var providers = map[string]Provider{
	"google":           googleProvider,
	"gmail":            googleProvider,
	"google_calendar":  googleProvider,
	"google_drive":     googleProvider,
	"google_contacts":  googleProvider,
	"google_docs":      googleProvider,
	"google_meet":      googleProvider,
	"gcp":              googleProvider,
	"youtube":          googleProvider,
	"microsoft":        microsoftProvider,
	"outlook":          microsoftProvider,
	"outlook_calendar": microsoftProvider,
	"onedrive":         microsoftProvider,
	"outlook_contacts": microsoftProvider,
	"teams":            microsoftProvider,
	"azure":            microsoftProvider,
	"slack": generic("https://slack.com/oauth/v2/authorize", "https://slack.com/api/oauth.v2.access", func(p *Provider) {
		p.ScopeSeparator = ","
		p.NoRefresh = true
	}),
	"mastodon": generic("https://{instance}/oauth/authorize", "https://{instance}/oauth/token", pkce, vars("instance"), func(p *Provider) {
		p.PerInstanceApp = true
		p.RegistrationURL = "https://{instance}/api/v1/apps"
	}),

	"stripe":       generic("https://connect.stripe.com/oauth/authorize", "https://connect.stripe.com/oauth/token"),
	"xero":         generic("https://login.xero.com/identity/connect/authorize", "https://identity.xero.com/connect/token", pkce),
	"quickbooks":   generic("https://appcenter.intuit.com/connect/oauth2", "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"),
	"freshbooks":   generic("https://auth.freshbooks.com/oauth/authorize", "https://api.freshbooks.com/auth/oauth/token"),
	"wave":         generic("https://api.waveapps.com/oauth2/authorize", "https://api.waveapps.com/oauth2/token"),
	"paypal":       generic("https://www.paypal.com/connect", "https://api-m.paypal.com/v1/oauth2/token"),
	"wise":         generic("https://wise.com/oauth/authorize", "https://api.transferwise.com/oauth/token"),
	"zoom":         generic("https://zoom.us/oauth/authorize", "https://zoom.us/oauth/token", basicAuth),
	"spotify":      generic("https://accounts.spotify.com/authorize", "https://accounts.spotify.com/api/token", pkce),
	"tesla":        generic("https://auth.tesla.com/oauth2/v3/authorize", "https://fleet-auth.prd.vn.cloud.tesla.com/oauth2/v3/token"),
	"github":       generic("https://github.com/login/oauth/authorize", "https://github.com/login/oauth/access_token", pkce),
	"gitlab":       generic("https://gitlab.com/oauth/authorize", "https://gitlab.com/oauth/token", pkce),
	"bitbucket":    generic("https://bitbucket.org/site/oauth2/authorize", "https://bitbucket.org/site/oauth2/access_token"),
	"dropbox":      generic("https://www.dropbox.com/oauth2/authorize", "https://api.dropboxapi.com/oauth2/token", pkce),
	"asana":        generic("https://app.asana.com/-/oauth_authorize", "https://app.asana.com/-/oauth_token", pkce),
	"clickup":      generic("https://app.clickup.com/api", "https://api.clickup.com/api/v2/oauth/token"),
	"linear":       generic("https://linear.app/oauth/authorize", "https://api.linear.app/oauth/token", pkce),
	"todoist":      generic("https://todoist.com/oauth/authorize", "https://todoist.com/oauth/access_token"),
	"digitalocean": generic("https://cloud.digitalocean.com/v1/oauth/authorize", "https://cloud.digitalocean.com/v1/oauth/token"),
	"vercel":       generic("https://vercel.com/oauth/authorize", "https://api.vercel.com/v2/oauth/access_token"),
	"netlify":      generic("https://app.netlify.com/authorize", "https://api.netlify.com/oauth/token"),
	"pagerduty":    generic("https://identity.pagerduty.com/oauth/authorize", "https://identity.pagerduty.com/oauth/token"),
	"strava":       generic("https://www.strava.com/oauth/authorize", "https://www.strava.com/oauth/token"),
	"fitbit":       generic("https://www.fitbit.com/oauth2/authorize", "https://api.fitbit.com/oauth2/token", pkce, basicAuth),
	"square":       generic("https://connect.squareup.com/oauth2/authorize", "https://connect.squareup.com/oauth2/token"),
	"hubspot":      generic("https://app.hubspot.com/oauth/authorize", "https://api.hubapi.com/oauth/v1/token"),
	"jira":         generic("https://auth.atlassian.com/authorize", "https://auth.atlassian.com/oauth/token", params("audience", "api.atlassian.com", "prompt", "consent")),
	"docusign":     generic("https://account.docusign.com/oauth/auth", "https://account.docusign.com/oauth/token"),
	"gusto":        generic("https://api.gusto.com/oauth/authorize", "https://api.gusto.com/oauth/token"),
	"notion":       generic("https://api.notion.com/v1/oauth/authorize", "https://api.notion.com/v1/oauth/token", basicAuth, params("owner", "user")),
	"zendesk":      generic("https://{subdomain}.zendesk.com/oauth/authorizations/new", "https://{subdomain}.zendesk.com/oauth/tokens", vars("subdomain")),
	"reddit":       generic("https://www.reddit.com/api/v1/authorize", "https://www.reddit.com/api/v1/access_token", basicAuth, params("duration", "permanent")),
	"twitch":       generic("https://id.twitch.tv/oauth2/authorize", "https://id.twitch.tv/oauth2/token", params("force_verify", "true")),
	"patreon":      generic("https://www.patreon.com/oauth2/authorize", "https://www.patreon.com/api/oauth2/token"),
	"splitwise":    generic("https://secure.splitwise.com/oauth/authorize", "https://secure.splitwise.com/oauth/token"),
	"buffer":       generic("https://authenticate.buffer.com/oauth2/authorize", "https://authenticate.buffer.com/oauth2/token"),
	"intercom":     generic("https://app.intercom.com/oauth", "https://api.intercom.io/auth/eagle/token"),
	"ebay":         generic("https://auth.ebay.com/oauth2/authorize", "https://api.ebay.com/identity/v1/oauth2/token", basicAuth),
	"trakt":        generic("https://api.trakt.tv/oauth/authorize", "https://api.trakt.tv/oauth/token"),
	"raindrop":     generic("https://raindrop.io/oauth/authorize", "https://raindrop.io/oauth/access_token"),
	"heroku":       generic("https://id.heroku.com/oauth/authorize", "https://id.heroku.com/oauth/token"),
	"gumroad":      generic("https://gumroad.com/oauth/authorize", "https://api.gumroad.com/oauth/token"),
}

func init() {
	for id, p := range providers {
		p.ID = id
		providers[id] = p
	}
}

// Lookup returns a copy of the provider registered under id.
func Lookup(id string) (Provider, bool) {
	p, ok := providers[id]
	p.RequiredScopes = slices.Clone(p.RequiredScopes)
	p.AuthParams = maps.Clone(p.AuthParams)
	p.Vars = slices.Clone(p.Vars)
	return p, ok
}

// IDs returns every registered provider ID, sorted.
func IDs() []string {
	ids := make([]string, 0, len(providers))
	for id := range providers {
		ids = append(ids, id)
	}
	sort.Strings(ids)
	return ids
}

func (p Provider) separator() string {
	if p.ScopeSeparator == "" {
		return " "
	}
	return p.ScopeSeparator
}

func (p Provider) scopes(requested []string) []string {
	out := slices.Clone(requested)
	for _, s := range p.RequiredScopes {
		if !slices.Contains(out, s) {
			out = append(out, s)
		}
	}
	return out
}
