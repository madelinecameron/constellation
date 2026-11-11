package credentials

import (
	"bytes"
	"fmt"
	"log/slog"
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/internal/manifest"
)

func formatEverywhere(v any) []string {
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
	return outs
}

func TestSecretsAreRedacted(t *testing.T) {
	fields := &File{Version: Version, Provider: "stripe", Kind: manifest.CredentialAPIKey, Credentials: map[string]string{"account": "acct-hidden", "empty": ""}}
	f := oauthFile()
	cases := []struct {
		v       any
		want    string
		secrets []string
	}{
		{f, "ClientID:example.apps.googleusercontent.com", []string{"ya29.example", "1//example", "shh"}},
		{*f, "Provider:gmail", []string{"ya29.example", "1//example", "shh"}},
		{f.OAuth, "TokenType:Bearer", []string{"ya29.example", "1//example", "shh"}},
		{*f.OAuth, "Scopes:[https://www.googleapis.com/auth/gmail.readonly]", []string{"ya29.example", "1//example", "shh"}},
		{fields, "Credentials:map[account:[REDACTED] empty:]", []string{"acct-hidden"}},
	}
	for _, c := range cases {
		for _, out := range formatEverywhere(c.v) {
			for _, s := range c.secrets {
				for _, form := range []string{s, fmt.Sprintf("%x", s), fmt.Sprintf("%X", s)} {
					if strings.Contains(out, form) {
						t.Errorf("secret %q leaked in %q", s, out)
					}
				}
			}
		}
		if got := fmt.Sprint(c.v); !strings.Contains(got, c.want) {
			t.Errorf("%s does not contain %s", got, c.want)
		}
	}
}
