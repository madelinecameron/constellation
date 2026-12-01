package oauth_test

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"sync"
	"testing"
	"time"

	"github.com/madelinecameron/constellation/sdk/go/src/adapter"
	"github.com/madelinecameron/constellation/sdk/go/src/oauth"
)

func TestTokenIsExpired(t *testing.T) {
	zero := oauth.Token{}
	if zero.IsExpired(0) {
		t.Fatal("zero ExpiresAt should not be expired")
	}
	soon := oauth.Token{ExpiresAt: time.Now().Add(10 * time.Second)}
	if !soon.IsExpired(30 * time.Second) {
		t.Fatal("expected expired within leeway")
	}
	far := oauth.Token{ExpiresAt: time.Now().Add(2 * time.Hour)}
	if far.IsExpired(30 * time.Second) {
		t.Fatal("expected not expired")
	}
}

func TestTokenAuthHeader(t *testing.T) {
	tok := oauth.Token{AccessToken: "abc"}
	if got := tok.AuthHeader(); got != "Bearer abc" {
		t.Fatalf("default token type: %q", got)
	}
	tok.TokenType = "MAC"
	if got := tok.AuthHeader(); got != "MAC abc" {
		t.Fatalf("custom token type: %q", got)
	}
}

func TestFromCredentials(t *testing.T) {
	tok := oauth.FromCredentials(map[string]interface{}{
		"access_token":  "x",
		"refresh_token": "r",
		"expires_in":    float64(60),
	})
	if tok.AccessToken != "x" || tok.RefreshToken != "r" {
		t.Fatalf("tokens: %+v", tok)
	}
	if tok.ExpiresAt.Before(time.Now()) || tok.ExpiresAt.After(time.Now().Add(2*time.Minute)) {
		t.Fatalf("expires_at out of range: %v", tok.ExpiresAt)
	}
	if tok.TokenType != "Bearer" {
		t.Fatalf("default token type: %q", tok.TokenType)
	}
}

func TestValidReturnsCurrentWhenFresh(t *testing.T) {
	c := oauth.NewClient(oauth.Token{
		AccessToken: "fresh",
		ExpiresAt:   time.Now().Add(10 * time.Minute),
	})
	tok, err := c.Valid(context.Background())
	if err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	if tok.AccessToken != "fresh" {
		t.Fatalf("tok = %+v", tok)
	}
}

func TestValidCallsRefreshFnWhenExpired(t *testing.T) {
	old := oauth.Token{AccessToken: "old", ExpiresAt: time.Now().Add(-time.Second)}
	c := oauth.NewClient(old)
	c.Refresh = func(_ context.Context, _ oauth.Token) (oauth.Token, error) {
		return oauth.Token{AccessToken: "new", ExpiresAt: time.Now().Add(time.Hour)}, nil
	}
	tok, err := c.Valid(context.Background())
	if err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	if tok.AccessToken != "new" {
		t.Fatalf("tok = %+v", tok)
	}
}

func TestOnRefreshCalled(t *testing.T) {
	old := oauth.Token{AccessToken: "old", ExpiresAt: time.Now().Add(-time.Second)}
	c := oauth.NewClient(old)
	new := oauth.Token{AccessToken: "new", ExpiresAt: time.Now().Add(time.Hour)}
	c.Refresh = func(_ context.Context, _ oauth.Token) (oauth.Token, error) { return new, nil }

	var observed oauth.Token
	c.OnRefresh = func(t oauth.Token) { observed = t }

	if _, err := c.Valid(context.Background()); err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	if observed.AccessToken != "new" {
		t.Fatalf("observed = %+v", observed)
	}
}

func TestConcurrentRefreshOnce(t *testing.T) {
	old := oauth.Token{AccessToken: "old", ExpiresAt: time.Now().Add(-time.Second)}
	c := oauth.NewClient(old)
	var refreshCalls int
	var mu sync.Mutex
	c.Refresh = func(_ context.Context, _ oauth.Token) (oauth.Token, error) {
		mu.Lock()
		refreshCalls++
		mu.Unlock()
		time.Sleep(20 * time.Millisecond)
		return oauth.Token{AccessToken: "new", ExpiresAt: time.Now().Add(time.Hour)}, nil
	}

	var wg sync.WaitGroup
	for i := 0; i < 10; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			c.Valid(context.Background())
		}()
	}
	wg.Wait()
	if refreshCalls != 1 {
		t.Fatalf("expected 1 refresh, got %d", refreshCalls)
	}
}

func TestRefreshViaEndpoint(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		_ = r.ParseForm()
		if r.Form.Get("grant_type") != "refresh_token" || r.Form.Get("refresh_token") != "r" {
			http.Error(w, "bad form", 400)
			return
		}
		json.NewEncoder(w).Encode(map[string]interface{}{
			"access_token": "new",
			"expires_in":   3600,
			"token_type":   "Bearer",
		})
	}))
	defer server.Close()

	c := oauth.NewClient(oauth.Token{
		AccessToken:  "old",
		RefreshToken: "r",
		ExpiresAt:    time.Now().Add(-time.Second),
	})
	c.TokenEndpoint = server.URL

	tok, err := c.Valid(context.Background())
	if err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	if tok.AccessToken != "new" {
		t.Fatalf("tok = %+v", tok)
	}
	if tok.RefreshToken != "r" {
		t.Fatalf("expected refresh_token preserved, got %q", tok.RefreshToken)
	}
}

func TestRefreshEndpoint400IsInvalidToken(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		http.Error(w, "bad refresh", 400)
	}))
	defer server.Close()
	c := oauth.NewClient(oauth.Token{AccessToken: "old", RefreshToken: "r", ExpiresAt: time.Now().Add(-time.Second)})
	c.TokenEndpoint = server.URL
	_, err := c.Valid(context.Background())
	var execErr *adapter.ExecutionError
	if !errors.As(err, &execErr) || execErr.Code != adapter.ErrInvalidToken {
		t.Fatalf("got %v", err)
	}
}

func TestRefreshEndpoint500IsRetryableUpstream(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		http.Error(w, "down", 503)
	}))
	defer server.Close()
	c := oauth.NewClient(oauth.Token{AccessToken: "old", RefreshToken: "r", ExpiresAt: time.Now().Add(-time.Second)})
	c.TokenEndpoint = server.URL
	_, err := c.Valid(context.Background())
	var execErr *adapter.ExecutionError
	if !errors.As(err, &execErr) {
		t.Fatalf("got %v", err)
	}
	if execErr.Code != adapter.ErrUpstream || !execErr.Retryable {
		t.Fatalf("execErr = %+v", execErr)
	}
}

func TestNoRefreshTokenIsInvalid(t *testing.T) {
	c := oauth.NewClient(oauth.Token{AccessToken: "old", ExpiresAt: time.Now().Add(-time.Second)})
	c.TokenEndpoint = "https://example.com/token"
	_, err := c.Valid(context.Background())
	var execErr *adapter.ExecutionError
	if !errors.As(err, &execErr) || execErr.Code != adapter.ErrInvalidToken {
		t.Fatalf("got %v", err)
	}
}

func TestNoEndpointIsInvalid(t *testing.T) {
	c := oauth.NewClient(oauth.Token{AccessToken: "old", RefreshToken: "r", ExpiresAt: time.Now().Add(-time.Second)})
	_, err := c.Valid(context.Background())
	var execErr *adapter.ExecutionError
	if !errors.As(err, &execErr) || execErr.Code != adapter.ErrInvalidToken {
		t.Fatalf("got %v", err)
	}
}
