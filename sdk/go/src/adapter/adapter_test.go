package adapter_test

import (
	"context"
	"errors"
	"testing"

	"github.com/madelinecameron/constellation/sdk/go/src/adapter"
)

// stubAdapter is a minimal implementation for interface verification.
type stubAdapter struct {
	result *adapter.Result
	err    error
}

func (s *stubAdapter) Execute(_ context.Context, _ string, _ map[string]interface{}, _ adapter.Credentials) (*adapter.Result, error) {
	return s.result, s.err
}

func TestAdapterInterface(t *testing.T) {
	var a adapter.Adapter = &stubAdapter{
		result: &adapter.Result{Data: "hello"},
	}
	res, err := a.Execute(context.Background(), "test.cap", nil, adapter.Credentials{
		AccessToken: "tok",
		TokenType:   "Bearer",
	})
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if res.Data != "hello" {
		t.Fatalf("expected Data='hello', got %v", res.Data)
	}
}

func TestExecutionError(t *testing.T) {
	execErr := &adapter.ExecutionError{
		Code:      adapter.ErrUpstream,
		Message:   "provider 500",
		Retryable: true,
	}

	if execErr.Error() != "UPSTREAM_ERROR: provider 500" {
		t.Fatalf("unexpected error string: %s", execErr.Error())
	}

	// Verify it satisfies the error interface
	var err error = execErr
	var target *adapter.ExecutionError
	if !errors.As(err, &target) {
		t.Fatal("ExecutionError should be unwrappable via errors.As")
	}
	if target.Code != adapter.ErrUpstream {
		t.Fatalf("expected ErrUpstream, got %s", target.Code)
	}
	if !target.Retryable {
		t.Fatal("expected Retryable=true")
	}
}

func TestErrorCodes(t *testing.T) {
	codes := []adapter.ErrorCode{
		adapter.ErrUpstream,
		adapter.ErrInvalidToken,
		adapter.ErrRateLimited,
		adapter.ErrBadRequest,
		adapter.ErrNotFound,
	}
	expected := []string{
		"UPSTREAM_ERROR",
		"INVALID_TOKEN",
		"RATE_LIMITED",
		"BAD_REQUEST",
		"NOT_FOUND",
	}
	for i, code := range codes {
		if string(code) != expected[i] {
			t.Errorf("code %d: expected %s, got %s", i, expected[i], string(code))
		}
	}
}

func TestAdapterReturnsExecutionError(t *testing.T) {
	execErr := &adapter.ExecutionError{
		Code:      adapter.ErrInvalidToken,
		Message:   "token expired",
		Retryable: false,
	}
	var a adapter.Adapter = &stubAdapter{err: execErr}
	_, err := a.Execute(context.Background(), "test.cap", nil, adapter.Credentials{})
	if err == nil {
		t.Fatal("expected error")
	}
	var target *adapter.ExecutionError
	if !errors.As(err, &target) {
		t.Fatal("expected ExecutionError")
	}
	if target.Code != adapter.ErrInvalidToken {
		t.Fatalf("expected ErrInvalidToken, got %s", target.Code)
	}
}
