package oauth

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"net/url"
	"reflect"
	"strings"
	"testing"
	"time"
)

func check(t *testing.T, what string, got, want any) {
	t.Helper()
	if !reflect.DeepEqual(got, want) {
		t.Errorf("%s = %#v, want %#v", what, got, want)
	}
}

func TestRegistry(t *testing.T) {
	ids := IDs()
	if len(ids) < 50 {
		t.Fatalf("only %d providers registered", len(ids))
	}
	for _, id := range ids {
		p, ok := Lookup(id)
		if !ok || p.ID != id {
			t.Fatalf("Lookup(%q) = %+v, %v", id, p, ok)
		}
		for _, u := range []string{p.AuthorizeURL, p.TokenURL} {
			if !strings.HasPrefix(u, "https://") {
				t.Errorf("%s: URL %q is not https", id, u)
			}
		}
		for _, u := range []string{p.AuthorizeURL, p.TokenURL, p.RegistrationURL} {
			for _, m := range placeholderRE.FindAllStringSubmatch(u, -1) {
				if _, err := p.varValue(m[1], map[string]string{m[1]: "x"}); err != nil {
					t.Errorf("%s: %v", id, err)
				}
			}
		}
	}
	if _, ok := Lookup("nope"); ok {
		t.Fatal("unknown provider found")
	}
}

func TestLookupReturnsCopies(t *testing.T) {
	p := mustLookup(t, "gmail")
	p.AuthParams["prompt"] = "none"
	p = mustLookup(t, "outlook")
	p.RequiredScopes[0] = "Mail.Send"
	p.Vars[0].Default = "evil"

	check(t, "drive prompt", mustLookup(t, "google_drive").AuthParams["prompt"], "consent")
	ms := mustLookup(t, "teams")
	check(t, "teams required scopes", ms.RequiredScopes, []string{"offline_access"})
	check(t, "teams tenant default", ms.Vars[0].Default, "common")
}

func mustLookup(t *testing.T, id string) Provider {
	t.Helper()
	p, ok := Lookup(id)
	if !ok {
		t.Fatalf("provider %s missing", id)
	}
	return p
}

func authorize(t *testing.T, cfg Config) *url.URL {
	t.Helper()
	raw, err := cfg.AuthCodeURL("http://127.0.0.1:9/callback", "st", "verifier")
	if err != nil {
		t.Fatal(err)
	}
	u, err := url.Parse(raw)
	if err != nil {
		t.Fatal(err)
	}
	return u
}

func TestAuthCodeURL(t *testing.T) {
	u := authorize(t, Config{Provider: mustLookup(t, "gmail"), ClientID: "cid", Scopes: []string{"a", "", "b"}})
	q := u.Query()
	check(t, "google host", u.Host, "accounts.google.com")
	check(t, "google client_id", q.Get("client_id"), "cid")
	check(t, "google scope", q.Get("scope"), "a b")
	check(t, "google state", q.Get("state"), "st")
	check(t, "google access_type", q.Get("access_type"), "offline")
	check(t, "google prompt", q.Get("prompt"), "consent")
	check(t, "google response_type", q.Get("response_type"), "code")
	check(t, "google challenge method", q.Get("code_challenge_method"), "S256")
	check(t, "google challenge", q.Get("code_challenge"), challengeS256("verifier"))

	u = authorize(t, Config{Provider: mustLookup(t, "outlook"), ClientID: "cid", Scopes: []string{"Mail.Read"}})
	check(t, "microsoft path", u.Path, "/common/oauth2/v2.0/authorize")
	check(t, "microsoft scope", u.Query().Get("scope"), "Mail.Read offline_access")

	u = authorize(t, Config{Provider: mustLookup(t, "slack"), ClientID: "cid", Scopes: []string{"chat:write", "channels:read"}})
	check(t, "slack scope", u.Query().Get("scope"), "chat:write,channels:read")

	u = authorize(t, Config{Provider: mustLookup(t, "zendesk"), ClientID: "cid", Vars: map[string]string{"subdomain": "Acme"}})
	check(t, "zendesk host", u.Host, "acme.zendesk.com")

	u = authorize(t, Config{Provider: mustLookup(t, "mastodon"), ClientID: "cid", Vars: map[string]string{"instance": "Mastodon.Social."}})
	check(t, "mastodon host", u.Host, "mastodon.social")
}

