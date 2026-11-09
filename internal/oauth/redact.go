package oauth

import (
	"fmt"
	"io"
	"log/slog"
)

const redacted = "[REDACTED]"

// redact replaces any content of s with a marker, so an empty secret still
// reads as empty.
func redact(s string) string {
	if s == "" {
		return ""
	}
	return redacted
}

// String describes t with its tokens redacted.
func (t Token) String() string {
	return fmt.Sprintf("oauth.Token{AccessToken:%s RefreshToken:%s TokenType:%s Expiry:%s Scopes:%v}",
		redact(t.AccessToken), redact(t.RefreshToken), t.TokenType, t.Expiry, t.Scopes)
}

// Format prints String for every verb, so no verb shows the tokens.
func (t Token) Format(f fmt.State, _ rune) { _, _ = io.WriteString(f, t.String()) }

// LogValue logs String.
func (t Token) LogValue() slog.Value { return slog.StringValue(t.String()) }

// String describes c with the client secret redacted.
func (c Config) String() string {
	return fmt.Sprintf("oauth.Config{Provider:%s ClientID:%s ClientSecret:%s Scopes:%v Vars:%v}",
		c.Provider.ID, c.ClientID, redact(c.ClientSecret), c.Scopes, c.Vars)
}

// Format prints String for every verb, so no verb shows the secret.
func (c Config) Format(f fmt.State, _ rune) { _, _ = io.WriteString(f, c.String()) }

// LogValue logs String.
func (c Config) LogValue() slog.Value { return slog.StringValue(c.String()) }

// String describes r with its tokens and client secret redacted.
func (r LoopbackResult) String() string {
	return fmt.Sprintf("oauth.LoopbackResult{Token:%s ClientID:%s ClientSecret:%s RedirectURI:%s}",
		r.Token, r.ClientID, redact(r.ClientSecret), r.RedirectURI)
}

// Format prints String for every verb, so no verb shows the secrets.
func (r LoopbackResult) Format(f fmt.State, _ rune) { _, _ = io.WriteString(f, r.String()) }

// LogValue logs String.
func (r LoopbackResult) LogValue() slog.Value { return slog.StringValue(r.String()) }
