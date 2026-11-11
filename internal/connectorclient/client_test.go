package connectorclient

import (
	"context"
	"errors"
	"net"
	"sync/atomic"
	"testing"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
	"google.golang.org/grpc/test/bufconn"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
)

type fakeConnector struct {
	connectorv1.UnimplementedConnectorServiceServer
	execute func(context.Context, *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error)
	verify  func(*connectorv1.VerifyRequest) (*connectorv1.VerifyResponse, error)
}

func (f *fakeConnector) GetCapabilities(context.Context, *connectorv1.GetCapabilitiesRequest) (*connectorv1.GetCapabilitiesResponse, error) {
	return &connectorv1.GetCapabilitiesResponse{Capabilities: []*connectorv1.CapabilityDeclaration{
		{CapabilityId: "demo.fast", Provider: "demo"},
		{CapabilityId: "demo.slow", Provider: "demo", TimeoutOverrideMs: 50},
	}}, nil
}

func (f *fakeConnector) Execute(ctx context.Context, req *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
	return f.execute(ctx, req)
}

func (f *fakeConnector) Verify(_ context.Context, req *connectorv1.VerifyRequest) (*connectorv1.VerifyResponse, error) {
	if f.verify == nil {
		return nil, status.Error(codes.Unimplemented, "no verify")
	}
	return f.verify(req)
}

// start serves f on an in-memory listener. Dials fail until ready is set.
func start(t *testing.T, f *fakeConnector, ready *atomic.Bool) grpc.DialOption {
	t.Helper()
	ln := bufconn.Listen(1 << 20)
	srv := grpc.NewServer()
	connectorv1.RegisterConnectorServiceServer(srv, f)
	go func() { _ = srv.Serve(ln) }()
	t.Cleanup(srv.Stop)
	return grpc.WithContextDialer(func(ctx context.Context, _ string) (net.Conn, error) {
		if ready != nil && !ready.Load() {
			return nil, errors.New("connection refused")
		}
		return ln.DialContext(ctx)
	})
}

func dial(t *testing.T, f *fakeConnector) *Client {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	c, err := Dial(ctx, "passthrough:///connector", start(t, f, nil))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = c.Close() })
	return c
}

func eq[T comparable](t *testing.T, what string, got, want T) {
	t.Helper()
	if got != want {
		t.Errorf("%s = %v, want %v", what, got, want)
	}
}

func TestExecute(t *testing.T) {
	var got *connectorv1.ExecuteRequest
	f := &fakeConnector{execute: func(ctx context.Context, req *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
		got = req
		if _, ok := ctx.Deadline(); !ok {
			t.Error("no deadline reached the connector")
		}
		return &connectorv1.ExecuteResponse{ResultJson: `{"ok":true}`}, nil
	}}
	c := dial(t, f)
	ctx := WithRequestID(context.Background(), "req-1")
	creds := Credentials{
		Token:  &connectorv1.OAuthToken{AccessToken: "at", TokenType: "Bearer"},
		Values: map[string]string{"api_key": "k"},
	}
	result, err := c.Execute(ctx, "demo.fast", `{"a":1}`, creds)
	if err != nil {
		t.Fatal(err)
	}
	eq(t, "result", result, `{"ok":true}`)
	eq(t, "capability", got.GetCapability(), "demo.fast")
	eq(t, "params", got.GetParametersJson(), `{"a":1}`)
	eq(t, "request id", got.GetRequestId(), "req-1")
	eq(t, "access", got.GetToken().GetAccessToken(), "at")
	eq(t, "api_key", got.GetCredentials()["api_key"], "k")
}