func TestTenantIsPathEscaped(t *testing.T) {
	u := authorize(t, Config{Provider: mustLookup(t, "outlook"), ClientID: "cid", Vars: map[string]string{"tenant": "a/b"}})
	check(t, "escaped path", u.EscapedPath(), "/a%2Fb/oauth2/v2.0/authorize")
}

func TestTemplatedHostsRejectBadValues(t *testing.T) {
	cases := []struct {
		provider string
		vars     map[string]string
	}{
		{"zendesk", map[string]string{"subdomain": "evil.com/x"}},
		{"zendesk", map[string]string{"subdomain": "a.b"}},
		{"zendesk", nil},
		{"mastodon", map[string]string{"instance": "localhost"}},
		{"mastodon", map[string]string{"instance": "10.0.0.1"}},
		{"mastodon", map[string]string{"instance": "printer.local"}},
		{"mastodon", map[string]string{"instance": "user@evil.com"}},
		{"mastodon", map[string]string{"instance": "evil.com:8080"}},
	}
	for _, c := range cases {
		cfg := Config{Provider: mustLookup(t, c.provider), ClientID: "cid", Vars: c.vars}
		if _, err := cfg.AuthCodeURL("http://127.0.0.1/cb", "s", ""); err == nil {
			t.Errorf("%s %v: expected error", c.provider, c.vars)
		}
	}

	open := Provider{ID: "open", AuthorizeURL: "https://{host}/authorize", Vars: []Var{{Name: "host"}}}
	cfg := Config{Provider: open, Vars: map[string]string{"host": "example.com"}}
	if _, err := cfg.AuthCodeURL("http://127.0.0.1/cb", "s", ""); err == nil {
		t.Error("unanchored host template accepted for a shared-client provider")
	}
}

func TestParseToken(t *testing.T) {
	now := time.Unix(1000, 0)
	prev := Token{RefreshToken: "old", Scopes: []string{"s1"}}

	got, err := parseToken(200, []byte(`{"access_token":"at","expires_in":"3600"}`), prev, now)
	if err != nil {
		t.Fatal(err)
	}
	check(t, "kept refresh", got.RefreshToken, "old")
	check(t, "default type", got.TokenType, "Bearer")
	check(t, "expiry", got.Expiry, now.Add(time.Hour))
	check(t, "kept scopes", got.Scopes, []string{"s1"})

	body := `{"access_token":"at","refresh_token":"new","expires_in":60,"scope":"a,b c"}`
	got, err = parseToken(200, []byte(body), prev, now)
	if err != nil {
		t.Fatal(err)
	}
	check(t, "rotated refresh", got.RefreshToken, "new")
	check(t, "scopes", got.Scopes, []string{"a", "b", "c"})
	check(t, "expiry", got.Expiry, now.Add(time.Minute))

	for name, body := range map[string]string{
		"github": `{"error":"bad_verification_code","error_description":"expired"}`,
		"slack":  `{"ok":false,"error":"invalid_code"}`,
	} {
		_, err := parseToken(200, []byte(body), prev, now)
		var te *TokenError
		if !errors.As(err, &te) || te.Code == "" {
			t.Errorf("%s: err = %v", name, err)
		}
	}
	_, err = parseToken(400, []byte(`<html>nope</html>`), prev, now)
	var te *TokenError
	if !errors.As(err, &te) {
		t.Fatalf("err = %v", err)
	}
	check(t, "status", te.StatusCode, 400)
	check(t, "description", te.Description, "<html>nope</html>")
	if _, err := parseToken(200, []byte(`{}`), prev, now); err == nil {
		t.Error("empty response accepted")
	}
}

