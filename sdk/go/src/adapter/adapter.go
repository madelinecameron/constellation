// Package adapter defines the shared contract between connector adapter and
// shell layers. It contains the Adapter interface and supporting types that
// all connector implementations must use. Zero external dependencies.
package adapter

import "context"

// Result is the output of a capability execution.
type Result struct {
	Data interface{} // Will be JSON-marshaled by the shell
}

// Credentials holds the OAuth token passed by the shell.
type Credentials struct {
	AccessToken string
	TokenType   string
}

// ErrorCode identifies the category of adapter failure. The shell maps these
// to proto ExecuteError codes.
type ErrorCode string

const (
	ErrUpstream     ErrorCode = "UPSTREAM_ERROR" // Provider returned an error
	ErrInvalidToken ErrorCode = "INVALID_TOKEN"  // Token expired or revoked (backend handles refresh)
	ErrRateLimited  ErrorCode = "RATE_LIMITED"   // Provider rate limit hit
	ErrBadRequest   ErrorCode = "BAD_REQUEST"    // Parameters were valid per schema but rejected by provider
	ErrNotFound     ErrorCode = "NOT_FOUND"      // Requested resource doesn't exist at provider
)

// ExecutionError is returned by adapters when the provider call fails.
// It carries structured information the shell can translate to the proto error.
type ExecutionError struct {
	Code      ErrorCode
	Message   string
	Retryable bool
}

func (e *ExecutionError) Error() string { return string(e.Code) + ": " + e.Message }

// Adapter is the interface each provider adapter must implement.
type Adapter interface {
	// Execute runs a capability with the given parameters and credentials.
	// Errors should be *ExecutionError for provider-level failures.
	// Context cancellation/deadline is respected.
	Execute(ctx context.Context, capability string, params map[string]interface{}, creds Credentials) (*Result, error)
}
