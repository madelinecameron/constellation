package cli

import (
	"bufio"
	"context"
	"errors"
	"fmt"
	"io"
	"net"
	"os"
	"os/exec"
	"runtime"
	"strings"
	"time"

	"golang.org/x/term"

	"github.com/madelinecameron/constellation/internal/connectorclient"
	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/credstore"
	"github.com/madelinecameron/constellation/internal/home"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/oauth"
)

// oauthEnvPrefix prefixes CLIENT_ID and CLIENT_SECRET, the environment
// variables sat auth reads the OAuth client from so the secret need not
// appear on the command line.
const oauthEnvPrefix = "SAT_OAUTH_"

// defaultListenAddr is fixed so the redirect URI registered with a
// provider stays the same across runs.
const defaultListenAddr = "127.0.0.1:8976"

type authOptions struct {
	provider     string
	fields       stringList
	vars         stringList
	clientID     string
	clientSecret string
	listen       string
	noVerify     bool
	vault        string
	file         bool
	keychain     bool
	timeout      time.Duration
}

func (a *App) auth(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("auth", "<name> [--provider <id>] [--field <name>]... [--client-id <id> --client-secret <secret>] [--no-verify] [--keychain | --vault <path> | --file]")
	var o authOptions
	fs.StringVar(&o.provider, "provider", "", "credential provider to authorize when the manifest declares several")
	fs.Var(&o.fields, "field", "api_key credential field to prompt for; repeatable (default access_token)")
	fs.Var(&o.vars, "var", "OAuth provider URL variable as name=value, e.g. tenant=contoso; repeatable")
	fs.StringVar(&o.clientID, "client-id", "", "OAuth client ID (or $"+oauthEnvPrefix+"CLIENT_ID)")
	fs.StringVar(&o.clientSecret, "client-secret", "", "OAuth client secret (or $"+oauthEnvPrefix+"CLIENT_SECRET, which keeps it out of the process list)")
	fs.StringVar(&o.listen, "listen", "", "loopback address for the OAuth redirect (default "+defaultListenAddr+")")
	fs.BoolVar(&o.noVerify, "no-verify", false, "save the credentials without verifying them against the connector")
	fs.BoolVar(&o.keychain, "keychain", false, "save to the system keychain (the default for a new sat when there is one)")
	fs.StringVar(&o.vault, "vault", "", "save to this Vault KV v2 entry, e.g. secret/team/app; later commands read the sat's credentials from there (default where they are now)")
	fs.BoolVar(&o.file, "file", false, "save to a file in the sat home")
	fs.DurationVar(&o.timeout, "timeout", 5*time.Minute, "how long to wait for the OAuth redirect and verification")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) != 1 {
		return 0, usageError(fs, "expected one sat name")
	}
	if n := countTrue(o.vault != "", o.file, o.keychain); n > 1 {
		return 0, usageError(fs, "--keychain, --vault and --file are mutually exclusive")
	}
	h, err := a.home()
	if err != nil {
		return 0, err
	}
	m, err := loadSat(h, pos[0])
	if err != nil {
		return 0, err
	}
	cred, err := pickCredential(m, o.provider)
	if err != nil {
		return 0, err
	}
	store, err := credstore.Choose(h, a.keychain(h), m.Name, credstore.Destination{Vault: o.vault, File: o.file, Keychain: o.keychain})
	if err != nil {
		return 0, err
	}
	prev, prevErr := credstore.For(h, a.Keyring, m.Name)
	var image string
	if !o.noVerify {
		conn := connectorRef{Svc: m.Connector.Svc, Name: m.Connector.Name}
		if image, err = a.ensureConnectorImage(ctx, conn, false); err != nil {
			return 0, err
		}
	}

	var f *credentials.File
	switch cred.Kind {
	case manifest.CredentialAPIKey:
		f, err = a.apiKeyCredentials(ctx, m, cred, o.fields, image)
	case manifest.CredentialOAuth2:
		f, err = a.oauthCredentials(ctx, h, m.Name, cred, &o)
	default:
		err = fmt.Errorf("credential kind %q is not supported", cred.Kind)
	}
	if err != nil {
		return 0, err
	}

	ctx, cancel := context.WithTimeout(ctx, o.timeout)
	defer cancel()

	if o.noVerify {
		a.logln("skipping verification (--no-verify)")
	} else if err := a.verify(ctx, f, image); err != nil {
		return 0, fmt.Errorf("%w; nothing was saved (use --no-verify to save anyway)", err)
	}
	err = store.Put(ctx, m.Name, f)
	if _, ok := store.(*credstore.KeychainStore); ok && err != nil && !o.keychain {
		a.logf("%v; saving to a file instead\n", err)
		store = &credstore.FileStore{Dir: h.CredentialsDir()}
		err = store.Put(ctx, m.Name, f)
	}
	if err != nil {
		return 0, fmt.Errorf("%w\nnothing was saved; run sat auth %s again, with --file to save to a file", err, m.Name)
	}
	where, err := store.Location(m.Name)
	if err != nil {
		return 0, err
	}
	a.logf("saved credentials for %s to %s\n", m.Name, where)
	if prevErr != nil {
		a.logf("warning: cannot tell where %s's credentials were kept before (%v); an old copy may remain there\n", m.Name, prevErr)
		return ExitOK, nil
	}
	a.deleteOldCopy(ctx, m.Name, prev, store)
	return ExitOK, nil
}

