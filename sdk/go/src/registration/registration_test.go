package registration

import (
	"context"
	"net"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	discoveryv1 "github.com/constellation/proto/constellation/discovery/v1"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/test/bufconn"
)

const bufSize = 1024 * 1024

// fakeDiscovery implements the DiscoveryServiceServer for testing.
type fakeDiscovery struct {
	discoveryv1.UnimplementedDiscoveryServiceServer

	mu             sync.Mutex
	registered     bool
	heartbeatCount atomic.Int64
	deregistered   atomic.Bool
	ttlOverride    int32 // if >0, returned by Heartbeat
	registerErr    error
	heartbeatErr   error
}

func (f *fakeDiscovery) Register(_ context.Context, req *discoveryv1.RegisterRequest) (*discoveryv1.RegisterResponse, error) {
	if f.registerErr != nil {
		return nil, f.registerErr
	}
	f.mu.Lock()
	f.registered = true
	f.mu.Unlock()
	return &discoveryv1.RegisterResponse{
		Id:         "inst-1",
		LeaseId:    "lease-1",
		TtlSeconds: req.GetTtlSeconds(),
	}, nil
}

func (f *fakeDiscovery) Heartbeat(_ context.Context, _ *discoveryv1.HeartbeatRequest) (*discoveryv1.HeartbeatResponse, error) {
	if f.heartbeatErr != nil {
		return nil, f.heartbeatErr
	}
	f.heartbeatCount.Add(1)
	ttl := f.ttlOverride
	if ttl == 0 {
		ttl = 2
	}
	return &discoveryv1.HeartbeatResponse{
		Renewed:    true,
		TtlSeconds: ttl,
	}, nil
}

func (f *fakeDiscovery) Deregister(_ context.Context, _ *discoveryv1.DeregisterRequest) (*discoveryv1.DeregisterResponse, error) {
	f.deregistered.Store(true)
	return &discoveryv1.DeregisterResponse{}, nil
}

func startFakeServer(t *testing.T, fake *fakeDiscovery) (*bufconn.Listener, *grpc.Server) {
	t.Helper()
	lis := bufconn.Listen(bufSize)
	srv := grpc.NewServer()
	discoveryv1.RegisterDiscoveryServiceServer(srv, fake)
	go func() {
		if err := srv.Serve(lis); err != nil {
			// Server stopped, ignore.
		}
	}()
	return lis, srv
}

func bufDialOption(lis *bufconn.Listener) grpc.DialOption {
	return grpc.WithContextDialer(func(ctx context.Context, _ string) (net.Conn, error) {
		return lis.DialContext(ctx)
	})
}

func TestStartAndCancel(t *testing.T) {
	fake := &fakeDiscovery{}
	lis, srv := startFakeServer(t, fake)
	defer srv.Stop()

	cancel, err := Start(context.Background(), Config{
		DiscoveryAddr: "passthrough:///bufconn",
		ServiceName:   "test-svc",
		ServiceAddr:   "localhost:8080",
		TTLSeconds:    2,
		DialOptions: []grpc.DialOption{
			grpc.WithTransportCredentials(insecure.NewCredentials()),
			bufDialOption(lis),
		},
	})
	if err != nil {
		t.Fatalf("Start() error: %v", err)
	}

	// Verify registration happened.
	fake.mu.Lock()
	reg := fake.registered
	fake.mu.Unlock()
	if !reg {
		t.Fatal("expected service to be registered")
	}

	// Wait for at least one heartbeat (TTL=2s, heartbeat interval=1s).
	time.Sleep(1500 * time.Millisecond)
	if fake.heartbeatCount.Load() < 1 {
		t.Fatal("expected at least one heartbeat")
	}

	// Cancel should deregister.
	cancel()

	if !fake.deregistered.Load() {
		t.Fatal("expected service to be deregistered after cancel")
	}
}

