package cli

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"net"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"sync"
	"testing"

	"google.golang.org/grpc"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/connectorclient"
	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/credstore"
)

// sentinel stands in for a credential value; no output may contain it.
const sentinel = "s3ntinel-0123456789"

type fakeConnector struct {
	connectorv1.UnimplementedConnectorServiceServer
	mu       sync.Mutex
	requests []*connectorv1.VerifyRequest
	verified bool
}

func (f *fakeConnector) Verify(_ context.Context, req *connectorv1.VerifyRequest) (*connectorv1.VerifyResponse, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.requests = append(f.requests, req)
	if !f.verified {
		return &connectorv1.VerifyResponse{ErrorCode: connectorclient.CodeInvalidToken, UpstreamError: "bad credentials"}, nil
	}
	return &connectorv1.VerifyResponse{Verified: true}, nil
}

func startFakeConnector(t *testing.T, verified bool) (*fakeConnector, string) {
	t.Helper()
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	f := &fakeConnector{verified: verified}
	srv := grpc.NewServer()
	connectorv1.RegisterConnectorServiceServer(srv, f)
	go func() { _ = srv.Serve(ln) }()
	t.Cleanup(srv.Stop)
	return f, ln.Addr().String()
}

func (ta *testApp) answerPrompts(t *testing.T, values map[string]string) *[]string {
	var prompts []string
	ta.ReadSecret = func(prompt string) (string, error) {
		prompts = append(prompts, prompt)
		for field, v := range values {
			if strings.HasSuffix(prompt, " "+field+": ") {
				return v, nil
			}
		}
		t.Fatalf("unexpected prompt %q", prompt)
		return "", nil
	}
	return &prompts
}

func (ta *testApp) assertNoSentinel(t *testing.T) {
	t.Helper()
	if strings.Contains(ta.stdout.String(), sentinel) || strings.Contains(ta.stderr.String(), sentinel) {
		t.Fatalf("credential printed:\nstdout: %s\nstderr: %s", ta.stdout, ta.stderr)
	}
}

// verifyWith answers the docker commands sat auth runs to verify, with the
// connector listening at addr.
func (ta *testApp) verifyWith(addr string) {
	ta.answer("docker image inspect", nil)
	ta.answer("docker run --detach --rm", []byte("c0ffee\n"))
	ta.answer("docker port sat-verify-", []byte("0.0.0.0:1\n"+addr+"\n"))
	ta.answer("docker rm --force sat-verify-", nil)
}

func (ta *testApp) stored(t *testing.T, sat string) *credentials.File {
	t.Helper()
	store, err := credstore.For(ta.home, ta.Keyring, sat)
	if err != nil {
		t.Fatal(err)
	}
	f, err := store.Get(context.Background(), sat)
	if err != nil {
		t.Fatal(err)
	}
	return f
}

func (ta *testApp) assertNothingStored(t *testing.T, sat string) {
	t.Helper()
	store, err := credstore.For(ta.home, ta.Keyring, sat)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := store.Get(context.Background(), sat); !errors.Is(err, credstore.ErrNotFound) {
		t.Fatalf("credentials stored: %v", err)
	}
}