// deleteOldCopy deletes sat's credentials from prev, the store they were in
// before they were saved to store, when the two are different places. It
// only warns when that fails, since the new credentials are saved.
func (a *App) deleteOldCopy(ctx context.Context, sat string, prev, store credstore.Store) {
	from, err := prev.Location(sat)
	if err != nil {
		a.logf("warning: an old copy of %s's credentials may remain: %v\n", sat, err)
		return
	}
	if to, err := store.Location(sat); err == nil && to == from {
		return
	}
	if _, err := prev.Get(ctx, sat); errors.Is(err, credstore.ErrNotFound) {
		return
	}
	if err := prev.DeleteSecret(ctx, sat); err != nil {
		a.logf("warning: the old copy of %s's credentials in %s was not deleted: %v\ndelete it with: %s\n", sat, from, err, prev.DeleteCommand(sat))
		return
	}
	a.logf("deleted the old copy from %s\n", from)
}

// keychain is the keychain h's new credentials go to. Its service is
// hashed from h's root even for the default home, so two sat homes never
// share entries.
func (a *App) keychain(h home.Home) credstore.Keychain {
	return credstore.Keychain{Keyring: a.Keyring, Service: hashedName(h)}
}

func countTrue(bs ...bool) int {
	n := 0
	for _, b := range bs {
		if b {
			n++
		}
	}
	return n
}

func pickCredential(m *manifest.Manifest, provider string) (manifest.Credential, error) {
	if len(m.Credentials) == 0 {
		return manifest.Credential{}, fmt.Errorf("%s declares no credentials", m.Name)
	}
	if provider == "" {
		if len(m.Credentials) > 1 {
			return manifest.Credential{}, fmt.Errorf("%s declares %d credentials; choose one with --provider", m.Name, len(m.Credentials))
		}
		return m.Credentials[0], nil
	}
	for _, c := range m.Credentials {
		if c.Provider == provider {
			return c, nil
		}
	}
	return manifest.Credential{}, fmt.Errorf("%s declares no credential for provider %s", m.Name, provider)
}

func (a *App) apiKeyCredentials(ctx context.Context, m *manifest.Manifest, cred manifest.Credential, fields []string, image string) (*credentials.File, error) {
	if len(fields) == 0 {
		fields = []string{"access_token"}
	}
	if page, ok := personalTokens[cred.Provider]; ok {
		a.showTokenPage(m, cred.Provider, page(tokenRequest{Manifest: m, Scopes: func() []string {
			return a.declaredScopes(ctx, m, image)
		}}))
	}
	values := map[string]string{}
	for _, field := range fields {
		if _, dup := values[field]; dup {
			return nil, fmt.Errorf("field %s is given twice", field)
		}
		v, err := a.ReadSecret(fmt.Sprintf("%s %s: ", cred.Provider, field))
		if err != nil {
			return nil, fmt.Errorf("reading %s: %w", field, err)
		}
		if v = strings.TrimSpace(v); v == "" {
			return nil, fmt.Errorf("%s is empty", field)
		}
		values[field] = v
	}
	return &credentials.File{
		Version:     credentials.Version,
		Provider:    cred.Provider,
		Kind:        manifest.CredentialAPIKey,
		Credentials: values,
	}, nil
}

