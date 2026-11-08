package adapter

import (
	"fmt"
	"strings"
)

// DestructivePrefix is prepended to a destructive capability's description
// before the shell converts it to proto CapabilityDeclaration.Description.
// The agent (reading via MCP) sees the stop-and-confirm hint inline. There
// is no runtime gate: confirmation is the agent's responsibility — stop,
// surface the action to the user, proceed only on explicit approval. An
// agent that ignores the hint can still call the capability.
const DestructivePrefix = "[Destructive — confirm with user before invoking] "

// Capability declares one provider capability the connector exposes.
//
// Mirrors the Python SDK's capability-dict shape. Shells convert these to
// proto CapabilityDeclaration messages before responding to GetCapabilities.
type Capability struct {
	// CapabilityID is the stable, fully-qualified id (e.g. "slack.send_message").
	CapabilityID string

	// Provider is the provider key (e.g. "slack").
	Provider string

	// Description is a short human-readable summary. For destructive
	// capabilities, the shell (via DecoratedDescription) prepends
	// DestructivePrefix when converting to proto.
	Description string

	// ParameterSchema is the JSON Schema for params. Unmarshaled JSON, so
	// keys are strings and values are map[string]interface{} / []interface{}
	// / primitives.
	ParameterSchema map[string]interface{}

	// RequiredScopes lists OAuth scopes the capability needs.
	RequiredScopes []string

	// Destructive marks capabilities that perform irreversible writes.
	// Purely advisory — surfaces to the agent via the description prefix.
	// No runtime gate; the agent layer is where the confirm-with-user
	// decision lives.
	Destructive bool
}

// DecoratedDescription returns the capability's description with the
// destructive prefix prepended when applicable. Idempotent: if the
// description already starts with the prefix (round-trip safe), it isn't
// double-stamped. Shells call this when building the proto.
func DecoratedDescription(c Capability) string {
	if !c.Destructive {
		return c.Description
	}
	if strings.HasPrefix(c.Description, DestructivePrefix) {
		return c.Description
	}
	return DestructivePrefix + c.Description
}

// ValidateEnumFromReferences walks every capability's ParameterSchema looking
// for "x-enum-from" annotations and verifies each value names a capability_id
// in the same list. Dangling references return an error so typo'd resolver
// bindings fail loudly at startup instead of silently at runtime.
func ValidateEnumFromReferences(capabilities []Capability) error {
	known := make(map[string]struct{}, len(capabilities))
	for _, c := range capabilities {
		known[c.CapabilityID] = struct{}{}
	}
	for _, c := range capabilities {
		if err := walkSchema(c.ParameterSchema, c.CapabilityID, known); err != nil {
			return err
		}
	}
	return nil
}

func walkSchema(node interface{}, ownerID string, known map[string]struct{}) error {
	switch n := node.(type) {
	case map[string]interface{}:
		if raw, ok := n["x-enum-from"]; ok {
			if target, ok := raw.(string); ok {
				if _, exists := known[target]; !exists {
					return fmt.Errorf(
						"capability %q: x-enum-from references unknown capability_id %q",
						ownerID, target,
					)
				}
			}
		}
		for _, v := range n {
			if err := walkSchema(v, ownerID, known); err != nil {
				return err
			}
		}
	case []interface{}:
		for _, item := range n {
			if err := walkSchema(item, ownerID, known); err != nil {
				return err
			}
		}
	}
	return nil
}