func TestParseTokenExpiresIn(t *testing.T) {
	now := time.Unix(1000, 0)
	for raw, want := range map[string]time.Time{
		`3600`:                now.Add(time.Hour),
		`"3600"`:              now.Add(time.Hour),
		`3600.0`:              now.Add(time.Hour),
		`"3599.5"`:            now.Add(3599*time.Second + 500*time.Millisecond),
		`9223372036854775807`: now.Add(maxExpiresIn),
		`"1e300"`:             now.Add(maxExpiresIn),
		`"Infinity"`:          now.Add(maxExpiresIn),
		`0`:                   {},
		`-60`:                 {},
		`"NaN"`:               {},
		`"soon"`:              {},
		`null`:                {},
	} {
		got, err := parseToken(200, []byte(`{"access_token":"at","expires_in":`+raw+`}`), Token{}, now)
		if err != nil {
			t.Fatalf("%s: %v", raw, err)
		}
		if !got.Expiry.Equal(want) {
			t.Errorf("expires_in %s: expiry = %v, want %v", raw, got.Expiry, want)
		}
	}
}

func TestExpiresWithin(t *testing.T) {
	now := time.Now()
	tok := Token{Expiry: now.Add(30 * time.Second)}
	check(t, "inside margin", tok.ExpiresWithin(now, time.Minute), true)
	check(t, "outside margin", tok.ExpiresWithin(now, 10*time.Second), false)
	check(t, "already expired", Token{Expiry: now.Add(-time.Second)}.ExpiresWithin(now, 0), true)
	check(t, "no expiry", Token{}.ExpiresWithin(now, time.Hour), false)
}

func TestExpired(t *testing.T) {
	now := time.Now()
	check(t, "no expiry", Token{}.Expired(now), false)
	check(t, "at expiry", Token{Expiry: now}.Expired(now), true)
	check(t, "before expiry", Token{Expiry: now.Add(time.Second)}.Expired(now), false)
}

type fakeEndpoint struct {
	*httptest.Server
	forms   []url.Values
	headers []http.Header
}

func newEndpoint(t *testing.T, handle func(form url.Values) (int, any)) *fakeEndpoint {
	e := &fakeEndpoint{}
	e.Server = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if err := r.ParseForm(); err != nil {
			t.Error(err)
		}
		e.forms = append(e.forms, r.PostForm)
		e.headers = append(e.headers, r.Header.Clone())
		status, body := handle(r.PostForm)
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(status)
		_ = json.NewEncoder(w).Encode(body)
	}))
	t.Cleanup(e.Close)
	return e
}

func TestRefreshAuthStyles(t *testing.T) {
	ctx := context.Background()
	e := newEndpoint(t, func(form url.Values) (int, any) {
		if form.Get("grant_type") != "refresh_token" || form.Get("refresh_token") != "rt" {
			return 400, map[string]string{"error": "invalid_grant"}
		}
		return 200, map[string]any{"access_token": "fresh", "expires_in": 120}
	})
	p := Provider{ID: "test", TokenURL: e.URL}
	cfg := Config{Provider: p, ClientID: "cid", ClientSecret: "cs"}

	got, err := cfg.Refresh(ctx, Token{AccessToken: "stale", RefreshToken: "rt"})
	if err != nil {
		t.Fatal(err)
	}
	check(t, "access", got.AccessToken, "fresh")
	check(t, "refresh", got.RefreshToken, "rt")
	check(t, "has expiry", got.Expiry.IsZero(), false)
	check(t, "body client_id", e.forms[0].Get("client_id"), "cid")
	check(t, "body client_secret", e.forms[0].Get("client_secret"), "cs")

	cfg.Provider.AuthStyle = AuthStyleInHeader
	if _, err := cfg.Refresh(ctx, Token{RefreshToken: "rt"}); err != nil {
		t.Fatal(err)
	}
	check(t, "header style body client_id", e.forms[1].Has("client_id"), false)
	check(t, "header style body client_secret", e.forms[1].Has("client_secret"), false)
	id, sec, ok := (&http.Request{Header: e.headers[1]}).BasicAuth()
	check(t, "basic auth", []any{id, sec, ok}, []any{"cid", "cs", true})

	_, err = cfg.Refresh(ctx, Token{RefreshToken: "wrong"})
	var te *TokenError
	if !errors.As(err, &te) {
		t.Fatalf("err = %v", err)
	}
	check(t, "error code", te.Code, "invalid_grant")
	if _, err := cfg.Refresh(ctx, Token{}); err == nil {
		t.Fatal("refresh without a refresh token succeeded")
	}
	slack := Config{Provider: mustLookup(t, "slack")}
	if _, err := slack.Refresh(ctx, Token{RefreshToken: "rt"}); err == nil {
		t.Fatal("slack refresh succeeded")
	}
}