func (a *App) showTokenPage(m *manifest.Manifest, provider string, page tokenPage) {
	a.logf("%s needs a %s token. Opening the page that creates one:\n\n  %s\n\n%s\n\n", m.Name, provider, page.URL, page.Hint)
	if err := a.OpenBrowser(page.URL); err != nil {
		a.logf("could not open a browser: %v\n", err)
	}
}

// declaredScopes is the scopes the connector in image declares for m's
// capabilities, or nil when they cannot be read.
func (a *App) declaredScopes(ctx context.Context, m *manifest.Manifest, image string) []string {
	if image == "" {
		return nil
	}
	out, err := printCapabilitiesFromImage(ctx, a.Runner, image)
	if err != nil {
		return nil
	}
	decls, err := parseCapabilities(out)
	if err != nil {
		return nil
	}
	return declaredScopes(m, decls)
}

func (a *App) oauthCredentials(ctx context.Context, h home.Home, sat string, cred manifest.Credential, o *authOptions) (*credentials.File, error) {
	p, ok := oauth.Lookup(cred.Provider)
	if !ok {
		return nil, fmt.Errorf("no OAuth provider is registered as %s", cred.Provider)
	}
	if err := loopbackSupported(p); err != nil {
		return nil, err
	}
	cfg := oauth.Config{Provider: p, Scopes: cred.Scopes, Vars: map[string]string{}, HTTPClient: a.HTTPClient}
	for _, kv := range o.vars {
		k, v, ok := strings.Cut(kv, "=")
		if !ok || k == "" {
			return nil, fmt.Errorf("--var %q: want name=value", kv)
		}
		cfg.Vars[k] = v
	}
	ln, err := listenLoopback(ctx, o.listen)
	if err != nil {
		return nil, err
	}
	defer func() { _ = ln.Close() }()
	saved, err := a.oauthClient(h, sat, &cfg, oauth.RedirectURI(ln.Addr(), ""), o)
	if err != nil {
		return nil, err
	}
	if err := clientSupported(cfg); err != nil {
		return nil, err
	}

	ctx, cancel := context.WithTimeout(ctx, o.timeout)
	defer cancel()
	res, err := oauth.Loopback(ctx, oauth.LoopbackOptions{
		Config:   cfg,
		Listener: ln,
		OpenBrowser: func(url string) error {
			a.logf("Open this URL to authorize %s:\n\n  %s\n\n", cred.Provider, url)
			if err := a.OpenBrowser(url); err != nil {
				a.logf("could not open a browser: %v\n", err)
			}
			return nil
		},
	})
	if err != nil {
		return nil, err
	}
	if used := (credstore.OAuthClient{ClientID: res.ClientID, ClientSecret: res.ClientSecret}); !p.PerInstanceApp && used != saved {
		if err := credstore.SaveOAuthClient(h, p.ClientGroup, used); err != nil {
			return nil, fmt.Errorf("saving the OAuth client: %w", err)
		}
		a.logf("saved the %s OAuth client to %s\n", p.ClientGroup, h.OAuthClientPath(p.ClientGroup))
	}
	f := &credentials.File{
		Version:  credentials.Version,
		Provider: cred.Provider,
		Kind:     manifest.CredentialOAuth2,
		OAuth:    &credentials.OAuth{ClientID: res.ClientID, ClientSecret: res.ClientSecret},
	}
	if len(cfg.Vars) > 0 {
		f.OAuth.Vars = cfg.Vars
	}
	f.OAuth.SetToken(res.Token)
	return f, nil
}

// listenLoopback listens for the OAuth redirect on addr, or on
// defaultListenAddr when addr is empty.
func listenLoopback(ctx context.Context, addr string) (net.Listener, error) {
	var lc net.ListenConfig
	if addr != "" {
		ln, err := lc.Listen(ctx, "tcp", addr)
		if err != nil {
			return nil, fmt.Errorf("listening for the OAuth redirect: %w", err)
		}
		return ln, nil
	}
	ln, err := lc.Listen(ctx, "tcp", defaultListenAddr)
	if err != nil {
		return nil, fmt.Errorf("cannot listen for the OAuth redirect on %s (%w); pass another loopback address with --listen, e.g. --listen 127.0.0.1:8977, and register http://<address>/callback as the app's redirect URI", defaultListenAddr, err)
	}
	return ln, nil
}

