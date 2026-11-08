// Package manifest reads and validates sat.yaml manifests and sat.lock files.
package manifest

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"os"

	"sigs.k8s.io/yaml"
)

// Manifest is the parsed form of a sat.yaml file.
type Manifest struct {
	Name         string       `json:"name"`
	Version      string       `json:"version"`
	Description  string       `json:"description,omitempty"`
	Connector    Connector    `json:"connector"`
	Capabilities []Capability `json:"capabilities"`
	Credentials  []Credential `json:"credentials,omitempty"`
	Egress       []string     `json:"egress,omitempty"`
	Limits       Limits       `json:"limits,omitzero"`
}

// Connector identifies the Python connector a sat runs.
type Connector struct {
	// Svc is the service directory under connectors/, e.g. "svc-email".
	Svc string `json:"svc"`
	// Name is the connector directory inside Svc, e.g. "connector-gmail".
	Name string `json:"name"`
	// Provider is the catalog provider ID, e.g. "gmail".
	Provider string `json:"provider"`
	Image    string `json:"image"`
}

type Effect string

const (
	EffectRead        Effect = "read"
	EffectWrite       Effect = "write"
	EffectDestructive Effect = "destructive"
)

// Capability is one connector capability the sat exposes as an MCP tool.
type Capability struct {
	// Name is the catalog capability ID, e.g. "gmail.list_messages".
	Name   string `json:"name"`
	Effect Effect `json:"effect"`
	// Pins constrain argument values using parampolicy operators, keyed by
	// argument name. Nested objects pin nested arguments.
	Pins            map[string]any `json:"pins,omitempty"`
	RequireApproval bool           `json:"requireApproval,omitempty"`
}

type CredentialKind string

const (
	CredentialAPIKey CredentialKind = "api_key"
	CredentialOAuth2 CredentialKind = "oauth2"
)

type Credential struct {
	Kind     CredentialKind `json:"kind"`
	Provider string         `json:"provider"`
	Scopes   []string       `json:"scopes,omitempty"`
}

// Limits bound what the sat may consume. Zero values mean unset.
type Limits struct {
	RatePerMinute int `json:"ratePerMinute,omitempty"`
	// Memory is a Kubernetes-style quantity, e.g. "256Mi".
	Memory string `json:"memory,omitempty"`
	// CPU is a Kubernetes-style quantity, e.g. "500m" or "1".
	CPU string `json:"cpu,omitempty"`
}

// Capability returns the declared capability with the given name.
func (m *Manifest) Capability(name string) (Capability, bool) {
	for _, c := range m.Capabilities {
		if c.Name == name {
			return c, true
		}
	}
	return Capability{}, false
}

// Load reads, parses and validates a sat.yaml file.
func Load(path string) (*Manifest, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	m, err := Parse(data)
	if err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	if err := m.Validate(); err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	return m, nil
}

// Parse decodes sat.yaml bytes without validating them. Unknown fields are
// rejected and numbers in pins are kept as json.Number so large values keep
// their precision.
func Parse(data []byte) (*Manifest, error) {
	raw, err := yaml.YAMLToJSON(data)
	if err != nil {
		return nil, fmt.Errorf("parsing manifest: %w", err)
	}
	var m Manifest
	if err := decodeStrict(raw, &m); err != nil {
		return nil, fmt.Errorf("parsing manifest: %w", err)
	}
	return &m, nil
}

func decodeStrict(raw []byte, v any) error {
	dec := json.NewDecoder(bytes.NewReader(raw))
	dec.DisallowUnknownFields()
	dec.UseNumber()
	if err := dec.Decode(v); err != nil {
		return err
	}
	if _, err := dec.Token(); err != io.EOF {
		return fmt.Errorf("unexpected data after document")
	}
	return nil
}
