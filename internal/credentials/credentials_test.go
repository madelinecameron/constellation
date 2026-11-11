package credentials

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"go.yaml.in/yaml/v3"

	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/oauth"
)

const oauthJSON = `{
  "version": 1,
  "provider": "gmail",
  "kind": "oauth2",
  "oauth": {
    "access_token": "ya29.example",
    "refresh_token": "1//example",
    "token_type": "Bearer",
    "expiry": "2026-11-08T12:00:00Z",
    "scopes": [
      "https://www.googleapis.com/auth/gmail.readonly"
    ],
    "client_id": "example.apps.googleusercontent.com",
    "client_secret": "shh"
  }
}
`

func oauthFile() *File {
	return &File{
		Version:  Version,
		Provider: "gmail",
		Kind:     manifest.CredentialOAuth2,
		OAuth: &OAuth{
			AccessToken:  "ya29.example",
			RefreshToken: "1//example",
			TokenType:    "Bearer",
			Expiry:       time.Date(2026, 11, 8, 12, 0, 0, 0, time.UTC),
			Scopes:       []string{"https://www.googleapis.com/auth/gmail.readonly"},
			ClientID:     "example.apps.googleusercontent.com",
			ClientSecret: "shh",
		},
	}
}

func eq[T comparable](t *testing.T, what string, got, want T) {
	t.Helper()
	if got != want {
		t.Errorf("%s = %v, want %v", what, got, want)
	}
}

func TestMarshalShape(t *testing.T) {
	data, err := oauthFile().Marshal()
	if err != nil {
		t.Fatal(err)
	}
	eq(t, "json", string(data), oauthJSON)
	f, err := Parse(data)
	if err != nil {
		t.Fatal(err)
	}
	eq(t, "expiry", f.OAuth.Expiry.Equal(oauthFile().OAuth.Expiry), true)
	eq(t, "client secret", f.OAuth.ClientSecret, "shh")
}

func TestValidate(t *testing.T) {
	cases := map[string]string{
		"version":       `{"version":2,"provider":"x","kind":"api_key","credentials":{"k":"v"}}`,
		"provider":      `{"version":1,"kind":"api_key","credentials":{"k":"v"}}`,
		"kind":          `{"version":1,"provider":"x","kind":"basic","credentials":{"k":"v"}}`,
		"empty fields":  `{"version":1,"provider":"x","kind":"api_key"}`,
		"oauth on key":  `{"version":1,"provider":"x","kind":"api_key","credentials":{"k":"v"},"oauth":{"access_token":"t"}}`,
		"no access":     `{"version":1,"provider":"x","kind":"oauth2","oauth":{"refresh_token":"r"}}`,
		"unknown field": `{"version":1,"provider":"x","kind":"api_key","credentials":{"k":"v"},"extra":1}`,
		"trailing":      `{"version":1,"provider":"x","kind":"api_key","credentials":{"k":"v"}} {}`,
		"duplicate":     `{"version":1,"provider":"x","kind":"oauth2","oauth":{"access_token":"a","access_token":"b"}}`,
		"case variant":  `{"version":1,"Provider":"x","kind":"api_key","credentials":{"k":"v"}}`,
		"dup provider":  `{"version":1,"provider":"x","provider":"y","kind":"api_key","credentials":{"k":"v"}}`,
	}
	for name, doc := range cases {
		if _, err := Parse([]byte(doc)); err == nil {
			t.Errorf("%s: accepted", name)
		}
	}
	ok := `{"version":1,"provider":"airtable","kind":"api_key","credentials":{"personal_access_token":"pat"}}`
	if _, err := Parse([]byte(ok)); err != nil {
		t.Fatal(err)
	}
}