func TestStartValidation(t *testing.T) {
	tests := []struct {
		name string
		cfg  Config
	}{
		{"missing DiscoveryAddr", Config{ServiceName: "svc", ServiceAddr: "localhost:80", TTLSeconds: 10}},
		{"missing ServiceName", Config{DiscoveryAddr: "localhost:9090", ServiceAddr: "localhost:80", TTLSeconds: 10}},
		{"missing ServiceAddr", Config{DiscoveryAddr: "localhost:9090", ServiceName: "svc", TTLSeconds: 10}},
		{"zero TTL", Config{DiscoveryAddr: "localhost:9090", ServiceName: "svc", ServiceAddr: "localhost:80", TTLSeconds: 0}},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			_, err := Start(context.Background(), tt.cfg)
			if err == nil {
				t.Fatal("expected validation error")
			}
		})
	}
}

func TestStartDiscoveryUnavailable(t *testing.T) {
	// Point at a listener that immediately closes connections.
	lis, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	addr := lis.Addr().String()
	lis.Close()

	ctx, ctxCancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer ctxCancel()

	_, err = Start(ctx, Config{
		DiscoveryAddr: addr,
		ServiceName:   "test-svc",
		ServiceAddr:   "localhost:8080",
		TTLSeconds:    10,
	})
	if err == nil {
		t.Fatal("expected error when discovery is unavailable")
	}
}

func TestHeartbeatRetryOnFailure(t *testing.T) {
	fake := &fakeDiscovery{}
	lis, srv := startFakeServer(t, fake)
	defer srv.Stop()

	cancel, err := Start(context.Background(), Config{
		DiscoveryAddr: "passthrough:///bufconn",
		ServiceName:   "retry-svc",
		ServiceAddr:   "localhost:8080",
		TTLSeconds:    2,
		DialOptions: []grpc.DialOption{
			grpc.WithTransportCredentials(insecure.NewCredentials()),
			bufDialOption(lis),
		},
	})
	if err != nil {
		t.Fatalf("Start() error: %v", err)
	}
	defer cancel()

	// Let a few heartbeats succeed.
	time.Sleep(1500 * time.Millisecond)
	before := fake.heartbeatCount.Load()
	if before < 1 {
		t.Fatal("expected at least one heartbeat before failure injection")
	}

	// Inject heartbeat errors — the loop should keep retrying.
	fake.heartbeatErr = context.DeadlineExceeded

	// Wait and then clear the error.
	time.Sleep(2 * time.Second)
	fake.heartbeatErr = nil

	// Give time for recovery heartbeat.
	time.Sleep(3 * time.Second)
	after := fake.heartbeatCount.Load()
	if after <= before {
		t.Fatalf("expected heartbeats to resume after error cleared, before=%d after=%d", before, after)
	}
}

func TestHeartbeatTTLAdjustment(t *testing.T) {
	fake := &fakeDiscovery{
		ttlOverride: 4, // Server returns TTL=4, so heartbeat should shift to 2s interval.
	}
	lis, srv := startFakeServer(t, fake)
	defer srv.Stop()

	cancel, err := Start(context.Background(), Config{
		DiscoveryAddr: "passthrough:///bufconn",
		ServiceName:   "ttl-svc",
		ServiceAddr:   "localhost:8080",
		TTLSeconds:    2, // Initial TTL=2 → heartbeat every 1s.
		DialOptions: []grpc.DialOption{
			grpc.WithTransportCredentials(insecure.NewCredentials()),
			bufDialOption(lis),
		},
	})
	if err != nil {
		t.Fatalf("Start() error: %v", err)
	}
	defer cancel()

	// With TTL=2 initially, first heartbeat at 1s. After first heartbeat, TTL adjusts
	// to 4, so next heartbeat at 2s. Over 5 seconds we expect fewer heartbeats
	// than if interval stayed at 1s (which would be ~5).
	time.Sleep(5 * time.Second)
	count := fake.heartbeatCount.Load()

	// With adjusted 2s interval: first HB at 1s, then every 2s: ~3 heartbeats in 5s.
	// Without adjustment (1s interval): ~5 heartbeats.
	if count > 4 {
		t.Fatalf("expected TTL adjustment to slow heartbeats, got %d in 5s", count)
	}
	if count < 1 {
		t.Fatal("expected at least one heartbeat")
	}
}
