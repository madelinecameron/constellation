package oauth

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"time"
)

const maxResponseBytes = 1 << 20

// maxExpiresIn caps a token's lifetime so a bogus expires_in cannot
// overflow the expiry.
const maxExpiresIn = 365 * 24 * time.Hour

// Token is an OAuth access token and what is needed to refresh it.
type Token struct {
	AccessToken  string    `json:"access_token"`
	RefreshToken string    `json:"refresh_token,omitempty"`
	TokenType    string    `json:"token_type,omitempty"`
	Expiry       time.Time `json:"expiry,omitzero"`
	Scopes       []string  `json:"scopes,omitempty"`
}

// Expired reports whether the token has expired at t. A token without an
// expiry never expires.
func (t Token) Expired(at time.Time) bool {
	return !t.Expiry.IsZero() && !at.Before(t.Expiry)
}

// ExpiresWithin reports whether the token has expired by at+d. Refreshing
// when it returns true for a margin of a minute or so leaves room for clock
// skew and request latency. A token without an expiry never expires.
func (t Token) ExpiresWithin(at time.Time, d time.Duration) bool {
	return t.Expired(at.Add(d))
}

// Config is a provider plus the client and request settings for one
// authorization.
type Config struct {
	Provider     Provider
	ClientID     string
	ClientSecret string
	Scopes       []string
	// Vars fills the provider's URL placeholders.
	Vars map[string]string
	// HTTPClient defaults to a client with a 30 second timeout. Redirects
	// are never followed, since they would resend the client secret and
	// grant to another URL.
	HTTPClient *http.Client
}

// TokenError is an error response from a token endpoint.
type TokenError struct {
	StatusCode  int
	Code        string
	Description string
}

func (e *TokenError) Error() string {
	msg := fmt.Sprintf("token endpoint returned %d", e.StatusCode)
	if e.Code != "" {
		msg += ": " + e.Code
	}
	if e.Description != "" {
		msg += ": " + e.Description
	}
	return msg
}

var defaultHTTPClient = &http.Client{Timeout: 30 * time.Second}

func (c Config) httpClient() *http.Client {
	client := *defaultHTTPClient
	if c.HTTPClient != nil {
		client = *c.HTTPClient
	}
	client.CheckRedirect = func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
	return &client
}

// AuthCodeURL builds the authorize URL. A non-empty verifier adds an S256
// PKCE challenge.
func (c Config) AuthCodeURL(redirectURI, state, verifier string) (string, error) {
	authorizeURL, err := c.Provider.resolveURL(c.Provider.AuthorizeURL, c.Vars)
	if err != nil {
		return "", fmt.Errorf("authorize URL: %w", err)
	}
	q := url.Values{
		"client_id":     {c.ClientID},
		"redirect_uri":  {redirectURI},
		"response_type": {"code"},
		"state":         {state},
	}
	if scope := joinScopes(c.Provider.scopes(c.Scopes), c.Provider.separator()); scope != "" {
		q.Set("scope", scope)
	}
	if verifier != "" {
		q.Set("code_challenge", challengeS256(verifier))
		q.Set("code_challenge_method", "S256")
	}
	for k, v := range c.Provider.AuthParams {
		q.Set(k, v)
	}
	sep := "?"
	if strings.Contains(authorizeURL, "?") {
		sep = "&"
	}
	return authorizeURL + sep + q.Encode(), nil
}

// Exchange trades an authorization code for a token.
func (c Config) Exchange(ctx context.Context, code, redirectURI, verifier string) (Token, error) {
	form := url.Values{
		"grant_type":   {"authorization_code"},
		"code":         {code},
		"redirect_uri": {redirectURI},
	}
	if verifier != "" {
		form.Set("code_verifier", verifier)
	}
	return c.postToken(ctx, form, Token{Scopes: c.Provider.scopes(c.Scopes)})
}

// Refresh exchanges tok's refresh token for a new token. The refresh token
// and scopes carry over when the provider does not return new ones.
func (c Config) Refresh(ctx context.Context, tok Token) (Token, error) {
	if c.Provider.NoRefresh {
		return Token{}, fmt.Errorf("provider %s does not support token refresh", c.Provider.ID)
	}
	if tok.RefreshToken == "" {
		return Token{}, fmt.Errorf("no refresh token")
	}
	form := url.Values{
		"grant_type":    {"refresh_token"},
		"refresh_token": {tok.RefreshToken},
	}
	return c.postToken(ctx, form, tok)
}

