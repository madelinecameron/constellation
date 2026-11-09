package oauth

import (
	"bytes"
	"fmt"
	"log/slog"
	"strings"
	"testing"
	"time"
)

// assertRedacted formats v with every verb, on its own and nested in a
// struct and through slog, and fails if any secret shows up.
func assertRedacted(t *testing.T, v any, want string, secrets ...string) {
	t.Helper()
	var outs []string
	for _, verb := range []string{"%v", "%+v", "%#v", "%s", "%q", "%x", "%X", "%d"} {
		outs = append(outs, fmt.Sprintf(verb, v), fmt.Sprintf(verb, struct{ V any }{v}))
	}
	outs = append(outs, fmt.Sprint(v), fmt.Sprintln(v))
	for _, h := range []func(*bytes.Buffer) slog.Handler{
		func(b *bytes.Buffer) slog.Handler { return slog.NewJSONHandler(b, nil) },
		func(b *bytes.Buffer) slog.Handler { return slog.NewTextHandler(b, nil) },
	} {
		var buf bytes.Buffer
		slog.New(h(&buf)).Info("msg", "v", v)
		outs = append(outs, buf.String())
	}
	for _, out := range outs {
		for _, s := range secrets {
			for _, form := range []string{s, fmt.Sprintf("%x", s), fmt.Sprintf("%X", s)} {
				if strings.Contains(out, form) {
					t.Errorf("secret %q leaked in %q", s, out)
				}
			}
		}
	}
	if got := fmt.Sprint(v); !strings.Contains(got, want) {
		t.Errorf("%s does not contain %s", got, want)
	}
}

func TestSecretsAreRedacted(t *testing.T) {
	tok := Token{AccessToken: "at-secret", RefreshToken: "rt-secret", TokenType: "Bearer", Expiry: time.Unix(0, 0).UTC(), Scopes: []string{"read"}}
	assertRedacted(t, tok, "TokenType:Bearer", "at-secret", "rt-secret")
	assertRedacted(t, &tok, "Scopes:[read]", "at-secret", "rt-secret")

	cfg := Config{Provider: mustLookup(t, "gmail"), ClientID: "cid", ClientSecret: "cs-secret", Scopes: []string{"read"}}
	assertRedacted(t, cfg, "ClientID:cid", "cs-secret")

	res := LoopbackResult{Token: tok, ClientID: "cid", ClientSecret: "cs-secret", RedirectURI: "http://127.0.0.1:1/callback"}
	assertRedacted(t, res, "RedirectURI:http://127.0.0.1:1/callback", "at-secret", "rt-secret", "cs-secret")
}
