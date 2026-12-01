// Package httpclient wraps net/http with structured ExecutionError mapping,
// Retry-After honoring, and exponential backoff. Adapters should use this
// instead of hand-rolling retry/error logic.
package httpclient

import (
	"context"
	"errors"
	"fmt"
	"io"
	"math/rand"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"time"

	"github.com/madelinecameron/constellation/sdk/go/src/adapter"
)

// Defaults applied when zero values are passed to New.
const (
	DefaultTimeout     = 30 * time.Second
	DefaultMaxRetries  = 3
	DefaultBackoffBase = 500 * time.Millisecond
	DefaultBackoffMax  = 30 * time.Second
)

// Client is a thin wrapper around http.Client that:
//
//   - Maps response status codes to *adapter.ExecutionError:
//     401/403 -> ErrInvalidToken, 404 -> ErrNotFound, 429 -> ErrRateLimited
//     (retryable), other 4xx -> ErrBadRequest, 5xx -> ErrUpstream (retryable),
//     network errors -> ErrUpstream (retryable).
//   - Retries 429 and 5xx up to MaxRetries times. Honors Retry-After when
//     present; otherwise uses exponential backoff with jitter, capped by
//     BackoffMax.
type Client struct {
	BaseURL        string
	HTTPClient     *http.Client
	MaxRetries     int
	BackoffBase    time.Duration
	BackoffMax     time.Duration
	DefaultHeaders http.Header
	// Sleep is overridable so tests can run instantly.
	Sleep func(time.Duration)
	// Now is overridable for deterministic testing.
	Now func() time.Time
}

// Options configure New.
type Options struct {
	BaseURL        string
	HTTPClient     *http.Client
	Timeout        time.Duration
	MaxRetries     int
	BackoffBase    time.Duration
	BackoffMax     time.Duration
	DefaultHeaders http.Header
}

// New returns a Client with sensible defaults. Pass empty Options for all defaults.
func New(opts Options) *Client {
	hc := opts.HTTPClient
	if hc == nil {
		timeout := opts.Timeout
		if timeout == 0 {
			timeout = DefaultTimeout
		}
		hc = &http.Client{Timeout: timeout}
	}
	maxRetries := opts.MaxRetries
	if maxRetries == 0 {
		maxRetries = DefaultMaxRetries
	}
	bb := opts.BackoffBase
	if bb == 0 {
		bb = DefaultBackoffBase
	}
	bm := opts.BackoffMax
	if bm == 0 {
		bm = DefaultBackoffMax
	}
	return &Client{
		BaseURL:        strings.TrimRight(opts.BaseURL, "/"),
		HTTPClient:     hc,
		MaxRetries:     maxRetries,
		BackoffBase:    bb,
		BackoffMax:     bm,
		DefaultHeaders: opts.DefaultHeaders,
		Sleep:          time.Sleep,
		Now:            time.Now,
	}
}

// Do executes req, retries transient errors, and returns either a response
// (which the caller must Close) or an *adapter.ExecutionError describing the
// failure.
func (c *Client) Do(req *http.Request) (*http.Response, error) {
	c.applyDefaultHeaders(req)

	var lastResp *http.Response
	for attempt := 0; attempt <= c.MaxRetries; attempt++ {
		// http.Request.Body can only be read once, so we rely on
		// http.Request.GetBody for retries.
		if attempt > 0 && req.GetBody != nil {
			body, err := req.GetBody()
			if err != nil {
				return nil, &adapter.ExecutionError{
					Code:      adapter.ErrUpstream,
					Message:   fmt.Sprintf("rewind request body: %v", err),
					Retryable: false,
				}
			}
			req.Body = body
		}

		resp, err := c.HTTPClient.Do(req)
		if err != nil {
			if attempt < c.MaxRetries && isRetryableNetErr(err) {
				c.sleep(c.backoffDelay(attempt))
				continue
			}
			return nil, &adapter.ExecutionError{
				Code:      adapter.ErrUpstream,
				Message:   fmt.Sprintf("network error: %v", err),
				Retryable: true,
			}
		}

		if shouldRetry(resp.StatusCode) && attempt < c.MaxRetries {
			delay := c.delayForResponse(resp, attempt)
			drainAndClose(resp)
			c.sleep(delay)
			continue
		}
		lastResp = resp
		break
	}

	if execErr := classifyResponse(lastResp); execErr != nil {
		drainAndClose(lastResp)
		return nil, execErr
	}
	return lastResp, nil
}

// Get is a convenience for a JSON GET. Returns the response (caller must close)
// or an *adapter.ExecutionError.
func (c *Client) Get(ctx context.Context, path string, query url.Values, headers http.Header) (*http.Response, error) {
	return c.request(ctx, http.MethodGet, path, query, nil, headers)
}

// Post sends a request with the given body (already-marshaled bytes; content
// type is the caller's responsibility via headers).
func (c *Client) Post(ctx context.Context, path string, body []byte, headers http.Header) (*http.Response, error) {
	return c.request(ctx, http.MethodPost, path, nil, body, headers)
}

// Put sends a PUT.
func (c *Client) Put(ctx context.Context, path string, body []byte, headers http.Header) (*http.Response, error) {
	return c.request(ctx, http.MethodPut, path, nil, body, headers)
}

// Patch sends a PATCH.
func (c *Client) Patch(ctx context.Context, path string, body []byte, headers http.Header) (*http.Response, error) {
	return c.request(ctx, http.MethodPatch, path, nil, body, headers)
}