// oauthClient sets cfg's client from --client-id and --client-secret, the
// environment, the client saved for the provider, or else by asking. It
// returns the saved client.
func (a *App) oauthClient(h home.Home, sat string, cfg *oauth.Config, redirectURI string, o *authOptions) (credstore.OAuthClient, error) {
	p := cfg.Provider
	id := firstNonEmpty(o.clientID, a.Getenv(oauthEnvPrefix+"CLIENT_ID"))
	secret := firstNonEmpty(o.clientSecret, a.Getenv(oauthEnvPrefix+"CLIENT_SECRET"))
	var saved credstore.OAuthClient
	if !p.PerInstanceApp {
		var err error
		if saved, _, err = credstore.LoadOAuthClient(h, p.ClientGroup); err != nil {
			return saved, err
		}
	}
	switch {
	case saved.ClientID != "" && (id == "" || id == saved.ClientID):
		id, secret = saved.ClientID, firstNonEmpty(secret, saved.ClientSecret)
		a.logf("using the %s OAuth client saved in %s (pass --client-id to use another)\n", p.ClientGroup, h.OAuthClientPath(p.ClientGroup))
	case id == "" && !p.PerInstanceApp:
		var err error
		if id, secret, err = a.askOAuthClient(h, sat, p, redirectURI); err != nil {
			return saved, err
		}
		saved = credstore.OAuthClient{ClientID: id, ClientSecret: secret}
		if err := credstore.SaveOAuthClient(h, p.ClientGroup, saved); err != nil {
			return saved, fmt.Errorf("saving the OAuth client: %w", err)
		}
		a.logf("saved the %s OAuth client to %s\n", p.ClientGroup, h.OAuthClientPath(p.ClientGroup))
	}
	cfg.ClientID, cfg.ClientSecret = id, secret
	return saved, nil
}

func (a *App) askOAuthClient(h home.Home, sat string, p oauth.Provider, redirectURI string) (id, secret string, err error) {
	steps := oauthAppSteps(p, redirectURI)
	var alternative string
	if _, ok := personalTokens[p.ID]; ok {
		alternative = fmt.Sprintf("\n\nOr skip the OAuth app and paste a personal token: run sat edit %s --advanced,\nchoose api_key under Credentials, then run sat auth %s again.", sat, sat)
	}
	if !a.canPrompt() {
		return "", "", fmt.Errorf("%s needs an OAuth client, and there is no terminal to ask for one.\n%s"+
			"  3. Run sat auth again in a terminal, or pass --client-id and --client-secret\n"+
			"     (or set $%sCLIENT_ID and $%sCLIENT_SECRET).%s",
			p.ID, steps, oauthEnvPrefix, oauthEnvPrefix, alternative)
	}
	a.logf("sat auth signs in to %s with an OAuth app you register once:\n\n%s"+
		"  3. Enter its client ID and secret below. They are saved to %s\n"+
		"     for every sat that signs in to %s.%s\n\n",
		p.ID, steps, h.OAuthClientPath(p.ClientGroup), p.ClientGroup, alternative)
	id, err = a.Prompter.Input("OAuth client ID", "The client ID of the app you registered.", "", func(s string) error {
		if strings.TrimSpace(s) == "" {
			return errors.New("enter the client ID")
		}
		return nil
	})
	if err != nil {
		return "", "", err
	}
	prompt := "OAuth client secret: "
	if p.PublicClient {
		prompt = "OAuth client secret (leave empty if the app has none): "
	}
	if secret, err = a.ReadSecret(prompt); err != nil {
		return "", "", fmt.Errorf("reading the client secret: %w", err)
	}
	secret = strings.TrimSpace(secret)
	if secret == "" && !p.PublicClient {
		return "", "", fmt.Errorf("%s needs a client secret", p.ID)
	}
	return strings.TrimSpace(id), secret, nil
}

