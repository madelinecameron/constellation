package cli

import (
	"bytes"
	"context"
	"encoding/json"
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

func TestAuthAPIKeyVerifiedWritesFile(t *testing.T) {
	f, addr := startFakeConnector(t, true)
	ta := newTestApp(t)
	prompts := ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	out := filepath.Join(t.TempDir(), "creds.json")
	if code := ta.run("auth", satDir(t, demoSat), "--connector-addr", addr, "--out", out); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if len(*prompts) != 1 {
		t.Fatalf("prompts = %q", *prompts)
	}
	info, err := os.Stat(out)
	if err != nil {
		t.Fatal(err)
	}
	if info.Mode().Perm() != 0o600 {
		t.Fatalf("mode = %v", info.Mode())
	}
	file, err := credentials.Load(out)
	if err != nil {
		t.Fatal(err)
	}
	if file.Provider != "demo" || file.Kind != "api_key" || file.Credentials["access_token"] != sentinel {
		t.Fatalf("file has provider=%s kind=%s", file.Provider, file.Kind)
	}
	if len(f.requests) != 1 || f.requests[0].GetProviderId() != "demo" || f.requests[0].GetCredentials()["access_token"] != sentinel {
		t.Fatalf("got %d verify requests", len(f.requests))
	}
	ta.assertNoSentinel(t)
}

func TestAuthAPIKeyCustomFields(t *testing.T) {
	_, addr := startFakeConnector(t, true)
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"api_key": sentinel, "secret_key": sentinel + "-2"})
	out := filepath.Join(t.TempDir(), "creds.json")
	if code := ta.run("auth", satDir(t, demoSat), "--connector-addr", addr, "--field", "api_key", "--field", "secret_key", "--out", out); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	file, err := credentials.Load(out)
	if err != nil {
		t.Fatal(err)
	}
	if len(file.Credentials) != 2 || file.Credentials["secret_key"] != sentinel+"-2" {
		t.Fatalf("credentials have %d fields", len(file.Credentials))
	}
}

func TestAuthRefusesUnverified(t *testing.T) {
	_, addr := startFakeConnector(t, false)
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	out := filepath.Join(t.TempDir(), "creds.json")
	if code := ta.run("auth", satDir(t, demoSat), "--connector-addr", addr, "--out", out); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if _, err := os.Stat(out); !os.IsNotExist(err) {
		t.Fatal("credentials written after failed verification")
	}
	if !strings.Contains(ta.stderr.String(), connectorclient.CodeInvalidToken) || !strings.Contains(ta.stderr.String(), "--no-verify") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
	ta.assertNoSentinel(t)
}

func TestAuthNoVerifyWrites(t *testing.T) {
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	out := filepath.Join(t.TempDir(), "creds.json")
	if code := ta.run("auth", satDir(t, demoSat), "--no-verify", "--out", out); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if _, err := credentials.Load(out); err != nil {
		t.Fatal(err)
	}
	if len(ta.runner.calls) != 0 {
		t.Fatalf("ran %v", ta.runner.calls)
	}
}

