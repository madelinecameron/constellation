// Package oauth provides an OAuth 2.0 token holder with refresh-on-expiry.
//
// Most modern provider APIs accept OAuth 2.0 bearer tokens with refresh-on-expiry.
// This package gives adapters a single token holder that:
//
//   - Tracks expiry
//   - Refreshes via the standard refresh_token grant when configured with a token
//     endpoint, or via a caller-supplied callback for non-standard flows
//   - Is goroutine-safe (multiple gRPC workers can share one Client)
//   - Notifies callers when a refresh produces a new token (so they can persist it)
package oauth

import (
	"context"
	"encoding/json"
	"fmt"
	"net/http"
	"net/url"
	"strings"
	"sync"
	"time"

	"github.com/madelinecameron/constellation/sdk/go/src/adapter"
)

// DefaultLeeway is how long before ExpiresAt a token is considered stale.
const DefaultLeeway = 30 * time.Second

// Token is an OAuth 2.0 access token plus optional refresh material.
//
// ExpiresAt is the absolute expiry time. A zero ExpiresAt means unknown / never expires.
type Token struct {
	AccessToken  string
	RefreshToken string
	ExpiresAt    time.Time
	TokenType    string // defaults to "Bearer"
	Scope        string
}

// IsExpired returns true when ExpiresAt is non-zero and within `leeway` of now.
func (t Token) IsExpired(leeway time.Duration) bool {
	if t.ExpiresAt.IsZero() {
		return false
	}
	return time.Now().Add(leeway).After(t.ExpiresAt) || time.Now().Add(leeway).Equal(t.ExpiresAt)
}

// AuthHeader returns the value to set on Authorization. Defaults TokenType to Bearer.
func (t Token) AuthHeader() string {
	tt := t.TokenType
	if tt == "" {
		tt = "Bearer"
	}
	return tt + " " + t.AccessToken
}

// FromCredentials builds a Token from the credentials map an adapter receives.
// Honors either ExpiresAt (RFC3339 string or epoch number) or ExpiresIn (seconds from now).
func FromCredentials(creds map[string]interface{}) Token {
	t := Token{
		AccessToken:  asString(creds["access_token"]),
		RefreshToken: asString(creds["refresh_token"]),
		TokenType:    asString(creds["token_type"]),
		Scope:        asString(creds["scope"]),
	}
	if t.TokenType == "" {
		t.TokenType = "Bearer"
	}
	if v, ok := creds["expires_at"]; ok {
		switch x := v.(type) {
		case float64:
			t.ExpiresAt = time.Unix(int64(x), 0)
		case int64:
			t.ExpiresAt = time.Unix(x, 0)
		case string:
			if parsed, err := time.Parse(time.RFC3339, x); err == nil {
				t.ExpiresAt = parsed
			}
		}
	}
	if t.ExpiresAt.IsZero() {
		if v, ok := creds["expires_in"]; ok {
			switch x := v.(type) {
			case float64:
				t.ExpiresAt = time.Now().Add(time.Duration(x) * time.Second)
			case int64:
				t.ExpiresAt = time.Now().Add(time.Duration(x) * time.Second)
			}
		}
	}
	return t
}

// RefreshFunc is a custom refresh callback for non-standard providers
// (e.g. Revolut JWT assertion, AWS STS).
type RefreshFunc func(ctx context.Context, old Token) (Token, error)

// Client is a goroutine-safe holder of a Token with refresh-on-expiry.
//
// Two refresh modes:
//   - Standard: set TokenEndpoint (and usually ClientID/ClientSecret); the
//     client will POST a refresh_token grant when AccessToken expires.
//   - Custom: set Refresh for providers with non-standard flows.
//
// OnRefresh is called whenever a refresh succeeds so callers can persist the
// new token.
type Client struct {
	TokenEndpoint string
	ClientID      string
	ClientSecret  string
	Refresh       RefreshFunc
	OnRefresh     func(Token)
	HTTPClient    *http.Client
	Leeway        time.Duration

	mu    sync.Mutex
	token Token
}

// NewClient builds a Client. Pass either Refresh (custom) or TokenEndpoint+ClientID+ClientSecret (standard).
func NewClient(token Token) *Client {
	return &Client{
		token:      token,
		HTTPClient: &http.Client{Timeout: 30 * time.Second},
		Leeway:     DefaultLeeway,
	}
}

// Token returns the currently stored token without refreshing.
func (c *Client) Token() Token {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.token
}