func TestAuthAPIKeyVerifiedSaves(t *testing.T) {
	f, addr := startFakeConnector(t, true)
	ta := newTestApp(t)
	ta.verifyWith(addr)
	prompts := ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if len(*prompts) != 1 {
		t.Fatalf("prompts = %q", *prompts)
	}
	info, err := os.Stat(filepath.Join(ta.home.CredentialsDir(), "demo.json"))
	if err != nil {
		t.Fatal(err)
	}
	if info.Mode().Perm() != 0o600 {
		t.Fatalf("mode = %v", info.Mode())
	}
	file := ta.stored(t, sat)
	if file.Provider != "demo" || file.Kind != "api_key" || file.Credentials["access_token"] != sentinel {
		t.Fatalf("file has provider=%s kind=%s", file.Provider, file.Kind)
	}
	if len(f.requests) != 1 || f.requests[0].GetProviderId() != "demo" || f.requests[0].GetCredentials()["access_token"] != sentinel {
		t.Fatalf("got %d verify requests", len(f.requests))
	}

	var run string
	for _, c := range ta.runner.calls {
		if strings.HasPrefix(c.String(), "docker run") {
			run = c.String()
		}
	}
	for _, want := range []string{"--publish 127.0.0.1::50051", "--cap-drop ALL", "--memory 256m", "--pids-limit 512", "--user 10002", "--entrypoint python constellation/connector-demo:dev main.py"} {
		if !strings.Contains(run, want) {
			t.Errorf("docker run lacks %q: %s", want, run)
		}
	}
	if strings.Contains(run, sentinel) {
		t.Fatal("credential on the docker command line")
	}
	if !ta.runner.ran("docker rm --force sat-verify-") {
		t.Fatal("container not removed")
	}
	ta.assertNoSentinel(t)
}

func TestAuthAPIKeyCustomFields(t *testing.T) {
	_, addr := startFakeConnector(t, true)
	ta := newTestApp(t)
	ta.verifyWith(addr)
	ta.answerPrompts(t, map[string]string{"api_key": sentinel, "secret_key": sentinel + "-2"})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--field", "api_key", "--field", "secret_key"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if file := ta.stored(t, sat); len(file.Credentials) != 2 || file.Credentials["secret_key"] != sentinel+"-2" {
		t.Fatalf("credentials have %d fields", len(file.Credentials))
	}
}

func TestAuthRefusesUnverified(t *testing.T) {
	_, addr := startFakeConnector(t, false)
	ta := newTestApp(t)
	ta.verifyWith(addr)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	ta.assertNothingStored(t, sat)
	if !strings.Contains(ta.stderr.String(), connectorclient.CodeInvalidToken) || !strings.Contains(ta.stderr.String(), "--no-verify") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
	ta.assertNoSentinel(t)
}

func TestAuthNoVerifySaves(t *testing.T) {
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	ta.stored(t, sat)
	if len(ta.runner.calls) != 0 {
		t.Fatalf("ran %v", ta.runner.calls)
	}
	ta.assertNoSentinel(t)
}

func TestAuthBuildsAMissingImageBeforePrompting(t *testing.T) {
	_, addr := startFakeConnector(t, true)
	ta := newTestApp(t)
	ta.verifyWith(addr)
	ta.runner.answers["docker image inspect"] = func(call) ([]byte, error) { return nil, errors.New("no such image") }
	ta.answer("docker build", nil)
	ta.env[repoEnv] = fakeRepo(t)
	ta.ReadSecret = func(string) (string, error) {
		if !ta.runner.ran("docker build") {
			t.Fatal("prompted before building the connector image")
		}
		return sentinel, nil
	}
	if code := ta.run("auth", ta.addSat(t, demoSat)); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
}

func TestAuthErrors(t *testing.T) {
	noCreds := strings.Replace(demoSat, "credentials:\n  - kind: api_key\n    provider: demo\n", "", 1)
	twoCreds := strings.Replace(demoSat, "    provider: demo\n", "    provider: demo\n  - kind: api_key\n    provider: other\n", 1)
	for name, tt := range map[string]struct {
		sat  string
		args []string
	}{
		"no credentials":   {noCreds, []string{"--no-verify"}},
		"ambiguous":        {twoCreds, []string{"--no-verify"}},
		"unknown provider": {demoSat, []string{"--provider", "nope", "--no-verify"}},
		"unknown flag":     {demoSat, []string{"--nope", "--no-verify"}},
	} {
		t.Run(name, func(t *testing.T) {
			ta := newTestApp(t)
			if code := ta.run(append([]string{"auth", ta.addSat(t, tt.sat)}, tt.args...)...); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
		})
	}
	ta := newTestApp(t)
	if code := ta.run("auth", "missing"); code != ExitError {
		t.Fatalf("unknown sat exit = %d", code)
	}
}