func TestAuthVerifiesWithDockerImage(t *testing.T) {
	_, addr := startFakeConnector(t, true)
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	ta.answer("docker run --detach --rm", []byte("c0ffee\n"))
	ta.answer("docker port sat-verify-", []byte("0.0.0.0:1\n"+addr+"\n"))
	ta.answer("docker rm --force sat-verify-", nil)
	out := filepath.Join(t.TempDir(), "creds.json")
	if code := ta.run("auth", satDir(t, demoSat), "--out", out); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	run := ta.runner.calls[0].String()
	for _, want := range []string{"--publish 127.0.0.1::50051", "--cap-drop ALL", "--memory 256m", "--pids-limit 512", "--user 10002", "--entrypoint python example.com/connector-demo:1 main.py"} {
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
}

func TestAuthDockerTarget(t *testing.T) {
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	out := filepath.Join(t.TempDir(), "creds.json")
	if code := ta.run("auth", satDir(t, demoSat), "--no-verify", "--to", "docker", "--out", out); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if !strings.Contains(ta.stdout.String(), "docker secret create sat-credentials - < "+out) {
		t.Fatalf("stdout = %s", ta.stdout)
	}
	ta.assertNoSentinel(t)
}

func TestAuthDockerTargetToStdout(t *testing.T) {
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	if code := ta.run("auth", satDir(t, demoSat), "--no-verify", "--to", "docker", "--out", "-"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if _, err := credentials.Parse(ta.stdout.Bytes()); err != nil {
		t.Fatalf("stdout is not a credentials file: %v", err)
	}
	if strings.Contains(ta.stderr.String(), sentinel) {
		t.Fatal("credential on stderr")
	}
}

func TestAuthKubernetesTarget(t *testing.T) {
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	out := filepath.Join(t.TempDir(), "secret.yaml")
	if code := ta.run("auth", satDir(t, demoSat), "--no-verify", "--to", "k8s", "--namespace", "sats", "--out", out); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	info, err := os.Stat(out)
	if err != nil {
		t.Fatal(err)
	}
	if info.Mode().Perm() != 0o600 {
		t.Fatalf("mode = %v", info.Mode())
	}
	data, _ := os.ReadFile(out)
	for _, want := range []string{"kind: Secret", "name: demo-credentials", "namespace: sats", sentinel} {
		if !bytes.Contains(data, []byte(want)) {
			t.Errorf("Secret lacks %q", want)
		}
	}
	ta.assertNoSentinel(t)
}

func TestAuthErrors(t *testing.T) {
	noCreds := strings.Replace(demoSat, "credentials:\n  - kind: api_key\n    provider: demo\n", "", 1)
	twoCreds := strings.Replace(demoSat, "    provider: demo\n", "    provider: demo\n  - kind: api_key\n    provider: other\n", 1)
	for name, args := range map[string][]string{
		"no credentials":   {"auth", satDir(t, noCreds), "--no-verify"},
		"ambiguous":        {"auth", satDir(t, twoCreds), "--no-verify"},
		"unknown provider": {"auth", satDir(t, demoSat), "--provider", "nope", "--no-verify"},
		"bad target":       {"auth", satDir(t, demoSat), "--to", "s3"},
		"two sources":      {"auth", satDir(t, demoSat), "--image", "i", "--connector-addr", "a"},
	} {
		t.Run(name, func(t *testing.T) {
			ta := newTestApp(t)
			if code := ta.run(args...); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
		})
	}
}

func TestAuthEmptyValue(t *testing.T) {
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": "  "})
	if code := ta.run("auth", satDir(t, demoSat), "--no-verify", "--out", filepath.Join(t.TempDir(), "c.json")); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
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

func TestAuthOAuth(t *testing.T) {
	ta := newTestApp(t)
	endpoint := &tokenEndpoint{}
	ta.HTTPClient = &http.Client{Transport: endpoint}
	ta.Getenv = func(k string) string {
		if k == oauthEnvPrefix+"CLIENT_SECRET" {
			return "from-env"
		}
		return ""
	}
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
	out := filepath.Join(t.TempDir(), "creds.json")
	if code := ta.run("auth", satDir(t, oauthSat), "--client-id", "cid", "--out", out); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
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
	file, err := credentials.Load(out)
	if err != nil {
		t.Fatal(err)
	}
	if file.Kind != "oauth2" || file.OAuth.ClientID != "cid" {
		t.Fatalf("kind=%s client=%s", file.Kind, file.OAuth.ClientID)
	}
	if file.OAuth.AccessToken != sentinel || file.OAuth.RefreshToken == "" {
		t.Fatal("tokens not saved")
	}
	ta.assertNoSentinel(t)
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
			if code := ta.run(append([]string{"auth", satDir(t, sat)}, tt.args...)...); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
			if !strings.Contains(ta.stderr.String(), tt.want) {
				t.Fatalf("stderr = %s", ta.stderr)
			}
		})
	}
}

func TestAuthRejectsImageThatIsAFlag(t *testing.T) {
	flagImage := strings.Replace(demoSat, "image: example.com/connector-demo:1", "image: --privileged", 1)
	ta := newTestApp(t)
	if code := ta.run("auth", satDir(t, flagImage)); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if len(ta.runner.calls) > 0 {
		t.Fatalf("ran %s", ta.runner.calls[0])
	}
}

// docker run --detach can create the container and then be killed by a
// cancelled context before it prints the container ID.
func TestAuthRemovesContainerWhenDockerRunFails(t *testing.T) {
	ta := newTestApp(t)
	ta.answerPrompts(t, map[string]string{"access_token": sentinel})
	ta.runner.answers["docker run --detach --rm"] = func(call) ([]byte, error) { return nil, context.Canceled }
	ta.answer("docker rm --force sat-verify-", nil)
	if code := ta.run("auth", satDir(t, demoSat)); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	run := ta.runner.calls[0].args
	i := slices.Index(run, "--name")
	if i < 0 || i+1 == len(run) {
		t.Fatalf("docker run has no --name: %s", ta.runner.calls[0])
	}
	if !ta.runner.ran("docker rm --force " + run[i+1]) {
		t.Fatal("container not removed after docker run failed")
	}
}
