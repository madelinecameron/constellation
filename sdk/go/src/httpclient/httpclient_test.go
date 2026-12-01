package httpclient_test

import (
	"context"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"github.com/madelinecameron/constellation/sdk/go/src/adapter"
	"github.com/madelinecameron/constellation/sdk/go/src/httpclient"
)

func newClient(server *httptest.Server) *httpclient.Client {
	c := httpclient.New(httpclient.Options{
		BaseURL:     server.URL,
		MaxRetries:  3,
		BackoffBase: 1, // 1ns to make retry tests fast
		BackoffMax:  10 * time.Millisecond,
	})
	c.Sleep = func(d time.Duration) {} // disable real sleeping
	return c
}

func TestSuccess(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(200)
		fmt.Fprint(w, `{"ok":true}`)
	}))
	defer server.Close()

	c := newClient(server)
	resp, err := c.Get(context.Background(), "/x", nil, nil)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	defer resp.Body.Close()

	body, _ := io.ReadAll(resp.Body)
	if string(body) != `{"ok":true}` {
		t.Fatalf("body = %s", body)
	}
}

func TestErrorMapping(t *testing.T) {
	cases := []struct {
		status int
		want   adapter.ErrorCode
	}{
		{401, adapter.ErrInvalidToken},
		{403, adapter.ErrInvalidToken},
		{404, adapter.ErrNotFound},
		{400, adapter.ErrBadRequest},
		{422, adapter.ErrBadRequest},
	}
	for _, tc := range cases {
		t.Run(fmt.Sprint(tc.status), func(t *testing.T) {
			server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				w.WriteHeader(tc.status)
			}))
			defer server.Close()
			c := newClient(server)
			c.MaxRetries = 0
			_, err := c.Get(context.Background(), "/x", nil, nil)
			var execErr *adapter.ExecutionError
			if !errors.As(err, &execErr) {
				t.Fatalf("expected ExecutionError, got %v", err)
			}
			if execErr.Code != tc.want {
				t.Fatalf("status %d: got code %s, want %s", tc.status, execErr.Code, tc.want)
			}
		})
	}
}

func TestRateLimitedAfterRetries(t *testing.T) {
	var calls int32
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		atomic.AddInt32(&calls, 1)
		w.WriteHeader(429)
	}))
	defer server.Close()
	c := newClient(server)
	_, err := c.Get(context.Background(), "/x", nil, nil)
	var execErr *adapter.ExecutionError
	if !errors.As(err, &execErr) {
		t.Fatalf("expected ExecutionError, got %v", err)
	}
	if execErr.Code != adapter.ErrRateLimited {
		t.Fatalf("got %s want RATE_LIMITED", execErr.Code)
	}
	if !execErr.Retryable {
		t.Fatal("expected Retryable=true")
	}
	if got := atomic.LoadInt32(&calls); got != 4 {
		t.Fatalf("expected 4 calls (1 + 3 retries), got %d", got)
	}
}

func Test5xxRetriesThenRecovers(t *testing.T) {
	var calls int32
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		n := atomic.AddInt32(&calls, 1)
		if n < 3 {
			w.WriteHeader(503)
			return
		}
		w.WriteHeader(200)
		fmt.Fprint(w, `{"ok":1}`)
	}))
	defer server.Close()
	c := newClient(server)
	resp, err := c.Get(context.Background(), "/x", nil, nil)
	if err != nil {
		t.Fatalf("expected eventual success, got %v", err)
	}
	defer resp.Body.Close()
	if atomic.LoadInt32(&calls) != 3 {
		t.Fatalf("expected 3 calls, got %d", calls)
	}
}

func TestRetryAfterHonored(t *testing.T) {
	var calls int32
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		n := atomic.AddInt32(&calls, 1)
		if n == 1 {
			w.Header().Set("Retry-After", "2")
			w.WriteHeader(429)
			return
		}
		w.WriteHeader(200)
	}))
	defer server.Close()
	c := newClient(server)
	c.BackoffMax = 5 * time.Second // allow Retry-After=2 through

	var slept []time.Duration
	c.Sleep = func(d time.Duration) { slept = append(slept, d) }

	_, err := c.Get(context.Background(), "/x", nil, nil)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if len(slept) != 1 || slept[0] != 2*time.Second {
		t.Fatalf("expected 1x 2s sleep, got %v", slept)
	}
}

