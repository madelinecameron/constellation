package satruntime

import (
	"context"
	"encoding/base64"
	"errors"
	"fmt"
	"net/http"
	"net/url"
	"slices"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/madelinecameron/constellation/internal/connectorclient"
	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/oauth"
)

const (
	// refreshMargin is how long before expiry a token is refreshed.
	refreshMargin  = time.Minute
	refreshTimeout = 30 * time.Second
	// After a failed refresh no other is tried for refreshBackoffMin,
	// doubling with each further failure up to refreshBackoffMax.
	refreshBackoffMin = 5 * time.Second
	refreshBackoffMax = 5 * time.Minute
	// minSecretLen keeps short, likely non-secret credential fields such as
	// a region code from being redacted out of every message.
	minSecretLen = 6
)

var errRefreshUnavailable = errors.New("credentials cannot be refreshed")

// backoffError is a refresh not tried because the last one failed.
type backoffError struct{ wait time.Duration }

func (e *backoffError) Error() string {
	return fmt.Sprintf("token refresh is backing off after a failure; retry in %s", e.wait)
}

type refreshFunc func(ctx context.Context, tok oauth.Token) (oauth.Token, error)

// credentialSource holds the sat's credentials in memory. The mounted
// credentials file is read-only, so refreshed OAuth tokens live only here.
type credentialSource struct {
	now     func() time.Time
	refresh refreshFunc

	mu       sync.Mutex
	file     *credentials.File
	inflight *refreshCall
	failures int
	retryAt  time.Time
	// secrets are the forms of every credential value held, as they may
	// appear in connector messages.
	secrets []string
	// redactor replaces every form in secrets; redact reads it without
	// taking mu, so scrubbing a long message holds up no other call.
	redactor atomic.Pointer[strings.Replacer]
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
	pairs := make([]string, 0, 2*len(s.secrets))
	for _, secret := range s.secrets {
		pairs = append(pairs, secret, "[REDACTED]")
	}
	s.redactor.Store(strings.NewReplacer(pairs...))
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

// expiring reports whether the OAuth token expires within refreshMargin
// and may be refreshed now.
func (s *credentialSource) expiring() (bool, string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.refresh == nil || s.now().Before(s.retryAt) {
		return false, ""
	}
	return s.file.OAuth.Token().ExpiresWithin(s.now(), refreshMargin), s.file.OAuth.AccessToken
}

// refreshFrom replaces the access token stale with a refreshed one.
// Concurrent callers share one refresh, and a caller whose stale token was
// already replaced returns at once. Within the backoff after a failed
// refresh it returns a *backoffError without trying.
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
		if now := s.now(); now.Before(s.retryAt) {
			s.mu.Unlock()
			return &backoffError{wait: s.retryAt.Sub(now).Round(time.Second)}
		}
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
		s.failures, s.retryAt = 0, time.Time{}
	} else {
		s.failures++
		s.retryAt = s.now().Add(refreshBackoff(s.failures))
	}
	s.inflight = nil
	s.mu.Unlock()
	call.err = err
	close(call.done)
}

func refreshBackoff(failures int) time.Duration {
	d := refreshBackoffMin
	for i := 1; i < failures && d < refreshBackoffMax; i++ {
		d *= 2
	}
	return min(d, refreshBackoffMax)
}

// redact replaces every credential value the sat has held, and its encoded
// forms, with [REDACTED].
func (s *credentialSource) redact(msg string) string {
	r := s.redactor.Load()
	if r == nil {
		return msg
	}
	return r.Replace(msg)
}

// refreshErrorCode names a refresh failure without quoting the token
// endpoint's response.
func refreshErrorCode(err error) string {
	var te *oauth.TokenError
	var be *backoffError
	switch {
	case errors.As(err, &be):
		return "backoff"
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
