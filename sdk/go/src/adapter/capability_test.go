package adapter_test

import (
	"strings"
	"testing"

	"github.com/madelinecameron/constellation/sdk/go/src/adapter"
)

// Destructive capabilities are NOT runtime-gated. The marker is purely
// advisory: DecoratedDescription prepends the destructive prefix to the
// description so the agent (reading via MCP) sees the confirm-with-user
// hint inline. The shell dispatches all calls regardless of any 'confirm'
// field — confirmation is the agent's responsibility, not the platform's.

func TestDecoratedDescription_DestructivePrefixed(t *testing.T) {
	cap := adapter.Capability{
		CapabilityID: "vendor.delete_thing",
		Description:  "Delete a thing",
		Destructive:  true,
	}
	got := adapter.DecoratedDescription(cap)
	if !strings.HasPrefix(got, adapter.DestructivePrefix) {
		t.Errorf("destructive description should start with prefix; got %q", got)
	}
	if !strings.HasSuffix(got, "Delete a thing") {
		t.Errorf("destructive description should end with original; got %q", got)
	}
}

func TestDecoratedDescription_NonDestructiveUnchanged(t *testing.T) {
	cap := adapter.Capability{
		CapabilityID: "vendor.read_thing",
		Description:  "Read a thing",
		Destructive:  false,
	}
	got := adapter.DecoratedDescription(cap)
	if got != "Read a thing" {
		t.Errorf("non-destructive description must be unchanged; got %q", got)
	}
}

func TestDecoratedDescription_Idempotent(t *testing.T) {
	cap := adapter.Capability{
		CapabilityID: "vendor.delete_thing",
		Description:  adapter.DestructivePrefix + "Delete a thing",
		Destructive:  true,
	}
	got := adapter.DecoratedDescription(cap)
	expected := adapter.DestructivePrefix + "Delete a thing"
	if got != expected {
		t.Errorf("idempotent prefix; want %q, got %q", expected, got)
	}
}

func TestValidateEnumFromReferences_ValidSibling(t *testing.T) {
	caps := []adapter.Capability{
		{
			CapabilityID:    "vendor.list_boxes",
			ParameterSchema: map[string]interface{}{"type": "object"},
		},
		{
			CapabilityID: "vendor.get_box",
			ParameterSchema: map[string]interface{}{
				"type": "object",
				"properties": map[string]interface{}{
					"box_id": map[string]interface{}{
						"type":        "string",
						"x-enum-from": "vendor.list_boxes",
					},
				},
			},
		},
	}
	if err := adapter.ValidateEnumFromReferences(caps); err != nil {
		t.Fatalf("expected nil, got %v", err)
	}
}

func TestValidateEnumFromReferences_DanglingRefErrors(t *testing.T) {
	caps := []adapter.Capability{
		{
			CapabilityID: "vendor.get_box",
			ParameterSchema: map[string]interface{}{
				"properties": map[string]interface{}{
					"box_id": map[string]interface{}{
						"x-enum-from": "vendor.list_boxez", // typo
					},
				},
			},
		},
	}
	err := adapter.ValidateEnumFromReferences(caps)
	if err == nil {
		t.Fatal("expected error for dangling x-enum-from")
	}
	if !strings.Contains(err.Error(), "vendor.list_boxez") {
		t.Errorf("error should mention dangling target, got %q", err.Error())
	}
	if !strings.Contains(err.Error(), "vendor.get_box") {
		t.Errorf("error should mention owning capability, got %q", err.Error())
	}
}

func TestValidateEnumFromReferences_NestedInArrayDetected(t *testing.T) {
	caps := []adapter.Capability{
		{
			CapabilityID: "vendor.search",
			ParameterSchema: map[string]interface{}{
				"properties": map[string]interface{}{
					"filters": map[string]interface{}{
						"type": "array",
						"items": map[string]interface{}{
							"properties": map[string]interface{}{
								"tag": map[string]interface{}{
									"x-enum-from": "vendor.missing",
								},
							},
						},
					},
				},
			},
		},
	}
	if err := adapter.ValidateEnumFromReferences(caps); err == nil {
		t.Fatal("expected error for nested dangling x-enum-from")
	}
}

func TestValidateEnumFromReferences_EmptyAndNoAnnotations(t *testing.T) {
	if err := adapter.ValidateEnumFromReferences(nil); err != nil {
		t.Errorf("nil capabilities should validate, got %v", err)
	}
	caps := []adapter.Capability{
		{CapabilityID: "a", ParameterSchema: map[string]interface{}{"type": "object"}},
		{CapabilityID: "b"},
	}
	if err := adapter.ValidateEnumFromReferences(caps); err != nil {
		t.Errorf("capabilities without x-enum-from should validate, got %v", err)
	}
}