// Delete sends a DELETE.
func (c *Client) Delete(ctx context.Context, path string, headers http.Header) (*http.Response, error) {
	return c.request(ctx, http.MethodDelete, path, nil, nil, headers)
}

// ResolveURL returns path joined with BaseURL unless path is already absolute.
func (c *Client) ResolveURL(path string) string {
	if strings.HasPrefix(path, "http://") || strings.HasPrefix(path, "https://") {
		return path
	}
	return c.BaseURL + path
}

func (c *Client) request(ctx context.Context, method, path string, query url.Values, body []byte, headers http.Header) (*http.Response, error) {
	urlStr := c.ResolveURL(path)
	if len(query) > 0 {
		sep := "?"
		if strings.Contains(urlStr, "?") {
			sep = "&"
		}
		urlStr = urlStr + sep + query.Encode()
	}

	var bodyReader io.Reader
	if body != nil {
		bodyReader = strings.NewReader(string(body))
	}
	req, err := http.NewRequestWithContext(ctx, method, urlStr, bodyReader)
	if err != nil {
		return nil, &adapter.ExecutionError{
			Code:    adapter.ErrBadRequest,
			Message: fmt.Sprintf("build request: %v", err),
		}
	}
	if body != nil {
		// Enable retry by letting net/http rewind the body on each attempt.
		raw := body
		req.GetBody = func() (io.ReadCloser, error) {
			return io.NopCloser(strings.NewReader(string(raw))), nil
		}
	}
	for k, vs := range headers {
		for _, v := range vs {
			req.Header.Add(k, v)
		}
	}
	return c.Do(req)
}

func (c *Client) applyDefaultHeaders(req *http.Request) {
	if c.DefaultHeaders == nil {
		return
	}
	for k, vs := range c.DefaultHeaders {
		if req.Header.Get(k) != "" {
			continue
		}
		for _, v := range vs {
			req.Header.Add(k, v)
		}
	}
}

func (c *Client) sleep(d time.Duration) {
	if d <= 0 {
		return
	}
	if c.Sleep != nil {
		c.Sleep(d)
		return
	}
	time.Sleep(d)
}

func (c *Client) delayForResponse(resp *http.Response, attempt int) time.Duration {
	if ra := resp.Header.Get("Retry-After"); ra != "" {
		if secs, err := strconv.ParseFloat(ra, 64); err == nil {
			d := time.Duration(secs * float64(time.Second))
			if d > c.BackoffMax {
				return c.BackoffMax
			}
			return d
		}
		// HTTP-date form (rare for 429); fall through to backoff.
	}
	return c.backoffDelay(attempt)
}

func (c *Client) backoffDelay(attempt int) time.Duration {
	d := c.BackoffBase << attempt
	if d > c.BackoffMax || d < 0 {
		d = c.BackoffMax
	}
	jitter := time.Duration(rand.Int63n(int64(d)/10 + 1))
	return d + jitter
}

func shouldRetry(status int) bool {
	return status == http.StatusTooManyRequests || (status >= 500 && status < 600)
}

func isRetryableNetErr(err error) bool {
	// Most transport-level errors are retryable. Bail out if context was cancelled.
	if errors.Is(err, context.Canceled) || errors.Is(err, context.DeadlineExceeded) {
		return false
	}
	return true
}

func classifyResponse(resp *http.Response) *adapter.ExecutionError {
	if resp == nil {
		return &adapter.ExecutionError{
			Code:    adapter.ErrUpstream,
			Message: "no response",
		}
	}
	code := resp.StatusCode
	if code >= 200 && code < 300 {
		return nil
	}

	body, _ := io.ReadAll(io.LimitReader(resp.Body, 1024))
	snippet := truncate(string(body), 200)

	switch {
	case code == http.StatusTooManyRequests:
		return &adapter.ExecutionError{
			Code:      adapter.ErrRateLimited,
			Message:   "rate limit exceeded",
			Retryable: true,
		}
	case code >= 500 && code < 600:
		return &adapter.ExecutionError{
			Code:      adapter.ErrUpstream,
			Message:   fmt.Sprintf("upstream %d: %s", code, snippet),
			Retryable: true,
		}
	case code == http.StatusUnauthorized || code == http.StatusForbidden:
		return &adapter.ExecutionError{
			Code:    adapter.ErrInvalidToken,
			Message: ifEmpty(snippet, "unauthorized"),
		}
	case code == http.StatusNotFound:
		return &adapter.ExecutionError{
			Code:    adapter.ErrNotFound,
			Message: ifEmpty(snippet, "not found"),
		}
	case code >= 400 && code < 500:
		return &adapter.ExecutionError{
			Code:    adapter.ErrBadRequest,
			Message: fmt.Sprintf("bad request %d: %s", code, snippet),
		}
	default:
		return &adapter.ExecutionError{
			Code:    adapter.ErrUpstream,
			Message: fmt.Sprintf("unexpected status %d: %s", code, snippet),
		}
	}
}

func drainAndClose(resp *http.Response) {
	if resp == nil || resp.Body == nil {
		return
	}
	io.Copy(io.Discard, io.LimitReader(resp.Body, 64*1024))
	resp.Body.Close()
}

func truncate(s string, n int) string {
	if len(s) <= n {
		return s
	}
	return s[:n] + "..."
}

func ifEmpty(s, fallback string) string {
	if s == "" {
		return fallback
	}
	return s
}