func TestRetryAfterCapsAtBackoffMax(t *testing.T) {
	var calls int32
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		n := atomic.AddInt32(&calls, 1)
		if n == 1 {
			w.Header().Set("Retry-After", "9999")
			w.WriteHeader(429)
			return
		}
		w.WriteHeader(200)
	}))
	defer server.Close()
	c := newClient(server)
	c.BackoffMax = 5 * time.Second

	var slept []time.Duration
	c.Sleep = func(d time.Duration) { slept = append(slept, d) }
	_, err := c.Get(context.Background(), "/x", nil, nil)
	if err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	if len(slept) != 1 || slept[0] != 5*time.Second {
		t.Fatalf("expected 1x 5s capped sleep, got %v", slept)
	}
}

func TestNetworkErrorRetried(t *testing.T) {
	c := httpclient.New(httpclient.Options{
		BaseURL:     "http://127.0.0.1:1", // unreachable
		MaxRetries:  2,
		BackoffBase: 1,
		BackoffMax:  1,
		Timeout:     50 * time.Millisecond,
	})
	c.Sleep = func(d time.Duration) {}
	_, err := c.Get(context.Background(), "/x", nil, nil)
	var execErr *adapter.ExecutionError
	if !errors.As(err, &execErr) {
		t.Fatalf("expected ExecutionError, got %v", err)
	}
	if execErr.Code != adapter.ErrUpstream || !execErr.Retryable {
		t.Fatalf("got %s retryable=%v", execErr.Code, execErr.Retryable)
	}
}

func TestPostRetriesWithBody(t *testing.T) {
	var calls int32
	var bodies []string
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		b, _ := io.ReadAll(r.Body)
		bodies = append(bodies, string(b))
		n := atomic.AddInt32(&calls, 1)
		if n < 2 {
			w.WriteHeader(503)
			return
		}
		w.WriteHeader(200)
	}))
	defer server.Close()
	c := newClient(server)
	resp, err := c.Post(context.Background(), "/x", []byte(`{"x":1}`), http.Header{"Content-Type": {"application/json"}})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	resp.Body.Close()
	if len(bodies) != 2 {
		t.Fatalf("expected 2 calls, got %d (%v)", len(bodies), bodies)
	}
	for i, b := range bodies {
		if b != `{"x":1}` {
			t.Fatalf("call %d body = %q", i, b)
		}
	}
}

func TestDefaultHeadersMerged(t *testing.T) {
	var seen http.Header
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		seen = r.Header
		w.WriteHeader(200)
	}))
	defer server.Close()
	c := newClient(server)
	c.DefaultHeaders = http.Header{"X-Default": {"a"}}
	resp, err := c.Get(context.Background(), "/x", nil, http.Header{"X-Override": {"b"}})
	if err != nil {
		t.Fatalf("unexpected: %v", err)
	}
	resp.Body.Close()
	if seen.Get("X-Default") != "a" || seen.Get("X-Override") != "b" {
		t.Fatalf("headers = %v", seen)
	}
}

func TestContextCanceledNotRetried(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		time.Sleep(50 * time.Millisecond)
	}))
	defer server.Close()
	c := newClient(server)
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	_, err := c.Get(ctx, "/x", nil, nil)
	if err == nil {
		t.Fatal("expected error from cancelled context")
	}
	// Should be ExecutionError but cancellation isn't retried; total calls would be 1.
	if !strings.Contains(err.Error(), "context") && !strings.Contains(err.Error(), "canceled") {
		t.Fatalf("expected context error, got %v", err)
	}
}

func TestResolveURL(t *testing.T) {
	c := httpclient.New(httpclient.Options{BaseURL: "https://api.example.com"})
	if got := c.ResolveURL("/x"); got != "https://api.example.com/x" {
		t.Fatalf("relative = %q", got)
	}
	if got := c.ResolveURL("https://other.com/y"); got != "https://other.com/y" {
		t.Fatalf("absolute = %q", got)
	}
}
