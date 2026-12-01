// Package registration provides a self-registration client for the Constellation
// discovery service. It handles registration, background heartbeating, and
// graceful deregistration.
package registration

import (
	"context"
	"fmt"
	"math"
	"sync"
	"time"

	discoveryv1 "github.com/constellation/proto/constellation/discovery/v1"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
)

// Config holds the parameters for service registration.
type Config struct {
	// DiscoveryAddr is the address of the discovery service (host:port).
	DiscoveryAddr string

	// ServiceName is the name to register under.
	ServiceName string

	// ServiceAddr is the address this service is reachable at (host:port).
	ServiceAddr string

	// Tags are optional metadata key-value pairs.
	Tags map[string]string

	// TTLSeconds is the requested lease TTL. The server may grant a different value.
	TTLSeconds int32

	// DialOptions are additional gRPC dial options. If nil, insecure credentials are used.
	DialOptions []grpc.DialOption
}

func (c *Config) validate() error {
	if c.DiscoveryAddr == "" {
		return fmt.Errorf("registration: DiscoveryAddr is required")
	}
	if c.ServiceName == "" {
		return fmt.Errorf("registration: ServiceName is required")
	}
	if c.ServiceAddr == "" {
		return fmt.Errorf("registration: ServiceAddr is required")
	}
	if c.TTLSeconds <= 0 {
		return fmt.Errorf("registration: TTLSeconds must be positive")
	}
	return nil
}

// Start registers the service with the discovery server and begins background
// heartbeating. The returned cancel function deregisters the service and stops
// heartbeating. If the discovery service is unavailable at start, an error is
// returned immediately.
func Start(ctx context.Context, cfg Config) (cancel context.CancelFunc, err error) {
	if err := cfg.validate(); err != nil {
		return nil, err
	}

	opts := cfg.DialOptions
	if len(opts) == 0 {
		opts = []grpc.DialOption{grpc.WithTransportCredentials(insecure.NewCredentials())}
	}

	conn, err := grpc.NewClient(
		cfg.DiscoveryAddr,
		opts...,
	)
	if err != nil {
		return nil, fmt.Errorf("registration: dial discovery: %w", err)
	}

	client := discoveryv1.NewDiscoveryServiceClient(conn)

	resp, err := client.Register(ctx, &discoveryv1.RegisterRequest{
		Name:       cfg.ServiceName,
		Address:    cfg.ServiceAddr,
		Tags:       cfg.Tags,
		TtlSeconds: cfg.TTLSeconds,
	})
	if err != nil {
		conn.Close()
		return nil, fmt.Errorf("registration: register: %w", err)
	}

	leaseID := resp.GetLeaseId()
	ttl := resp.GetTtlSeconds()
	if ttl <= 0 {
		ttl = cfg.TTLSeconds
	}

	hctx, hcancel := context.WithCancel(context.Background())

	var wg sync.WaitGroup
	wg.Add(1)
	go heartbeatLoop(hctx, client, leaseID, ttl, &wg)

	cancelFn := func() {
		hcancel()
		wg.Wait()

		// Best-effort deregister with a short timeout.
		dctx, dcancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer dcancel()
		client.Deregister(dctx, &discoveryv1.DeregisterRequest{
			LeaseId: leaseID,
		})

		conn.Close()
	}

	return cancelFn, nil
}

func heartbeatLoop(ctx context.Context, client discoveryv1.DiscoveryServiceClient, leaseID string, ttlSeconds int32, wg *sync.WaitGroup) {
	defer wg.Done()

	interval := time.Duration(ttlSeconds) * time.Second / 2
	ticker := time.NewTicker(interval)
	defer ticker.Stop()

	backoff := time.Duration(0)
	const maxBackoff = 30 * time.Second

	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			if backoff > 0 {
				select {
				case <-ctx.Done():
					return
				case <-time.After(backoff):
				}
			}

			resp, err := client.Heartbeat(ctx, &discoveryv1.HeartbeatRequest{
				LeaseId: leaseID,
			})
			if err != nil {
				// Exponential backoff on failure, capped at maxBackoff.
				if backoff == 0 {
					backoff = time.Second
				} else {
					backoff = time.Duration(math.Min(float64(backoff*2), float64(maxBackoff)))
				}
				continue
			}

			// Reset backoff on success.
			backoff = 0

			// Adjust interval if server returned a different TTL.
			if resp.GetTtlSeconds() > 0 && resp.GetTtlSeconds() != ttlSeconds {
				ttlSeconds = resp.GetTtlSeconds()
				interval = time.Duration(ttlSeconds) * time.Second / 2
				ticker.Reset(interval)
			}
		}
	}
}