// Valid returns a non-expired token, refreshing if necessary. Goroutine-safe.
func (c *Client) Valid(ctx context.Context) (Token, error) {
	if !c.snapshot().IsExpired(c.Leeway) {
		return c.snapshot(), nil
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if !c.token.IsExpired(c.Leeway) {
		return c.token, nil
	}

	newTok, err := c.doRefresh(ctx, c.token)
	if err != nil {
		return Token{}, err
	}
	c.token = newTok
	if c.OnRefresh != nil {
		c.OnRefresh(newTok)
	}
	return c.token, nil
}

// AuthHeader returns the Authorization header value, refreshing if needed.
func (c *Client) AuthHeader(ctx context.Context) (string, error) {
	tok, err := c.Valid(ctx)
	if err != nil {
		return "", err
	}
	return tok.AuthHeader(), nil
}

func (c *Client) snapshot() Token {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.token
}

func (c *Client) doRefresh(ctx context.Context, old Token) (Token, error) {
	if c.Refresh != nil {
		return c.Refresh(ctx, old)
	}
	return c.refreshViaEndpoint(ctx, old)
}

func (c *Client) refreshViaEndpoint(ctx context.Context, old Token) (Token, error) {
	if c.TokenEndpoint == "" {
		return Token{}, &adapter.ExecutionError{
			Code:    adapter.ErrInvalidToken,
			Message: "token expired and no refresh endpoint configured",
		}
	}
	if old.RefreshToken == "" {
		return Token{}, &adapter.ExecutionError{
			Code:    adapter.ErrInvalidToken,
			Message: "token expired and no refresh_token available",
		}
	}

	form := url.Values{
		"grant_type":    {"refresh_token"},
		"refresh_token": {old.RefreshToken},
	}
	if c.ClientID != "" {
		form.Set("client_id", c.ClientID)
	}
	if c.ClientSecret != "" {
		form.Set("client_secret", c.ClientSecret)
	}

	req, err := http.NewRequestWithContext(ctx, http.MethodPost, c.TokenEndpoint, strings.NewReader(form.Encode()))
	if err != nil {
		return Token{}, &adapter.ExecutionError{Code: adapter.ErrUpstream, Message: err.Error()}
	}
	req.Header.Set("Content-Type", "application/x-www-form-urlencoded")

	hc := c.HTTPClient
	if hc == nil {
		hc = &http.Client{Timeout: 30 * time.Second}
	}
	resp, err := hc.Do(req)
	if err != nil {
		return Token{}, &adapter.ExecutionError{
			Code:      adapter.ErrUpstream,
			Message:   "token endpoint network error: " + err.Error(),
			Retryable: true,
		}
	}
	defer resp.Body.Close()

	body := struct {
		AccessToken  string `json:"access_token"`
		RefreshToken string `json:"refresh_token"`
		ExpiresIn    int    `json:"expires_in"`
		TokenType    string `json:"token_type"`
		Scope        string `json:"scope"`
	}{}

	if resp.StatusCode == http.StatusBadRequest || resp.StatusCode == http.StatusUnauthorized {
		return Token{}, &adapter.ExecutionError{
			Code:    adapter.ErrInvalidToken,
			Message: fmt.Sprintf("refresh failed (%d)", resp.StatusCode),
		}
	}
	if resp.StatusCode >= 500 {
		return Token{}, &adapter.ExecutionError{
			Code:      adapter.ErrUpstream,
			Message:   fmt.Sprintf("token endpoint returned %d", resp.StatusCode),
			Retryable: true,
		}
	}
	if resp.StatusCode != 200 {
		return Token{}, &adapter.ExecutionError{
			Code:    adapter.ErrUpstream,
			Message: fmt.Sprintf("token endpoint returned %d", resp.StatusCode),
		}
	}
	if err := json.NewDecoder(resp.Body).Decode(&body); err != nil {
		return Token{}, &adapter.ExecutionError{Code: adapter.ErrUpstream, Message: "decode token: " + err.Error()}
	}
	if body.AccessToken == "" {
		return Token{}, &adapter.ExecutionError{Code: adapter.ErrUpstream, Message: "token endpoint returned empty access_token"}
	}

	newTok := Token{
		AccessToken:  body.AccessToken,
		RefreshToken: body.RefreshToken,
		TokenType:    body.TokenType,
		Scope:        body.Scope,
	}
	if newTok.RefreshToken == "" {
		newTok.RefreshToken = old.RefreshToken // not all providers rotate
	}
	if newTok.TokenType == "" {
		newTok.TokenType = old.TokenType
	}
	if newTok.Scope == "" {
		newTok.Scope = old.Scope
	}
	if body.ExpiresIn > 0 {
		newTok.ExpiresAt = time.Now().Add(time.Duration(body.ExpiresIn) * time.Second)
	}
	return newTok, nil
}

func asString(v interface{}) string {
	if s, ok := v.(string); ok {
		return s
	}
	return ""
}