func (c Config) postToken(ctx context.Context, form url.Values, prev Token) (Token, error) {
	tokenURL, err := c.Provider.resolveURL(c.Provider.TokenURL, c.Vars)
	if err != nil {
		return Token{}, fmt.Errorf("token URL: %w", err)
	}
	basic := c.Provider.AuthStyle == AuthStyleInHeader && c.ClientSecret != ""
	if !basic {
		form.Set("client_id", c.ClientID)
		if c.ClientSecret != "" {
			form.Set("client_secret", c.ClientSecret)
		}
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, tokenURL, strings.NewReader(form.Encode()))
	if err != nil {
		return Token{}, err
	}
	req.Header.Set("Content-Type", "application/x-www-form-urlencoded")
	req.Header.Set("Accept", "application/json")
	if basic {
		req.SetBasicAuth(url.QueryEscape(c.ClientID), url.QueryEscape(c.ClientSecret))
	}
	resp, err := c.httpClient().Do(req)
	if err != nil {
		return Token{}, fmt.Errorf("token request: %w", err)
	}
	defer func() { _ = resp.Body.Close() }()
	body, err := io.ReadAll(io.LimitReader(resp.Body, maxResponseBytes))
	if err != nil {
		return Token{}, fmt.Errorf("reading token response: %w", err)
	}
	return parseToken(resp.StatusCode, body, prev, time.Now())
}

type tokenResponse struct {
	AccessToken      string          `json:"access_token"`
	RefreshToken     string          `json:"refresh_token"`
	TokenType        string          `json:"token_type"`
	ExpiresIn        json.RawMessage `json:"expires_in"`
	Scope            string          `json:"scope"`
	Error            string          `json:"error"`
	ErrorDescription string          `json:"error_description"`
	OK               *bool           `json:"ok"`
}

// parseToken reads a token endpoint response. Some providers answer errors
// with 200: GitHub with an error field, Slack with ok=false.
func parseToken(status int, body []byte, prev Token, now time.Time) (Token, error) {
	var r tokenResponse
	jsonErr := json.Unmarshal(body, &r)
	if status != http.StatusOK || r.Error != "" || (r.OK != nil && !*r.OK) {
		e := &TokenError{StatusCode: status, Code: r.Error, Description: r.ErrorDescription}
		if jsonErr != nil {
			e.Description = string(bytes.TrimSpace(body[:min(len(body), 200)]))
		}
		return Token{}, e
	}
	if jsonErr != nil {
		return Token{}, fmt.Errorf("parsing token response: %w", jsonErr)
	}
	if r.AccessToken == "" {
		return Token{}, fmt.Errorf("token response has no access_token")
	}
	tok := Token{
		AccessToken:  r.AccessToken,
		RefreshToken: r.RefreshToken,
		TokenType:    r.TokenType,
		Scopes:       splitScopes(r.Scope),
	}
	if tok.RefreshToken == "" {
		tok.RefreshToken = prev.RefreshToken
	}
	if tok.TokenType == "" {
		tok.TokenType = "Bearer"
	}
	if len(tok.Scopes) == 0 {
		tok.Scopes = prev.Scopes
	}
	if secs, err := strconv.ParseFloat(strings.Trim(string(r.ExpiresIn), `"`), 64); err == nil && secs > 0 {
		lifetime := maxExpiresIn
		if secs < maxExpiresIn.Seconds() {
			lifetime = time.Duration(secs * float64(time.Second))
		}
		tok.Expiry = now.Add(lifetime)
	}
	return tok, nil
}

// joinScopes drops empty scopes; some connectors declare them and some
// authorize endpoints reject a bare scope= parameter.
func joinScopes(scopes []string, sep string) string {
	var kept []string
	for _, s := range scopes {
		if s = strings.TrimSpace(s); s != "" {
			kept = append(kept, s)
		}
	}
	return strings.Join(kept, sep)
}

func splitScopes(s string) []string {
	return strings.FieldsFunc(s, func(r rune) bool { return r == ' ' || r == ',' })
}