type fakeAuthServer struct {
	tokenEndpoint *fakeEndpoint
	challenge     string
}

func newFakeAuthServer(t *testing.T) *fakeAuthServer {
	f := &fakeAuthServer{}
	f.tokenEndpoint = newEndpoint(t, func(form url.Values) (int, any) {
		if form.Get("code") != "the-code" || challengeS256(form.Get("code_verifier")) != f.challenge {
			return 400, map[string]string{"error": "invalid_grant"}
		}
		return 200, map[string]any{"access_token": "at", "refresh_token": "rt", "expires_in": 3600}
	})
	return f
}

// browser follows the authorize URL the way a user would, first sending
// callbacks with each of forged states, which must be ignored.
func (f *fakeAuthServer) browser(t *testing.T, forged ...string) func(string) error {
	return func(raw string) error {
		u, err := url.Parse(raw)
		if err != nil {
			return err
		}
		q := u.Query()
		f.challenge = q.Get("code_challenge")
		check(t, "challenge method", q.Get("code_challenge_method"), "S256")
		go func() {
			for _, s := range append(forged, q.Get("state")) {
				resp, err := http.Get(q.Get("redirect_uri") + "?code=the-code&state=" + url.QueryEscape(s))
				if err != nil {
					t.Error(err)
					return
				}
				_ = resp.Body.Close()
			}
		}()
		return nil
	}
}

func TestLoopback(t *testing.T) {
	f := newFakeAuthServer(t)
	p := Provider{ID: "test", AuthorizeURL: "https://auth.example.com/authorize", TokenURL: f.tokenEndpoint.URL, PKCE: true}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	res, err := Loopback(ctx, LoopbackOptions{
		Config:      Config{Provider: p, ClientID: "cid", Scopes: []string{"read"}},
		OpenBrowser: f.browser(t, "forged"),
	})
	if err != nil {
		t.Fatal(err)
	}
	check(t, "access", res.Token.AccessToken, "at")
	check(t, "refresh", res.Token.RefreshToken, "rt")
	check(t, "scopes", res.Token.Scopes, []string{"read"})
	check(t, "client", res.ClientID, "cid")
	if !strings.HasPrefix(res.RedirectURI, "http://127.0.0.1:") || !strings.HasSuffix(res.RedirectURI, "/callback") {
		t.Fatalf("redirect URI %q", res.RedirectURI)
	}
	check(t, "exchange redirect_uri", f.tokenEndpoint.forms[0].Get("redirect_uri"), res.RedirectURI)
}