// oauthAppSteps are the first two steps of setting up an OAuth client.
func oauthAppSteps(p oauth.Provider, redirectURI string) string {
	var b strings.Builder
	if p.AppSetup != nil {
		fmt.Fprintf(&b, "  1. Create an OAuth app at %s\n", p.AppSetup.URL)
		if p.AppSetup.Hint != "" {
			fmt.Fprintf(&b, "     %s\n", p.AppSetup.Hint)
		}
	} else {
		fmt.Fprintf(&b, "  1. Register an OAuth app (client) in %s's developer settings.\n", p.ID)
	}
	fmt.Fprintf(&b, "  2. Set its redirect URI (callback URL) to %s\n", redirectURI)
	return b.String()
}

// canPrompt reports whether a.Prompter can ask questions.
func (a *App) canPrompt() bool {
	if a.Prompter == nil {
		return false
	}
	r, ok := a.Prompter.(interface{ ready() error })
	return !ok || r.ready() == nil
}

// loopbackSupported rejects providers the loopback flow cannot serve.
func loopbackSupported(p oauth.Provider) error {
	switch p.ID {
	case "ebay":
		return errors.New("ebay redirects only to a registered RuName, not to a loopback address, so sat auth cannot authorize it")
	case "slack":
		return errors.New("slack accepts only https redirect URLs, not a loopback address, so sat auth cannot sign in to it; use an api_key credential with the app's bot token instead")
	}
	return nil
}

// clientSupported rejects clients the loopback flow cannot use before the
// user is sent to a browser.
func clientSupported(cfg oauth.Config) error {
	if cfg.Provider.ID == "reddit" && cfg.ClientSecret == "" {
		return errors.New("reddit installed apps without a client secret are not supported; use a web app's client ID and secret")
	}
	return nil
}

func (a *App) verify(ctx context.Context, f *credentials.File, image string) error {
	a.logf("starting %s to verify the credentials\n", image)
	addr, stop, err := startConnector(ctx, a.Runner, image)
	if err != nil {
		return fmt.Errorf("starting the connector: %w", err)
	}
	defer stop()
	dialCtx, cancel := context.WithTimeout(ctx, 30*time.Second)
	defer cancel()
	client, err := connectorclient.Dial(dialCtx, addr)
	if err != nil {
		return err
	}
	defer func() { _ = client.Close() }()
	res, err := client.Verify(ctx, f.Provider, f.ConnectorCredentials())
	if err != nil {
		return fmt.Errorf("verifying: %w", err)
	}
	if !res.Verified {
		msg := res.ErrorCode
		if res.UpstreamError != "" {
			msg += ": " + res.UpstreamError
		}
		return fmt.Errorf("the connector did not verify the credentials (%s)", msg)
	}
	a.logln("credentials verified")
	return nil
}

func firstNonEmpty(values ...string) string {
	for _, v := range values {
		if v != "" {
			return v
		}
	}
	return ""
}

// terminalSecretReader reads values from a terminal, masked except for
// their last few characters, or one
// line at a time from a pipe so they can be scripted.
func terminalSecretReader(in *os.File, prompts io.Writer) func(string) (string, error) {
	var lines *bufio.Reader
	return func(prompt string) (string, error) {
		fd := int(in.Fd())
		if term.IsTerminal(fd) {
			state, err := term.MakeRaw(fd)
			if err != nil {
				return "", err
			}
			defer func() { _ = term.Restore(fd, state) }()
			width, _, _ := term.GetSize(fd)
			return readMasked(in, prompts, prompt, width)
		}
		if lines == nil {
			lines = bufio.NewReader(in)
		}
		line, err := lines.ReadString('\n')
		if errors.Is(err, io.EOF) && line != "" {
			err = nil
		}
		return strings.TrimRight(line, "\r\n"), err
	}
}

func openBrowser(url string) error {
	var cmd *exec.Cmd
	switch runtime.GOOS {
	case "darwin":
		cmd = exec.Command("open", url)
	case "windows":
		cmd = exec.Command("rundll32", "url.dll,FileProtocolHandler", url)
	default:
		cmd = exec.Command("xdg-open", url)
	}
	if err := cmd.Start(); err != nil {
		return err
	}
	go func() { _ = cmd.Wait() }()
	return nil
}