func TestAuthEmptyValue(t *testing.T) {
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": "  "})
	sat := ta.addSat(t, demoSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	ta.assertNothingStored(t, sat)
}

const oauthSat = `name: gh-oauth
version: 0.1.0
connector: {svc: svc-developer-tools, name: connector-github, provider: github, image: example.com/connector-github:1}
capabilities:
  - {name: github.list_issues, effect: read}
credentials:
  - kind: oauth2
    provider: github
    scopes: [repo, read:org]
`

// tokenEndpoint answers every request as a token endpoint would.
type tokenEndpoint struct {
	form url.Values
}

func (e *tokenEndpoint) RoundTrip(req *http.Request) (*http.Response, error) {
	body, _ := io.ReadAll(req.Body)
	e.form, _ = url.ParseQuery(string(body))
	resp, _ := json.Marshal(map[string]any{
		"access_token":  sentinel,
		"refresh_token": sentinel + "-r",
		"expires_in":    3600,
	})
	return &http.Response{StatusCode: http.StatusOK, Header: http.Header{"Content-Type": {"application/json"}}, Body: io.NopCloser(bytes.NewReader(resp)), Request: req}, nil
}

// followRedirect makes ta's browser follow the authorize URL straight to
// its redirect URI with a code, and returns where it stores that URL.
func (ta *testApp) followRedirect() **url.URL {
	var authorizeURL *url.URL
	ta.OpenBrowser = func(raw string) error {
		u, err := url.Parse(raw)
		if err != nil {
			return err
		}
		authorizeURL = u
		q := u.Query()
		go func() {
			resp, err := http.Get(q.Get("redirect_uri") + "?code=abc&state=" + url.QueryEscape(q.Get("state")))
			if err == nil {
				_ = resp.Body.Close()
			}
		}()
		return nil
	}
	return &authorizeURL
}

func TestAuthOAuth(t *testing.T) {
	ta := newTestApp(t)
	endpoint := &tokenEndpoint{}
	ta.HTTPClient = &http.Client{Transport: endpoint}
	ta.env[oauthEnvPrefix+"CLIENT_SECRET"] = "from-env"
	opened := ta.followRedirect()
	sat := ta.addSat(t, oauthSat)
	if code := ta.run("auth", sat, "--client-id", "cid", "--no-verify", "--listen", "127.0.0.1:0"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	authorizeURL := *opened
	if authorizeURL.Host != "github.com" {
		t.Fatalf("authorize URL = %s", authorizeURL)
	}
	if got := authorizeURL.Query().Get("scope"); got != "repo read:org" {
		t.Fatalf("scope = %q", got)
	}
	if !strings.Contains(ta.stderr.String(), authorizeURL.String()) {
		t.Fatal("authorize URL not printed")
	}
	if endpoint.form.Get("code") != "abc" {
		t.Fatalf("code = %q", endpoint.form.Get("code"))
	}
	if endpoint.form.Get("client_secret") != "from-env" {
		t.Fatal("client secret not taken from the environment")
	}
	file := ta.stored(t, sat)
	if file.Kind != "oauth2" || file.OAuth.ClientID != "cid" {
		t.Fatalf("kind=%s client=%s", file.Kind, file.OAuth.ClientID)
	}
	if file.OAuth.AccessToken != sentinel || file.OAuth.RefreshToken == "" {
		t.Fatal("tokens not saved")
	}
	ta.assertNoSentinel(t)
}

func (ta *testApp) savedClient(t *testing.T, group string) credstore.OAuthClient {
	t.Helper()
	c, ok, err := credstore.LoadOAuthClient(ta.home, group)
	if err != nil || !ok {
		t.Fatalf("saved client: ok=%v err=%v", ok, err)
	}
	return c
}

func TestAuthOAuthAsksForAMissingClientAndSavesIt(t *testing.T) {
	ta := newTestApp(t)
	endpoint := &tokenEndpoint{}
	ta.HTTPClient = &http.Client{Transport: endpoint}
	ta.Prompter = &scriptedPrompter{t: t, answers: map[string]any{"OAuth client ID": "asked-id"}}
	secret := sentinel + "-client"
	ta.ReadSecret = func(prompt string) (string, error) {
		if prompt != "OAuth client secret: " {
			t.Fatalf("prompt = %q", prompt)
		}
		return secret, nil
	}
	opened := ta.followRedirect()
	sat := ta.addSat(t, oauthSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	const redirectURI = "http://127.0.0.1:8976/callback"
	if got := (*opened).Query().Get("redirect_uri"); got != redirectURI {
		t.Fatalf("redirect_uri = %q", got)
	}
	for _, want := range []string{"https://github.com/settings/developers", "Set its redirect URI (callback URL) to " + redirectURI, ta.home.OAuthClientPath("github")} {
		if !strings.Contains(ta.stderr.String(), want) {
			t.Errorf("stderr lacks %q:\n%s", want, ta.stderr)
		}
	}
	if endpoint.form.Get("client_id") != "asked-id" || endpoint.form.Get("client_secret") != secret {
		t.Fatal("token request does not use the client asked for")
	}
	if c := ta.savedClient(t, "github"); c.ClientID != "asked-id" || c.ClientSecret != secret {
		t.Fatal("client not saved")
	}
	for path, want := range map[string]os.FileMode{ta.home.OAuthClientsDir(): 0o700, ta.home.OAuthClientPath("github"): 0o600} {
		info, err := os.Stat(path)
		if err != nil {
			t.Fatal(err)
		}
		if info.Mode().Perm() != want {
			t.Errorf("%s mode = %v", path, info.Mode())
		}
	}
	ta.assertNoSentinel(t)
}

func TestAuthOAuthKeepsTheAskedClientWhenSignInFails(t *testing.T) {
	ta := newTestApp(t)
	ta.Prompter = &scriptedPrompter{t: t, answers: map[string]any{"OAuth client ID": "asked-id"}}
	ta.ReadSecret = func(string) (string, error) { return "asked-secret", nil }
	ta.OpenBrowser = func(string) error { return nil }
	sat := ta.addSat(t, oauthSat)
	if code := ta.run("auth", sat, "--no-verify", "--listen", "127.0.0.1:0", "--timeout", "10ms"); code == ExitOK {
		t.Fatal("auth succeeded without a redirect")
	}
	if c := ta.savedClient(t, "github"); c.ClientID != "asked-id" || c.ClientSecret != "asked-secret" {
		t.Fatalf("saved client = %s", c.ClientID)
	}
}

func TestAuthOAuthReusesTheSavedClient(t *testing.T) {
	ta := newTestApp(t)
	endpoint := &tokenEndpoint{}
	ta.HTTPClient = &http.Client{Transport: endpoint}
	if err := credstore.SaveOAuthClient(ta.home, "github", credstore.OAuthClient{ClientID: "saved-id", ClientSecret: "saved-secret"}); err != nil {
		t.Fatal(err)
	}
	ta.followRedirect()
	sat := ta.addSat(t, oauthSat)
	if code := ta.run("auth", sat, "--no-verify", "--listen", "127.0.0.1:0"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if endpoint.form.Get("client_id") != "saved-id" || endpoint.form.Get("client_secret") != "saved-secret" {
		t.Fatalf("form = %v", endpoint.form)
	}
	if strings.Contains(ta.stderr.String(), "saved the") {
		t.Fatalf("saved an unchanged client:\n%s", ta.stderr)
	}
}

func TestAuthOAuthFlagsOverrideTheSavedClient(t *testing.T) {
	ta := newTestApp(t)
	endpoint := &tokenEndpoint{}
	ta.HTTPClient = &http.Client{Transport: endpoint}
	if err := credstore.SaveOAuthClient(ta.home, "github", credstore.OAuthClient{ClientID: "saved-id", ClientSecret: "saved-secret"}); err != nil {
		t.Fatal(err)
	}
	ta.followRedirect()
	sat := ta.addSat(t, oauthSat)
	if code := ta.run("auth", sat, "--no-verify", "--listen", "127.0.0.1:0", "--client-id", "flag-id", "--client-secret", "flag-secret"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if endpoint.form.Get("client_id") != "flag-id" || endpoint.form.Get("client_secret") != "flag-secret" {
		t.Fatalf("form = %v", endpoint.form)
	}
	if c := ta.savedClient(t, "github"); c.ClientID != "flag-id" || c.ClientSecret != "flag-secret" {
		t.Fatalf("saved client = %s", c.ClientID)
	}
}

func TestAuthOAuthPublicClientNeedsNoSecret(t *testing.T) {
	ta := newTestApp(t)
	endpoint := &tokenEndpoint{}
	ta.HTTPClient = &http.Client{Transport: endpoint}
	ta.Prompter = &scriptedPrompter{t: t, answers: map[string]any{"OAuth client ID": "gl-id"}}
	ta.ReadSecret = func(prompt string) (string, error) {
		if !strings.Contains(prompt, "leave empty") {
			t.Fatalf("prompt = %q", prompt)
		}
		return "", nil
	}
	ta.followRedirect()
	sat := ta.addSat(t, strings.NewReplacer("provider: github\n    scopes: [repo, read:org]", "provider: gitlab\n    scopes: [read_api]").Replace(oauthSat))
	if code := ta.run("auth", sat, "--no-verify", "--listen", "127.0.0.1:0"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if endpoint.form.Get("client_id") != "gl-id" || endpoint.form.Has("client_secret") || endpoint.form.Get("code_verifier") == "" {
		t.Fatalf("form = %v", endpoint.form)
	}
}

func TestAuthOAuthWithoutATerminalSaysWhatToDo(t *testing.T) {
	ta := newTestApp(t)
	sat := ta.addSat(t, oauthSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	for _, want := range []string{
		"github needs an OAuth client",
		"Create an OAuth app at https://github.com/settings/developers",
		"Set its redirect URI (callback URL) to http://127.0.0.1:8976/callback",
		"--client-id and --client-secret",
		"$SAT_OAUTH_CLIENT_ID and $SAT_OAUTH_CLIENT_SECRET",
	} {
		if !strings.Contains(ta.stderr.String(), want) {
			t.Errorf("stderr lacks %q:\n%s", want, ta.stderr)
		}
	}
}

func TestAuthOAuthBusyPortSuggestsListen(t *testing.T) {
	ln, err := net.Listen("tcp", defaultListenAddr)
	if err != nil {
		t.Skipf("cannot hold %s: %v", defaultListenAddr, err)
	}
	defer func() { _ = ln.Close() }()
	ta := newTestApp(t)
	sat := ta.addSat(t, oauthSat)
	if code := ta.run("auth", sat, "--no-verify", "--client-id", "cid"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), "--listen") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
}

func TestAuthOAuthUnsupportedProviders(t *testing.T) {
	tests := []struct {
		provider, scope string
		args            []string
		want            string
	}{
		{"ebay", "https://api.ebay.com/oauth/api_scope", []string{"--client-id", "cid", "--client-secret", "x"}, "RuName"},
		{"reddit", "identity", []string{"--client-id", "cid"}, "installed apps"},
	}
	for _, tt := range tests {
		t.Run(tt.provider, func(t *testing.T) {
			sat := strings.NewReplacer("provider: github\n    scopes: [repo, read:org]", "provider: "+tt.provider+"\n    scopes: ['"+tt.scope+"']").Replace(oauthSat)
			ta := newTestApp(t)
			args := append([]string{"auth", ta.addSat(t, sat), "--no-verify", "--listen", "127.0.0.1:0"}, tt.args...)
			if code := ta.run(args...); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
			if !strings.Contains(ta.stderr.String(), tt.want) {
				t.Fatalf("stderr = %s", ta.stderr)
			}
		})
	}
}

// docker run --detach can create the container and then be killed by a
// cancelled context before it prints the container ID.
func TestAuthRemovesContainerWhenDockerRunFails(t *testing.T) {
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	ta.answer("docker image inspect", nil)
	ta.runner.answers["docker run --detach --rm"] = func(call) ([]byte, error) { return nil, context.Canceled }
	ta.answer("docker rm --force sat-verify-", nil)
	if code := ta.run("auth", ta.addSat(t, demoSat)); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	var run []string
	for _, c := range ta.runner.calls {
		if strings.HasPrefix(c.String(), "docker run") {
			run = c.args
		}
	}
	i := slices.Index(run, "--name")
	if i < 0 || i+1 == len(run) {
		t.Fatalf("docker run has no --name: %q", run)
	}
	if !ta.runner.ran("docker rm --force " + run[i+1]) {
		t.Fatal("container not removed after docker run failed")
	}
}

// fakeVaultBin puts a vault script on PATH that records its arguments and
// keeps what it reads from stdin, and returns the directory both land in.
func fakeVaultBin(t *testing.T) string {
	return fakeVaultBinFailing(t, "")
}

// fakeVaultBinFailing is fakeVaultBin, except that commands whose
// arguments contain failOn exit 1.
func fakeVaultBinFailing(t *testing.T, failOn string) string {
	t.Helper()
	dir := t.TempDir()
	script := "#!/bin/sh\necho \"$*\" >> " + dir + "/calls\ncat >> " + dir + "/stdin\n"
	if failOn != "" {
		script += "case \"$*\" in *'" + failOn + "'*) echo 'permission denied' >&2; exit 1;; esac\n"
	}
	if err := os.WriteFile(filepath.Join(dir, "vault"), []byte(script), 0o755); err != nil {
		t.Fatal(err)
	}
	t.Setenv("PATH", dir+string(os.PathListSeparator)+os.Getenv("PATH"))
	return dir
}

func TestAuthSavesToVault(t *testing.T) {
	vault := fakeVaultBin(t)
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	if err := os.MkdirAll(ta.home.CredentialsDir(), 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(ta.home.CredentialsDir(), sat+".json"), []byte("{}"), 0o600); err != nil {
		t.Fatal(err)
	}
	if code := ta.run("auth", sat, "--no-verify", "--vault", "kv/team/app"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	ta.assertNoSentinel(t)
	if !strings.Contains(ta.stderr.String(), "vault://kv/team/app#demo_credentials") {
		t.Fatalf("stderr = %s", ta.stderr)
	}

	calls, err := os.ReadFile(filepath.Join(vault, "calls"))
	if err != nil {
		t.Fatal(err)
	}
	if string(calls) != "kv patch kv/team/app demo_credentials=-\n" {
		t.Fatalf("vault calls = %q", calls)
	}
	data, err := os.ReadFile(filepath.Join(vault, "stdin"))
	if err != nil {
		t.Fatal(err)
	}
	f, err := credentials.Parse(data)
	if err != nil {
		t.Fatal(err)
	}
	if f.Credentials["access_token"] != sentinel {
		t.Fatalf("sent %v", f.Credentials)
	}

	ref, err := os.ReadFile(filepath.Join(ta.home.CredentialsDir(), sat+".ref"))
	if err != nil {
		t.Fatal(err)
	}
	if string(ref) != "vault://kv/team/app#demo_credentials\n" {
		t.Fatalf("ref = %q", ref)
	}
	if _, err := os.Stat(filepath.Join(ta.home.CredentialsDir(), sat+".json")); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("credentials file left behind: %v", err)
	}
	store, err := credstore.For(ta.home, ta.Keyring, sat)
	if err != nil {
		t.Fatal(err)
	}
	if _, ok := store.(*credstore.VaultStore); !ok {
		t.Fatalf("For = %#v", store)
	}
}

func TestAuthKeepsCredentialsInVault(t *testing.T) {
	vault := fakeVaultBin(t)
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	ref := filepath.Join(ta.home.CredentialsDir(), sat+".ref")
	if err := os.MkdirAll(ta.home.CredentialsDir(), 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(ref, []byte("vault://kv/team/app#shared_demo\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	calls, err := os.ReadFile(filepath.Join(vault, "calls"))
	if err != nil {
		t.Fatal(err)
	}
	if string(calls) != "kv patch kv/team/app shared_demo=-\n" {
		t.Fatalf("vault calls = %q", calls)
	}
	if got, err := os.ReadFile(ref); err != nil || string(got) != "vault://kv/team/app#shared_demo\n" {
		t.Fatalf("ref = %q, %v", got, err)
	}
	if _, err := os.Stat(filepath.Join(ta.home.CredentialsDir(), sat+".json")); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("credentials file written: %v", err)
	}
}

func TestAuthFileMovesCredentialsOutOfVault(t *testing.T) {
	vault := fakeVaultBin(t)
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	ref := filepath.Join(ta.home.CredentialsDir(), sat+".ref")
	if err := os.MkdirAll(ta.home.CredentialsDir(), 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(ref, []byte("vault://kv/team/app#demo_credentials\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	if code := ta.run("auth", sat, "--no-verify", "--file"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if _, err := os.Stat(ref); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("ref left behind: %v", err)
	}
	if f := ta.stored(t, sat); f.Credentials["access_token"] != sentinel {
		t.Fatalf("stored %v", f.Credentials)
	}
	checkVault(t, vault,
		"kv get -format=json -field=demo_credentials kv/team/app\n"+
			"kv get -format=json -field=demo_credentials kv/team/app\n"+
			"kv patch -method=patch kv/team/app -\n",
		`{"demo_credentials":null}`)
	if !strings.Contains(ta.stderr.String(), "deleted the old copy from vault://kv/team/app#demo_credentials") {
		t.Errorf("stderr = %s", ta.stderr)
	}
}

func checkVault(t *testing.T, dir, wantCalls, wantStdin string) {
	t.Helper()
	calls, err := os.ReadFile(filepath.Join(dir, "calls"))
	if err != nil {
		t.Fatal(err)
	}
	if string(calls) != wantCalls {
		t.Errorf("vault calls = %q, want %q", calls, wantCalls)
	}
	stdin, _ := os.ReadFile(filepath.Join(dir, "stdin"))
	if wantStdin != "" && !strings.Contains(string(stdin), wantStdin) {
		t.Errorf("vault stdin lacks %s", wantStdin)
	}
}

func TestAuthVaultMovesBetweenEntries(t *testing.T) {
	vault := fakeVaultBin(t)
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	ref := filepath.Join(ta.home.CredentialsDir(), sat+".ref")
	if err := os.MkdirAll(ta.home.CredentialsDir(), 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(ref, []byte("vault://kv/team/a#demo_credentials\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	if code := ta.run("auth", sat, "--no-verify", "--vault", "kv/team/b"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	checkVault(t, vault,
		"kv patch kv/team/b demo_credentials=-\n"+
			"kv get -format=json -field=demo_credentials kv/team/a\n"+
			"kv get -format=json -field=demo_credentials kv/team/a\n"+
			"kv patch -method=patch kv/team/a -\n",
		`{"demo_credentials":null}`)
	if got, err := os.ReadFile(ref); err != nil || string(got) != "vault://kv/team/b#demo_credentials\n" {
		t.Fatalf("ref = %q, %v", got, err)
	}
}

func TestAuthWarnsWhenTheOldCopyRemains(t *testing.T) {
	fakeVaultBinFailing(t, "-method=patch")
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, demoSat)
	ref := filepath.Join(ta.home.CredentialsDir(), sat+".ref")
	if err := os.MkdirAll(ta.home.CredentialsDir(), 0o700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(ref, []byte("vault://kv/team/app#demo_credentials\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	if code := ta.run("auth", sat, "--no-verify", "--file"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if f := ta.stored(t, sat); f.Credentials["access_token"] != sentinel {
		t.Fatalf("stored %v", f.Credentials)
	}
	for _, want := range []string{
		"saved credentials for demo",
		"the old copy of demo's credentials in vault://kv/team/app#demo_credentials was not deleted",
		`delete it with: echo '{"demo_credentials":null}' | vault kv patch -method=patch kv/team/app -`,
	} {
		if !strings.Contains(ta.stderr.String(), want) {
			t.Errorf("stderr lacks %q:\n%s", want, ta.stderr)
		}
	}
	ta.assertNoSentinel(t)
}

func TestAuthRejectsVaultAndFile(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("auth", ta.addSat(t, demoSat), "--no-verify", "--vault", "kv/team/app", "--file"); code == ExitOK {
		t.Fatal("accepted --vault with --file")
	}
	if !strings.Contains(ta.stderr.String(), "mutually exclusive") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
}

func TestAuthRejectsBadVaultPath(t *testing.T) {
	for _, path := range []string{"-x", "/kv/a", "kv/a#b", "kv/a b"} {
		ta := newTestApp(t)
		if code := ta.run("auth", ta.addSat(t, demoSat), "--no-verify", "--vault", path); code != ExitError {
			t.Fatalf("--vault %q: exit = %d", path, code)
		}
	}
}

const githubTokenSat = `name: gh-token
version: 0.1.0
connector: {svc: svc-developer-tools, name: connector-github, provider: github, image: example.com/connector-github:1}
capabilities:
  - {name: github.list_issues, effect: read, pins: {owner: {eq: acme}, repo: {eq: web}}}
  - {name: github.create_issue_comment, effect: write, pins: {owner: {eq: acme}, repo: {eq: web}}}
credentials:
  - kind: api_key
    provider: github
`

func TestAuthAPIKeyOpensAPrefilledTokenPage(t *testing.T) {
	ta := newTestApp(t)
	var opened []string
	ta.OpenBrowser = func(u string) error {
		opened = append(opened, u)
		return nil
	}
	ta.ReadSecret = func(prompt string) (string, error) {
		if len(opened) != 1 {
			t.Fatal("prompted before opening the token page")
		}
		return sentinel, nil
	}
	sat := ta.addSat(t, githubTokenSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	const want = "https://github.com/settings/personal-access-tokens/new?description=Used+by+the+gh-token+sat.&expires_in=90&issues=write&metadata=read&name=sat+gh-token&target_name=acme"
	if len(opened) != 1 || opened[0] != want {
		t.Fatalf("opened %q", opened)
	}
	for _, s := range []string{want, "pick acme/web"} {
		if !strings.Contains(ta.stderr.String(), s) {
			t.Errorf("stderr lacks %q:\n%s", s, ta.stderr)
		}
	}
	if ta.stored(t, sat).Credentials["access_token"] != sentinel {
		t.Fatal("token not saved")
	}
	ta.assertNoSentinel(t)
}

func TestAuthAPIKeyClassicTokenUsesTheConnectorsScopes(t *testing.T) {
	_, addr := startFakeConnector(t, true)
	ta := newTestApp(t)
	ta.verifyWith(addr)
	ta.answer("docker run --rm --network none", []byte(`{"capabilities": [
		{"capabilityId": "github.list_issues", "requiredScopes": ["repo"]},
		{"capabilityId": "github.merge_pull", "requiredScopes": ["repo", "workflow"]},
		{"capabilityId": "github.delete_repo", "requiredScopes": ["delete_repo"]}]}`))
	var opened string
	ta.OpenBrowser = func(u string) error {
		opened = u
		return nil
	}
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	sat := ta.addSat(t, strings.Replace(githubTokenSat, "github.create_issue_comment", "github.merge_pull", 1))
	if code := ta.run("auth", sat); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if want := "https://github.com/settings/tokens/new?description=sat+gh-token&scopes=repo%2Cworkflow"; opened != want {
		t.Fatalf("opened %s", opened)
	}
}

func TestAuthOAuthOffersAPersonalToken(t *testing.T) {
	ta := newTestApp(t)
	sat := ta.addSat(t, oauthSat)
	if code := ta.run("auth", sat, "--no-verify"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), "run sat edit gh-oauth --advanced") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
}
