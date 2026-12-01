// Package connectorclient calls a Constellation connector over its gRPC contract
// on localhost.
package connectorclient

import (
	"context"
	"errors"
	"fmt"
	"maps"
	"sync"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/backoff"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/connectivity"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/status"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
)

// Error codes connectors and this package put in ExecuteError.Code and
// VerifyResult.ErrorCode.
const (
	CodeUpstreamError  = "UPSTREAM_ERROR"
	CodeInvalidToken   = "INVALID_TOKEN"
	CodeRateLimited    = "RATE_LIMITED"
	CodeNetworkError   = "NETWORK_ERROR"
	CodeNoVerifyMethod = "NO_VERIFY_METHOD"
)

// DefaultTimeout bounds an Execute call whose context has no deadline and
// whose capability declares no timeout override.
const DefaultTimeout = 30 * time.Second

// Credentials is what a connector receives to authenticate upstream. Token
// carries OAuth flows; Values carries API-key fields. Either may be empty.
type Credentials struct {
	Token  *connectorv1.OAuthToken
	Values map[string]string
}

// ExecuteError is a failed capability execution.
type ExecuteError struct {
	Code      string
	Message   string
	Retryable bool
}

func (e *ExecuteError) Error() string {
	return e.Code + ": " + e.Message
}

// VerifyResult is the outcome of a Verify call.
type VerifyResult struct {
	Verified             bool
	UpstreamError        string
	ErrorCode            string
	VerifiedCapabilityID string
}

// Client is a connection to one connector.
type Client struct {
	conn *grpc.ClientConn
	svc  connectorv1.ConnectorServiceClient

	mu       sync.RWMutex
	timeouts map[string]time.Duration
}

// Dial connects to the connector at addr without TLS and waits until the
// connection is ready or ctx is done. opts are appended to the defaults.
func Dial(ctx context.Context, addr string, opts ...grpc.DialOption) (*Client, error) {
	dialOpts := append([]grpc.DialOption{
		grpc.WithTransportCredentials(insecure.NewCredentials()),
		grpc.WithConnectParams(grpc.ConnectParams{
			Backoff: backoff.Config{
				BaseDelay:  100 * time.Millisecond,
				Multiplier: 1.6,
				Jitter:     0.2,
				MaxDelay:   2 * time.Second,
			},
			MinConnectTimeout: time.Second,
		}),
	}, opts...)
	conn, err := grpc.NewClient(addr, dialOpts...)
	if err != nil {
		return nil, fmt.Errorf("connector %s: %w", addr, err)
	}
	if err := waitReady(ctx, conn); err != nil {
		_ = conn.Close()
		return nil, fmt.Errorf("connector %s not ready: %w", addr, err)
	}
	return &Client{conn: conn, svc: connectorv1.NewConnectorServiceClient(conn), timeouts: map[string]time.Duration{}}, nil
}

func waitReady(ctx context.Context, conn *grpc.ClientConn) error {
	conn.Connect()
	for {
		state := conn.GetState()
		switch state {
		case connectivity.Ready:
			return nil
		case connectivity.Idle:
			conn.Connect()
		case connectivity.Shutdown:
			return errors.New("connection shut down")
		}
		if !conn.WaitForStateChange(ctx, state) {
			return ctx.Err()
		}
	}
}

// Close closes the connection.
func (c *Client) Close() error {
	return c.conn.Close()
}

// GetCapabilities lists the connector's capabilities and remembers their
// timeout overrides for Execute.
func (c *Client) GetCapabilities(ctx context.Context) ([]*connectorv1.CapabilityDeclaration, error) {
	resp, err := c.svc.GetCapabilities(ctx, &connectorv1.GetCapabilitiesRequest{})
	if err != nil {
		return nil, mapError(err)
	}
	timeouts := map[string]time.Duration{}
	for _, d := range resp.GetCapabilities() {
		if ms := d.GetTimeoutOverrideMs(); ms > 0 {
			timeouts[d.GetCapabilityId()] = time.Duration(ms) * time.Millisecond
		}
	}
	c.mu.Lock()
	c.timeouts = timeouts
	c.mu.Unlock()
	return resp.GetCapabilities(), nil
}