func TestExecuteErrors(t *testing.T) {
	var mode string
	f := &fakeConnector{execute: func(ctx context.Context, req *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
		switch mode {
		case "connector":
			return &connectorv1.ExecuteResponse{Error: &connectorv1.ExecuteError{Code: CodeInvalidToken, Message: "expired"}}, nil
		case "unavailable":
			return nil, status.Error(codes.Unavailable, "down")
		case "internal":
			return nil, status.Error(codes.Internal, "boom")
		default:
			<-ctx.Done()
			return nil, ctx.Err()
		}
	}}
	c := dial(t, f)
	ctx := context.Background()

	cases := []struct {
		mode string
		want ExecuteError
	}{
		{"connector", ExecuteError{Code: CodeInvalidToken, Message: "expired"}},
		{"unavailable", ExecuteError{Code: CodeUpstreamError, Message: "down", Retryable: true}},
		{"internal", ExecuteError{Code: CodeUpstreamError, Message: "boom"}},
	}
	for _, tc := range cases {
		mode = tc.mode
		_, err := c.Execute(ctx, "demo.fast", "{}", Credentials{})
		var ee *ExecuteError
		if !errors.As(err, &ee) || *ee != tc.want {
			t.Errorf("%s: err = %v, want %v", tc.mode, err, &tc.want)
		}
	}

	mode = "hang"
	if _, err := c.GetCapabilities(ctx); err != nil {
		t.Fatal(err)
	}
	began := time.Now()
	_, err := c.Execute(ctx, "demo.slow", "{}", Credentials{})
	if !errors.Is(err, context.DeadlineExceeded) {
		t.Fatalf("err = %v", err)
	}
	if elapsed := time.Since(began); elapsed > 2*time.Second {
		t.Fatalf("timeout override not applied, took %s", elapsed)
	}

	cancelled, cancel := context.WithCancel(ctx)
	cancel()
	if _, err := c.Execute(cancelled, "demo.fast", "{}", Credentials{}); !errors.Is(err, context.Canceled) {
		t.Fatalf("err = %v", err)
	}
}

func TestGetCapabilities(t *testing.T) {
	c := dial(t, &fakeConnector{})
	caps, err := c.GetCapabilities(context.Background())
	if err != nil {
		t.Fatal(err)
	}
	if len(caps) != 2 || caps[1].GetCapabilityId() != "demo.slow" {
		t.Fatalf("caps %v", caps)
	}
	eq(t, "slow timeout", c.timeouts["demo.slow"], 50*time.Millisecond)
}

func TestVerify(t *testing.T) {
	var got *connectorv1.VerifyRequest
	f := &fakeConnector{verify: func(req *connectorv1.VerifyRequest) (*connectorv1.VerifyResponse, error) {
		got = req
		return &connectorv1.VerifyResponse{Verified: true, VerifiedCapabilityId: "demo.fast"}, nil
	}}
	c := dial(t, f)
	values := map[string]string{"extra": "x"}
	res, err := c.Verify(context.Background(), "demo", Credentials{
		Token:  &connectorv1.OAuthToken{AccessToken: "at", TokenType: "Bearer"},
		Values: values,
	})
	if err != nil {
		t.Fatal(err)
	}
	eq(t, "verified", res.Verified, true)
	eq(t, "capability", res.VerifiedCapabilityID, "demo.fast")
	eq(t, "provider", got.GetProviderId(), "demo")
	sent := got.GetCredentials()
	eq(t, "extra", sent["extra"], "x")
	eq(t, "access", sent["access_token"], "at")
	eq(t, "type", sent["token_type"], "Bearer")
	if _, ok := values["access_token"]; ok {
		t.Error("Verify mutated the caller's map")
	}

	c = dial(t, &fakeConnector{})
	res, err = c.Verify(context.Background(), "demo", Credentials{})
	if err != nil {
		t.Fatal(err)
	}
	eq(t, "verified", res.Verified, false)
	eq(t, "code", res.ErrorCode, CodeNoVerifyMethod)
}

func TestDialWaitsForConnector(t *testing.T) {
	var ready atomic.Bool
	opt := start(t, &fakeConnector{}, &ready)
	time.AfterFunc(300*time.Millisecond, func() { ready.Store(true) })

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	c, err := Dial(ctx, "passthrough:///connector", opt)
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = c.Close() }()
	if !ready.Load() {
		t.Fatal("Dial returned before the connector was reachable")
	}
}

func TestDialGivesUp(t *testing.T) {
	var ready atomic.Bool
	opt := start(t, &fakeConnector{}, &ready)
	ctx, cancel := context.WithTimeout(context.Background(), 200*time.Millisecond)
	defer cancel()
	if _, err := Dial(ctx, "passthrough:///connector", opt); !errors.Is(err, context.DeadlineExceeded) {
		t.Fatalf("err = %v", err)
	}
}
