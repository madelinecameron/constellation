package oauth

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/url"
	"strings"
	"time"
)

// LoopbackOptions configures a desktop authorization through a loopback
// redirect.
type LoopbackOptions struct {
	// Config must name the provider and scopes. For a PerInstanceApp provider
	// with no ClientID, a client is registered on the instance first.
	Config Config
	// OpenBrowser is called with the authorize URL.
	OpenBrowser func(authorizeURL string) error
	// ListenAddr defaults to 127.0.0.1:0. Set a fixed port for providers that
	// only accept an exact registered redirect URI.
	ListenAddr string
	// Listener, when set, is used instead of listening on ListenAddr, so the
	// caller knows the redirect URI first. Loopback closes it.
	Listener net.Listener
	// CallbackPath defaults to /callback.
	CallbackPath string
	// ClientName names the registered client of a PerInstanceApp provider.
	ClientName string
}

// LoopbackResult is the outcome of a loopback authorization. ClientID and
// ClientSecret are the ones used, which differ from the input when a client
// was registered; refreshing needs them.
type LoopbackResult struct {
	Token        Token
	ClientID     string
	ClientSecret string
	RedirectURI  string
}

// Loopback listens on a loopback address, opens the authorize URL with PKCE
// (when the provider supports it) and a random state, waits for the
// redirect and exchanges the code. It returns when ctx is done.
func Loopback(ctx context.Context, opts LoopbackOptions) (*LoopbackResult, error) {
	if opts.OpenBrowser == nil {
		return nil, errors.New("oauth: OpenBrowser is required")
	}
	addr := opts.ListenAddr
	if addr == "" {
		addr = "127.0.0.1:0"
	}
	path := opts.CallbackPath
	if path == "" {
		path = "/callback"
	}
	ln := opts.Listener
	if ln == nil {
		var lc net.ListenConfig
		var err error
		if ln, err = lc.Listen(ctx, "tcp", addr); err != nil {
			return nil, fmt.Errorf("oauth: listening for callback: %w", err)
		}
	}
	defer func() { _ = ln.Close() }()
	if host, _, _ := net.SplitHostPort(ln.Addr().String()); !net.ParseIP(host).IsLoopback() {
		return nil, fmt.Errorf("oauth: callback address %s is not a loopback address", ln.Addr())
	}
	redirectURI := RedirectURI(ln.Addr(), path)

	cfg := opts.Config
	var err error
	if cfg.Provider.PerInstanceApp && cfg.ClientID == "" {
		name := opts.ClientName
		if name == "" {
			name = "sat"
		}
		cfg.ClientID, cfg.ClientSecret, err = cfg.RegisterClient(ctx, name, redirectURI)
		if err != nil {
			return nil, err
		}
	}
	if cfg.ClientID == "" {
		return nil, fmt.Errorf("oauth: provider %s needs a client ID", cfg.Provider.ID)
	}

	state, err := randomString(24)
	if err != nil {
		return nil, err
	}
	var verifier string
	if cfg.Provider.PKCE {
		if verifier, err = randomString(48); err != nil {
			return nil, err
		}
	}
	authURL, err := cfg.AuthCodeURL(redirectURI, state, verifier)
	if err != nil {
		return nil, err
	}

	type callback struct {
		code string
		err  error
	}
	done := make(chan callback, 1)
	mux := http.NewServeMux()
	mux.HandleFunc(path, func(w http.ResponseWriter, r *http.Request) {
		q := r.URL.Query()
		if subtle.ConstantTimeCompare([]byte(q.Get("state")), []byte(state)) != 1 {
			http.Error(w, "state does not match", http.StatusBadRequest)
			return
		}
		var cb callback
		switch {
		case q.Get("error") != "":
			cb.err = fmt.Errorf("oauth: authorization failed: %s %s", q.Get("error"), q.Get("error_description"))
		case q.Get("code") == "":
			cb.err = errors.New("oauth: callback has no code")
		default:
			cb.code = q.Get("code")
		}
		if cb.err != nil {
			http.Error(w, "Authorization failed. You can close this window.", http.StatusBadRequest)
		} else {
			_, _ = io.WriteString(w, "Authorization complete. You can close this window.\n")
		}
		select {
		case done <- cb:
		default:
		}
	})
	srv := &http.Server{Handler: mux, ReadHeaderTimeout: 10 * time.Second}
	go func() { _ = srv.Serve(ln) }()
	defer func() { _ = srv.Close() }()

	if err := opts.OpenBrowser(authURL); err != nil {
		return nil, fmt.Errorf("oauth: opening browser: %w", err)
	}
	var cb callback
	select {
	case <-ctx.Done():
		return nil, ctx.Err()
	case cb = <-done:
	}
	if cb.err != nil {
		return nil, cb.err
	}
	tok, err := cfg.Exchange(ctx, cb.code, redirectURI, verifier)
	if err != nil {
		return nil, err
	}
	return &LoopbackResult{Token: tok, ClientID: cfg.ClientID, ClientSecret: cfg.ClientSecret, RedirectURI: redirectURI}, nil
}

// RedirectURI is the loopback redirect URI for a listener at addr. An
// empty path means /callback.
func RedirectURI(addr net.Addr, path string) string {
	if path == "" {
		path = "/callback"
	}
	return "http://" + addr.String() + path
}

// RegisterClient registers a client through a Mastodon-compatible
// /api/v1/apps endpoint and returns its credentials.
func (c Config) RegisterClient(ctx context.Context, name, redirectURI string) (clientID, clientSecret string, err error) {
	if c.Provider.RegistrationURL == "" {
		return "", "", fmt.Errorf("oauth: provider %s does not support client registration", c.Provider.ID)
	}
	regURL, err := c.Provider.resolveURL(c.Provider.RegistrationURL, c.Vars)
	if err != nil {
		return "", "", fmt.Errorf("registration URL: %w", err)
	}
	form := url.Values{"client_name": {name}, "redirect_uris": {redirectURI}}
	if scope := joinScopes(c.Provider.scopes(c.Scopes), " "); scope != "" {
		form.Set("scopes", scope)
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, regURL, strings.NewReader(form.Encode()))
	if err != nil {
		return "", "", err
	}
	req.Header.Set("Content-Type", "application/x-www-form-urlencoded")
	req.Header.Set("Accept", "application/json")
	resp, err := c.httpClient().Do(req)
	if err != nil {
		return "", "", fmt.Errorf("registering client: %w", err)
	}
	defer func() { _ = resp.Body.Close() }()
	body, err := io.ReadAll(io.LimitReader(resp.Body, maxResponseBytes))
	if err != nil {
		return "", "", fmt.Errorf("reading registration response: %w", err)
	}
	if resp.StatusCode != http.StatusOK {
		return "", "", fmt.Errorf("client registration returned %d", resp.StatusCode)
	}
	var app struct {
		ClientID     string `json:"client_id"`
		ClientSecret string `json:"client_secret"`
	}
	if err := json.Unmarshal(body, &app); err != nil {
		return "", "", fmt.Errorf("parsing registration response: %w", err)
	}
	if app.ClientID == "" {
		return "", "", errors.New("client registration returned no client_id")
	}
	return app.ClientID, app.ClientSecret, nil
}

func randomString(n int) (string, error) {
	b := make([]byte, n)
	if _, err := rand.Read(b); err != nil {
		return "", err
	}
	return base64.RawURLEncoding.EncodeToString(b), nil
}

func challengeS256(verifier string) string {
	sum := sha256.Sum256([]byte(verifier))
	return base64.RawURLEncoding.EncodeToString(sum[:])
}