// Execute runs capability with paramsJSON and returns the result JSON.
// When ctx has no deadline the capability's timeout override applies, or
// DefaultTimeout. A connector-reported failure is an *ExecuteError.
func (c *Client) Execute(ctx context.Context, capability, paramsJSON string, creds Credentials) (string, error) {
	if _, ok := ctx.Deadline(); !ok {
		c.mu.RLock()
		timeout, ok := c.timeouts[capability]
		c.mu.RUnlock()
		if !ok {
			timeout = DefaultTimeout
		}
		var cancel context.CancelFunc
		ctx, cancel = context.WithTimeout(ctx, timeout)
		defer cancel()
	}
	resp, err := c.svc.Execute(ctx, &connectorv1.ExecuteRequest{
		Capability:     capability,
		ParametersJson: paramsJSON,
		Token:          creds.Token,
		Credentials:    creds.Values,
		RequestId:      requestID(ctx),
	})
	if err != nil {
		return "", mapError(err)
	}
	if e := resp.GetError(); e != nil {
		return "", &ExecuteError{Code: e.GetCode(), Message: e.GetMessage(), Retryable: e.GetRetryable()}
	}
	return resp.GetResultJson(), nil
}

// Verify asks the connector to check creds with a cheap upstream call. An
// unreachable connector is reported as NETWORK_ERROR and one without a
// Verify implementation as NO_VERIFY_METHOD, both with a nil error. The
// OAuth token, if any, is merged into the credential map as access_token
// and token_type.
func (c *Client) Verify(ctx context.Context, provider string, creds Credentials) (VerifyResult, error) {
	values := maps.Clone(creds.Values)
	if values == nil {
		values = map[string]string{}
	}
	if t := creds.Token; t != nil && t.GetAccessToken() != "" {
		values["access_token"] = t.GetAccessToken()
		if t.GetTokenType() != "" {
			values["token_type"] = t.GetTokenType()
		}
	}
	resp, err := c.svc.Verify(ctx, &connectorv1.VerifyRequest{ProviderId: provider, Credentials: values})
	if err != nil {
		if ctxErr := ctx.Err(); ctxErr != nil {
			return VerifyResult{}, ctxErr
		}
		code := CodeNetworkError
		if status.Code(err) == codes.Unimplemented {
			code = CodeNoVerifyMethod
		}
		return VerifyResult{ErrorCode: code, UpstreamError: err.Error()}, nil
	}
	return VerifyResult{
		Verified:             resp.GetVerified(),
		UpstreamError:        resp.GetUpstreamError(),
		ErrorCode:            resp.GetErrorCode(),
		VerifiedCapabilityID: resp.GetVerifiedCapabilityId(),
	}, nil
}

// mapError turns a gRPC status into an *ExecuteError, or into the context
// error for deadlines and cancellations.
func mapError(err error) error {
	st, ok := status.FromError(err)
	if !ok {
		return err
	}
	switch st.Code() {
	case codes.DeadlineExceeded:
		return context.DeadlineExceeded
	case codes.Canceled:
		return context.Canceled
	case codes.Unavailable:
		return &ExecuteError{Code: CodeUpstreamError, Message: st.Message(), Retryable: true}
	default:
		return &ExecuteError{Code: CodeUpstreamError, Message: st.Message()}
	}
}

type requestIDKey struct{}

// WithRequestID attaches a request ID that Execute sends to the connector
// for tracing.
func WithRequestID(ctx context.Context, id string) context.Context {
	return context.WithValue(ctx, requestIDKey{}, id)
}

func requestID(ctx context.Context) string {
	id, _ := ctx.Value(requestIDKey{}).(string)
	return id
}
