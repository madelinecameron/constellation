// Package connectortest is an in-process fake of the connector gRPC
// contract for tests.
package connectortest

import (
	"context"
	"net"
	"sync"

	"google.golang.org/grpc"
	"google.golang.org/grpc/test/bufconn"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/connectorclient"
)

// ExecuteFunc answers one Execute call.
type ExecuteFunc func(ctx context.Context, req *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error)

// Server is a fake connector. It echoes ExecuteRequest parameters back as
// the result unless Execute is set.
type Server struct {
	connectorv1.UnimplementedConnectorServiceServer

	Capabilities []*connectorv1.CapabilityDeclaration

	mu       sync.Mutex
	execute  ExecuteFunc
	requests []*connectorv1.ExecuteRequest
}

// NewServer returns a fake connector that declares caps.
func NewServer(caps ...*connectorv1.CapabilityDeclaration) *Server {
	return &Server{Capabilities: caps}
}

// SetExecute replaces how Execute answers.
func (s *Server) SetExecute(f ExecuteFunc) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.execute = f
}

// Requests returns the Execute requests received so far.
func (s *Server) Requests() []*connectorv1.ExecuteRequest {
	s.mu.Lock()
	defer s.mu.Unlock()
	return append([]*connectorv1.ExecuteRequest(nil), s.requests...)
}

func (s *Server) GetCapabilities(context.Context, *connectorv1.GetCapabilitiesRequest) (*connectorv1.GetCapabilitiesResponse, error) {
	return &connectorv1.GetCapabilitiesResponse{Capabilities: s.Capabilities}, nil
}

func (s *Server) Execute(ctx context.Context, req *connectorv1.ExecuteRequest) (*connectorv1.ExecuteResponse, error) {
	s.mu.Lock()
	s.requests = append(s.requests, req)
	execute := s.execute
	s.mu.Unlock()
	if execute != nil {
		return execute(ctx, req)
	}
	return &connectorv1.ExecuteResponse{ResultJson: req.GetParametersJson()}, nil
}

// Capability builds a declaration with a parameter schema.
func Capability(id, description, schema string) *connectorv1.CapabilityDeclaration {
	return &connectorv1.CapabilityDeclaration{CapabilityId: id, Description: description, ParameterSchemaJson: schema}
}

// Serve serves s on lis until the returned server is stopped.
func Serve(lis net.Listener, s *Server) *grpc.Server {
	g := grpc.NewServer()
	connectorv1.RegisterConnectorServiceServer(g, s)
	go func() { _ = g.Serve(lis) }()
	return g
}

// Dial serves s over an in-memory listener and returns a client for it and a
// func that closes both.
func Dial(ctx context.Context, s *Server) (*connectorclient.Client, func(), error) {
	lis := bufconn.Listen(1 << 20)
	g := Serve(lis, s)
	client, err := connectorclient.Dial(ctx, "passthrough:///bufconn",
		grpc.WithContextDialer(func(ctx context.Context, _ string) (net.Conn, error) { return lis.DialContext(ctx) }))
	if err != nil {
		g.Stop()
		return nil, nil, err
	}
	return client, func() {
		_ = client.Close()
		g.Stop()
	}, nil
}