func TestWriteAndLoad(t *testing.T) {
	dir := t.TempDir()
	path := filepath.Join(dir, SecretName)
	if err := os.WriteFile(path, []byte("old"), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := oauthFile().Write(path); err != nil {
		t.Fatal(err)
	}
	info, err := os.Stat(path)
	if err != nil {
		t.Fatal(err)
	}
	eq(t, "mode", info.Mode().Perm(), 0o600)
	f, err := Load(path)
	if err != nil {
		t.Fatal(err)
	}
	eq(t, "access", f.OAuth.AccessToken, "ya29.example")
	entries, _ := os.ReadDir(dir)
	eq(t, "files in dir", len(entries), 1)

	bad := &File{Version: Version, Provider: "x", Kind: manifest.CredentialAPIKey}
	if err := bad.Write(path); err == nil {
		t.Fatal("invalid file written")
	}
	if _, err := Load(path); err != nil {
		t.Fatalf("failed write clobbered the file: %v", err)
	}
}

func TestPath(t *testing.T) {
	t.Setenv(PathEnv, "")
	eq(t, "default", Path(), "/run/secrets/sat-credentials")
	t.Setenv(PathEnv, "/tmp/creds.json")
	eq(t, "override", Path(), "/tmp/creds.json")
}

func TestConnectorCredentials(t *testing.T) {
	f := oauthFile()
	f.Credentials = map[string]string{"from_email": "a@example.com"}
	c := f.ConnectorCredentials()
	eq(t, "access", c.Token.GetAccessToken(), "ya29.example")
	eq(t, "type", c.Token.GetTokenType(), "Bearer")
	c.Values["from_email"] = "changed"
	eq(t, "file's from_email", f.Credentials["from_email"], "a@example.com")

	k := &File{Version: Version, Provider: "airtable", Kind: manifest.CredentialAPIKey, Credentials: map[string]string{"k": "v"}}
	c = k.ConnectorCredentials()
	eq(t, "token is nil", c.Token == nil, true)
	eq(t, "value", c.Values["k"], "v")
}

func TestTokenRoundTrip(t *testing.T) {
	o := oauthFile().OAuth
	tok := o.Token()
	tok.AccessToken = "fresh"
	tok.Scopes[0] = "changed"
	eq(t, "file scopes untouched", o.Scopes[0], "https://www.googleapis.com/auth/gmail.readonly")
	o.SetToken(oauth.Token{AccessToken: "fresh", RefreshToken: "r2", TokenType: "Bearer"})
	eq(t, "access", o.AccessToken, "fresh")
	eq(t, "refresh", o.RefreshToken, "r2")
	eq(t, "client kept", o.ClientID, "example.apps.googleusercontent.com")
}

func TestOAuthConfig(t *testing.T) {
	f := oauthFile()
	f.Provider = "mastodon"
	f.OAuth.Vars = map[string]string{"instance": "mastodon.social"}
	cfg, err := f.OAuthConfig()
	if err != nil {
		t.Fatal(err)
	}
	eq(t, "provider", cfg.Provider.ID, "mastodon")
	eq(t, "client", cfg.ClientID, f.OAuth.ClientID)
	eq(t, "instance", cfg.Vars["instance"], "mastodon.social")
	f.Provider = "nope"
	if _, err := f.OAuthConfig(); err == nil {
		t.Fatal("unknown provider accepted")
	}
}

func TestKubernetesSecret(t *testing.T) {
	out, err := oauthFile().KubernetesSecret("gmail-triage", "agents")
	if err != nil {
		t.Fatal(err)
	}
	var doc kubernetesSecret
	if err := yaml.Unmarshal(out, &doc); err != nil {
		t.Fatal(err)
	}
	eq(t, "apiVersion", doc.APIVersion, "v1")
	eq(t, "kind", doc.Kind, "Secret")
	eq(t, "type", doc.Type, "Opaque")
	eq(t, "name", doc.Metadata.Name, "gmail-triage")
	eq(t, "namespace", doc.Metadata.Namespace, "agents")
	eq(t, "stringData", doc.StringData[SecretName], oauthJSON)
	if _, err := oauthFile().KubernetesSecret("Bad_Name", ""); err == nil {
		t.Fatal("invalid name accepted")
	}
}

func TestComposeSecrets(t *testing.T) {
	out, err := ComposeSecrets("gmail-triage", "./sat-credentials.json")
	if err != nil {
		t.Fatal(err)
	}
	var doc composeFile
	if err := yaml.Unmarshal([]byte(out), &doc); err != nil {
		t.Fatal(err)
	}
	mount := doc.Services["gmail-triage"].Secrets[0]
	eq(t, "source", mount.Source, SecretName)
	eq(t, "target", mount.Target, SecretName)
	eq(t, "file", doc.Secrets[SecretName].File, "./sat-credentials.json")
	eq(t, "command", DockerSecretCommand(), "docker secret create sat-credentials -")
}

func TestParseTarget(t *testing.T) {
	for in, want := range map[string]Target{"file": TargetFile, "docker": TargetDocker, "k8s": TargetKubernetes, "kubernetes": TargetKubernetes} {
		got, err := ParseTarget(in)
		if err != nil {
			t.Error(err)
		}
		eq(t, in, got, want)
	}
	if _, err := ParseTarget("vault"); err == nil {
		t.Error("unknown target accepted")
	}
}

// TestDocExamples checks that every JSON example in docs/credentials.md is a
// valid credentials file.
func TestDocExamples(t *testing.T) {
	doc, err := os.ReadFile("../../docs/credentials.md")
	if err != nil {
		t.Fatal(err)
	}
	blocks := strings.Split(string(doc), "```json\n")[1:]
	if len(blocks) == 0 {
		t.Fatal("no JSON examples")
	}
	for _, b := range blocks {
		example, _, _ := strings.Cut(b, "```")
		f, err := Parse([]byte(example))
		if err != nil {
			t.Errorf("%v:\n%s", err, example)
			continue
		}
		if f.Kind == manifest.CredentialOAuth2 {
			if _, err := f.OAuthConfig(); err != nil {
				t.Errorf("%v:\n%s", err, example)
			}
		}
	}
}