func TestLoopbackRegistersPerInstanceClient(t *testing.T) {
	f := newFakeAuthServer(t)
	reg := newEndpoint(t, func(url.Values) (int, any) {
		return 200, map[string]string{"client_id": "minted-id", "client_secret": "minted"}
	})
	p := Provider{
		ID:              "instance",
		AuthorizeURL:    "https://auth.example.com/authorize",
		TokenURL:        f.tokenEndpoint.URL,
		PKCE:            true,
		PerInstanceApp:  true,
		RegistrationURL: reg.URL + "/api/v1/apps",
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	res, err := Loopback(ctx, LoopbackOptions{
		Config:      Config{Provider: p, Scopes: []string{"read", "write"}},
		OpenBrowser: f.browser(t),
		ClientName:  "my-sat",
	})
	if err != nil {
		t.Fatal(err)
	}
	check(t, "client id", res.ClientID, "minted-id")
	check(t, "client secret", res.ClientSecret, "minted")
	check(t, "client_name", reg.forms[0].Get("client_name"), "my-sat")
	check(t, "registered scopes", reg.forms[0].Get("scopes"), "read write")
	check(t, "registered redirect", reg.forms[0].Get("redirect_uris"), res.RedirectURI)
	check(t, "exchange client_id", f.tokenEndpoint.forms[0].Get("client_id"), "minted-id")
	check(t, "exchange client_secret", f.tokenEndpoint.forms[0].Get("client_secret"), "minted")
}

func TestLoopbackErrors(t *testing.T) {
	p := Provider{ID: "test", AuthorizeURL: "https://auth.example.com/authorize", TokenURL: "https://auth.example.com/token"}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	noop := func(string) error { return nil }

	_, err := Loopback(ctx, LoopbackOptions{
		Config: Config{Provider: p, ClientID: "cid"},
		OpenBrowser: func(raw string) error {
			u, _ := url.Parse(raw)
			q := u.Query()
			go func() {
				resp, err := http.Get(q.Get("redirect_uri") + "?error=access_denied&state=" + q.Get("state"))
				if err == nil {
					_ = resp.Body.Close()
				}
			}()
			return nil
		},
	})
	if err == nil || !strings.Contains(err.Error(), "access_denied") {
		t.Fatalf("err = %v", err)
	}

	short, cancelShort := context.WithTimeout(context.Background(), 50*time.Millisecond)
	defer cancelShort()
	_, err = Loopback(short, LoopbackOptions{Config: Config{Provider: p, ClientID: "cid"}, OpenBrowser: noop})
	if !errors.Is(err, context.DeadlineExceeded) {
		t.Fatalf("err = %v", err)
	}

	if _, err := Loopback(ctx, LoopbackOptions{Config: Config{Provider: p}, OpenBrowser: noop}); err == nil {
		t.Fatal("missing client ID accepted")
	}
	opts := LoopbackOptions{Config: Config{Provider: p, ClientID: "cid"}, OpenBrowser: noop, ListenAddr: "0.0.0.0:0"}
	if _, err := Loopback(ctx, opts); err == nil {
		t.Fatal("non-loopback listener accepted")
	}
}

func TestTokenRequestsDoNotFollowRedirects(t *testing.T) {
	elsewhere := newEndpoint(t, func(url.Values) (int, any) {
		return 200, map[string]string{"access_token": "at", "client_id": "minted"}
	})
	redirect := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		http.Redirect(w, r, elsewhere.URL, http.StatusTemporaryRedirect)
	}))
	t.Cleanup(redirect.Close)

	p := Provider{ID: "test", TokenURL: redirect.URL, PerInstanceApp: true, RegistrationURL: redirect.URL}
	cfg := Config{Provider: p, ClientID: "cid", ClientSecret: "cs"}
	ctx := context.Background()
	if _, err := cfg.Refresh(ctx, Token{RefreshToken: "rt"}); err == nil {
		t.Error("refresh through a redirect succeeded")
	}
	if _, err := cfg.Exchange(ctx, "code", "http://127.0.0.1/cb", "verifier"); err == nil {
		t.Error("exchange through a redirect succeeded")
	}
	if _, _, err := cfg.RegisterClient(ctx, "sat", "http://127.0.0.1/cb"); err == nil {
		t.Error("registration through a redirect succeeded")
	}
	if len(elsewhere.forms) != 0 {
		t.Fatalf("redirect target received %v", elsewhere.forms)
	}
}

func TestPlaintextURLsRejected(t *testing.T) {
	e := newEndpoint(t, func(url.Values) (int, any) {
		return 200, map[string]string{"access_token": "at", "client_id": "minted"}
	})
	// localhost stands in for any host reached over plain HTTP; only
	// loopback IP literals are exempt.
	plain := strings.Replace(e.URL, "127.0.0.1", "localhost", 1)
	p := Provider{ID: "test", AuthorizeURL: plain, TokenURL: plain, PerInstanceApp: true, RegistrationURL: plain}
	cfg := Config{Provider: p, ClientID: "cid", ClientSecret: "cs"}
	ctx := context.Background()
	if _, err := cfg.Refresh(ctx, Token{RefreshToken: "rt"}); err == nil {
		t.Error("refresh over plain HTTP succeeded")
	}
	if _, _, err := cfg.RegisterClient(ctx, "sat", "http://127.0.0.1/cb"); err == nil {
		t.Error("registration over plain HTTP succeeded")
	}
	if _, err := cfg.AuthCodeURL("http://127.0.0.1/cb", "s", ""); err == nil {
		t.Error("plain HTTP authorize URL accepted")
	}
	if len(e.forms) != 0 {
		t.Fatalf("plain HTTP endpoint received %v", e.forms)
	}
}
