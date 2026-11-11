package cli

import (
	"bufio"
	"context"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"time"

	"golang.org/x/term"

	"github.com/madelinecameron/constellation/internal/connectorclient"
	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/oauth"
)

// oauthEnvPrefix prefixes CLIENT_ID and CLIENT_SECRET, the environment
// variables sat auth reads the OAuth client from so the secret need not
// appear on the command line.
const oauthEnvPrefix = "SAT_OAUTH_"

type authOptions struct {
	to            string
	out           string
	provider      string
	fields        stringList
	vars          stringList
	clientID      string
	clientSecret  string
	listen        string
	connectorAddr string
	image         string
	noVerify      bool
	secretName    string
	namespace     string
	timeout       time.Duration
}

func (a *App) auth(ctx context.Context, args []string) (int, error) {
	fs := a.flagSet("auth", "<sat-dir> [--to file|docker|k8s] [--out <path>] [--connector-addr <addr> | --image <ref>] [--client-id <id> --client-secret <secret>]")
	var o authOptions
	fs.StringVar(&o.to, "to", "file", "where the credentials go: file, docker or k8s")
	fs.StringVar(&o.out, "out", "", "output path; - writes the secret to stdout (default ./"+credentials.SecretName+".json, or .yaml for k8s)")
	fs.StringVar(&o.provider, "provider", "", "credential provider to authorize when the manifest declares several")
	fs.Var(&o.fields, "field", "api_key credential field to prompt for; repeatable (default access_token)")
	fs.Var(&o.vars, "var", "OAuth provider URL variable as name=value, e.g. tenant=contoso; repeatable")
	fs.StringVar(&o.clientID, "client-id", "", "OAuth client ID (or $"+oauthEnvPrefix+"CLIENT_ID)")
	fs.StringVar(&o.clientSecret, "client-secret", "", "OAuth client secret (or $"+oauthEnvPrefix+"CLIENT_SECRET, which keeps it out of the process list)")
	fs.StringVar(&o.listen, "listen", "", "loopback address for the OAuth redirect, e.g. 127.0.0.1:8085 (default a random port)")
	fs.StringVar(&o.connectorAddr, "connector-addr", "", "verify against the connector already listening at this gRPC address")
	fs.StringVar(&o.image, "image", "", "verify by starting the connector from this image with docker (api_key default: the manifest's connector.image)")
	fs.BoolVar(&o.noVerify, "no-verify", false, "write the credentials even if they are not verified")
	fs.StringVar(&o.secretName, "secret-name", "", "Kubernetes Secret name (default <sat>-credentials)")
	fs.StringVar(&o.namespace, "namespace", "", "Kubernetes namespace")
	fs.DurationVar(&o.timeout, "timeout", 5*time.Minute, "how long to wait for the OAuth redirect and verification")
	pos, err := parse(fs, args)
	if err != nil {
		return 0, err
	}
	if len(pos) != 1 {
		return 0, usageError(fs, "expected one sat directory")
	}
	target, err := credentials.ParseTarget(o.to)
	if err != nil {
		return 0, usageError(fs, "%v", err)
	}
	if o.connectorAddr != "" && o.image != "" {
		return 0, usageError(fs, "give at most one of --connector-addr and --image")
	}
	m, _, err := loadManifest(pos[0])
	if err != nil {
		return 0, err
	}
	cred, err := pickCredential(m, o.provider)
	if err != nil {
		return 0, err
	}
	verifyImage := o.image
	if verifyImage == "" && o.connectorAddr == "" && cred.Kind == manifest.CredentialAPIKey {
		verifyImage = m.Connector.Image
	}
	if verifyImage != "" && !o.noVerify {
		if err := checkImage(verifyImage); err != nil {
			return 0, err
		}
	}

	ctx, cancel := context.WithTimeout(ctx, o.timeout)
	defer cancel()
	var f *credentials.File
	switch cred.Kind {
	case manifest.CredentialAPIKey:
		f, err = a.apiKeyCredentials(cred, o.fields)
	case manifest.CredentialOAuth2:
		f, err = a.oauthCredentials(ctx, cred, &o)
	default:
		err = fmt.Errorf("credential kind %q is not supported", cred.Kind)
	}
	if err != nil {
		return 0, err
	}

	switch {
	case o.noVerify:
		a.logln("skipping verification (--no-verify)")
	case o.connectorAddr != "" || verifyImage != "":
		if err := a.verify(ctx, f, o.connectorAddr, verifyImage); err != nil {
			return 0, fmt.Errorf("%w; nothing was written (use --no-verify to write anyway)", err)
		}
	}
	return ExitOK, a.writeCredentials(f, m.Name, target, &o)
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

func (a *App) apiKeyCredentials(cred manifest.Credential, fields []string) (*credentials.File, error) {
	if len(fields) == 0 {
		fields = []string{"access_token"}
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

func (a *App) oauthCredentials(ctx context.Context, cred manifest.Credential, o *authOptions) (*credentials.File, error) {
	p, ok := oauth.Lookup(cred.Provider)
	if !ok {
		return nil, fmt.Errorf("no OAuth provider is registered as %s", cred.Provider)
	}
	cfg := oauth.Config{Provider: p, Scopes: cred.Scopes, Vars: map[string]string{}, HTTPClient: a.HTTPClient}
	for _, kv := range o.vars {
		k, v, ok := strings.Cut(kv, "=")
		if !ok || k == "" {
			return nil, fmt.Errorf("--var %q: want name=value", kv)
		}
		cfg.Vars[k] = v
	}
	cfg.ClientID = firstNonEmpty(o.clientID, a.Getenv(oauthEnvPrefix+"CLIENT_ID"))
	cfg.ClientSecret = firstNonEmpty(o.clientSecret, a.Getenv(oauthEnvPrefix+"CLIENT_SECRET"))
	if err := loopbackSupported(cfg); err != nil {
		return nil, err
	}
	res, err := oauth.Loopback(ctx, oauth.LoopbackOptions{
		Config:     cfg,
		ListenAddr: o.listen,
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

// loopbackSupported rejects providers the loopback flow cannot serve before
// the user is sent to a browser.
func loopbackSupported(cfg oauth.Config) error {
	switch cfg.Provider.ID {
	case "ebay":
		return errors.New("ebay redirects only to a registered RuName, not to a loopback address, so sat auth cannot authorize it")
	case "reddit":
		if cfg.ClientSecret == "" {
			return errors.New("reddit installed apps without a client secret are not supported; use a web app's client ID and secret")
		}
	}
	return nil
}

func (a *App) verify(ctx context.Context, f *credentials.File, addr, image string) error {
	if image != "" {
		a.logf("starting %s to verify the credentials\n", image)
		started, stop, err := startConnector(ctx, a.Runner, image)
		if err != nil {
			return fmt.Errorf("starting the connector: %w", err)
		}
		defer stop()
		addr = started
	}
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

func (a *App) writeCredentials(f *credentials.File, satName string, target credentials.Target, o *authOptions) error {
	if target == credentials.TargetKubernetes {
		name := firstNonEmpty(o.secretName, satName+"-credentials")
		data, err := f.KubernetesSecret(name, o.namespace)
		if err != nil {
			return err
		}
		out := firstNonEmpty(o.out, credentials.SecretName+".yaml")
		if out == "-" {
			_, err := a.Stdout.Write(data)
			return err
		}
		if err := writeSecretFile(out, data); err != nil {
			return err
		}
		a.logf("wrote Secret %s to %s (mode 0600); apply it with kubectl apply -f %s and mount it at /run/secrets\n", name, out, out)
		return nil
	}

	out := firstNonEmpty(o.out, credentials.SecretName+".json")
	if out == "-" {
		data, err := f.Marshal()
		if err != nil {
			return err
		}
		if target == credentials.TargetDocker {
			a.logf("pipe this output into: %s\n", credentials.DockerSecretCommand())
		}
		_, err = a.Stdout.Write(data)
		return err
	}
	if err := f.Write(out); err != nil {
		return err
	}
	a.logf("wrote %s (mode 0600)\n", out)
	if target == credentials.TargetDocker {
		snippet, err := credentials.ComposeSecrets(satName, out)
		if err != nil {
			return err
		}
		a.printf("# Swarm: create the secret from the file, then delete the file\n%s < %s\n\n# Compose: mount the file as a secret\n%s", credentials.DockerSecretCommand(), out, snippet)
	}
	return nil
}

// writeSecretFile writes data to path readable only by the owner, replacing
// any existing file.
func writeSecretFile(path string, data []byte) error {
	tmp, err := os.CreateTemp(filepath.Dir(path), "."+filepath.Base(path)+".*")
	if err != nil {
		return err
	}
	defer func() { _ = os.Remove(tmp.Name()) }()
	if err := tmp.Chmod(0o600); err != nil {
		_ = tmp.Close()
		return err
	}
	if _, err := tmp.Write(data); err != nil {
		_ = tmp.Close()
		return err
	}
	if err := tmp.Close(); err != nil {
		return err
	}
	return os.Rename(tmp.Name(), path)
}

func firstNonEmpty(values ...string) string {
	for _, v := range values {
		if v != "" {
			return v
		}
	}
	return ""
}

// terminalSecretReader reads values without echo from a terminal, or one
// line at a time from a pipe so they can be scripted.
func terminalSecretReader(in *os.File, prompts io.Writer) func(string) (string, error) {
	var lines *bufio.Reader
	return func(prompt string) (string, error) {
		fd := int(in.Fd())
		if term.IsTerminal(fd) {
			_, _ = fmt.Fprint(prompts, prompt)
			b, err := term.ReadPassword(fd)
			_, _ = fmt.Fprintln(prompts)
			return string(b), err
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
