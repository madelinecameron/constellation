package credentials

import (
	"fmt"
	"io"
	"log/slog"
	"maps"
	"slices"
	"strings"
)

// redact replaces any content of s with a marker, so an empty secret still
// reads as empty.
func redact(s string) string {
	if s == "" {
		return ""
	}
	return "[REDACTED]"
}

func redactValues(m map[string]string) string {
	var b strings.Builder
	b.WriteString("map[")
	for i, k := range slices.Sorted(maps.Keys(m)) {
		if i > 0 {
			b.WriteByte(' ')
		}
		b.WriteString(k + ":" + redact(m[k]))
	}
	b.WriteByte(']')
	return b.String()
}

// String describes f with every credential value and secret redacted.
func (f File) String() string {
	oauth := "<nil>"
	if f.OAuth != nil {
		oauth = f.OAuth.String()
	}
	return fmt.Sprintf("credentials.File{Version:%d Provider:%s Kind:%s Credentials:%s OAuth:%s}",
		f.Version, f.Provider, f.Kind, redactValues(f.Credentials), oauth)
}

// Format prints String for every verb, so no verb shows the secrets.
func (f File) Format(s fmt.State, _ rune) { _, _ = io.WriteString(s, f.String()) }

// LogValue logs String.
func (f File) LogValue() slog.Value { return slog.StringValue(f.String()) }

// String describes o with its tokens and client secret redacted.
func (o OAuth) String() string {
	return fmt.Sprintf("credentials.OAuth{AccessToken:%s RefreshToken:%s TokenType:%s Expiry:%v Scopes:%v ClientID:%s ClientSecret:%s Vars:%v}",
		redact(o.AccessToken), redact(o.RefreshToken), o.TokenType, o.Expiry, o.Scopes, o.ClientID, redact(o.ClientSecret), o.Vars)
}

// Format prints String for every verb, so no verb shows the secrets.
func (o OAuth) Format(s fmt.State, _ rune) { _, _ = io.WriteString(s, o.String()) }

// LogValue logs String.
func (o OAuth) LogValue() slog.Value { return slog.StringValue(o.String()) }
