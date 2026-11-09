package satruntime

import (
	"context"
	"encoding/base64"
	"errors"
	"net/http"
	"net/url"
	"slices"
	"strings"
	"sync"
	"time"

	"github.com/clawband/constellation/internal/connectorclient"
	"github.com/clawband/constellation/internal/credentials"
	"github.com/clawband/constellation/internal/manifest"
	"github.com/clawband/constellation/internal/oauth"
)

const (
	// refreshMargin is how long before expiry a token is refreshed.
	refreshMargin  = time.Minute
	refreshTimeout = 30 * time.Second
	// minSecretLen keeps short, likely non-secret credential fields such as
	// a region code from being redacted out of every message.
	minSecretLen = 6
)

var errRefreshUnavailable = errors.New("credentials cannot be refreshed")

type refreshFunc func(ctx context.Context, tok oauth.Token) (oauth.Token, error)

// credentialSource holds the sat's credentials in memory. The mounted
// credentials file is read-only, so refreshed OAuth tokens live only here.
type credentialSource struct {
	now     func() time.Time
	refresh refreshFunc

	mu       sync.Mutex
	file     *credentials.File
	inflight *refreshCall
	// secrets are the forms of every credential value held, as they may
	// appear in connector messages.
	secrets []string
	// withheld are every refresh token and client secret held, which the
	// connector must never get.
	withheld map[string]bool
}

type refreshCall struct {
	done chan struct{}
	err  error
}

// newCredentialSource copies f, which may be nil for a sat without
// credentials. OAuth refreshes use httpClient, or oauth's default when nil.
func newCredentialSource(f *credentials.File, httpClient *http.Client, now func() time.Time) (*credentialSource, error) {
	s := &credentialSource{now: now, withheld: map[string]bool{}}
	if f == nil {
		return s, nil
	}
	cp := *f
	if f.OAuth != nil {
		o := *f.OAuth
		cp.OAuth = &o
	}
	s.file = &cp
	for _, v := range f.Credentials {
		s.addSecret(v)
	}
	if f.Kind == manifest.CredentialOAuth2 {
		cfg, err := f.OAuthConfig()
		if err != nil {
			return nil, err
		}
		cfg.HTTPClient = httpClient
		s.refresh = cfg.Refresh
		s.addSecret(cp.OAuth.AccessToken)
		s.withhold(cp.OAuth.RefreshToken)
		s.withhold(cp.OAuth.ClientSecret)
	}
	return s, nil
}

func (s *credentialSource) addSecret(v string) {
	if len(v) < minSecretLen {
		return
	}
	s.secrets = append(s.secrets, encodedForms(v)...)
	// Longest first, so a form containing another is replaced whole.
	slices.SortFunc(s.secrets, func(a, b string) int {
		if len(a) != len(b) {
			return len(b) - len(a)
		}
		return strings.Compare(a, b)
	})
	s.secrets = slices.Compact(s.secrets)
}

func (s *credentialSource) withhold(v string) {
	if v != "" {
		s.withheld[v] = true
	}
	s.addSecret(v)
}

// encodedForms returns v, its URL encodings and the base64 runs that encode
// it wherever it starts in base64-encoded data, such as a Basic
// Authorization header.
func encodedForms(v string) []string {
	forms := []string{v, url.QueryEscape(v), url.PathEscape(v)}
	for _, enc := range []*base64.Encoding{base64.StdEncoding, base64.URLEncoding} {
		for offset := range 3 {
			data := append(make([]byte, offset), v...)
			encoded := enc.EncodeToString(data)
			// Characters of the group holding the offset bytes, and of a
			// trailing partial group, depend on bytes around v.
			start, end := 0, len(data)/3*4
			if offset > 0 {
				start = 4
			}
			if end-start >= 8 {
				forms = append(forms, encoded[start:end])
			}
		}
	}
	return forms
}

// current returns what the connector receives and the access token it
// carries, if any.
func (s *credentialSource) current() (connectorclient.Credentials, string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.file == nil {
		return connectorclient.Credentials{}, ""
	}
	c := s.file.ConnectorCredentials()
	if s.file.OAuth == nil {
		return c, ""
	}
	for k, v := range c.Values {
		if refreshOnlyField[k] || s.withheld[v] {
			delete(c.Values, k)
		}
	}
	return c, s.file.OAuth.AccessToken
}

// refreshOnlyField names credential fields that would let the connector
// refresh tokens itself. The runtime owns refresh, so the connector gets
// only the access token and fields such as a tenant.
var refreshOnlyField = map[string]bool{"refresh_token": true, "client_secret": true}

func (s *credentialSource) refreshable() bool { return s.refresh != nil }

// expiring reports whether the OAuth token expires within refreshMargin.
func (s *credentialSource) expiring() (bool, string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.refresh == nil {
		return false, ""
	}
	return s.file.OAuth.Token().ExpiresWithin(s.now(), refreshMargin), s.file.OAuth.AccessToken
}

// refreshFrom replaces the access token stale with a refreshed one.
// Concurrent callers share one refresh, and a caller whose stale token was
// already replaced returns at once.
func (s *credentialSource) refreshFrom(ctx context.Context, stale string) error {
	if s.refresh == nil {
		return errRefreshUnavailable
	}
	s.mu.Lock()
	if s.file.OAuth.AccessToken != stale {
		s.mu.Unlock()
		return nil
	}
	call := s.inflight
	if call == nil {
		call = &refreshCall{done: make(chan struct{})}
		s.inflight = call
		tok := s.file.OAuth.Token()
		go s.runRefresh(context.WithoutCancel(ctx), call, tok)
	}
	s.mu.Unlock()
	select {
	case <-call.done:
		return call.err
	case <-ctx.Done():
		return ctx.Err()
	}
}

func (s *credentialSource) runRefresh(ctx context.Context, call *refreshCall, tok oauth.Token) {
	ctx, cancel := context.WithTimeout(ctx, refreshTimeout)
	defer cancel()
	fresh, err := s.refresh(ctx, tok)
	s.mu.Lock()
	if err == nil {
		s.file.OAuth.SetToken(fresh)
		s.addSecret(fresh.AccessToken)
		s.withhold(fresh.RefreshToken)
	}
	s.inflight = nil
	s.mu.Unlock()
	call.err = err
	close(call.done)
}

// redact replaces every credential value the sat has held, and its encoded
// forms, with [REDACTED].
func (s *credentialSource) redact(msg string) string {
	s.mu.Lock()
	defer s.mu.Unlock()
	for _, secret := range s.secrets {
		msg = strings.ReplaceAll(msg, secret, "[REDACTED]")
	}
	return msg
}

// refreshErrorCode names a refresh failure without quoting the token
// endpoint's response.
func refreshErrorCode(err error) string {
	var te *oauth.TokenError
	switch {
	case errors.As(err, &te) && te.Code != "":
		return "token_endpoint:" + te.Code
	case errors.As(err, &te):
		return "token_endpoint_status:" + http.StatusText(te.StatusCode)
	case errors.Is(err, errRefreshUnavailable):
		return "not_refreshable"
	case errors.Is(err, context.DeadlineExceeded), errors.Is(err, context.Canceled):
		return "timeout"
	default:
		return "refresh_failed"
	}
}
