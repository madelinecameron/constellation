package cli

import (
	"fmt"
	"strings"

	"google.golang.org/protobuf/encoding/protojson"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// parseCapabilities decodes --print-capabilities output, the protobuf JSON
// form of GetCapabilitiesResponse.
func parseCapabilities(out []byte) (map[string]*connectorv1.CapabilityDeclaration, error) {
	decls, _, err := parseConnector(out)
	return decls, err
}

// parseConnector is parseCapabilities that also returns the scope roles
// the connector declares.
func parseConnector(out []byte) (map[string]*connectorv1.CapabilityDeclaration, []*connectorv1.ScopeRole, error) {
	var resp connectorv1.GetCapabilitiesResponse
	if err := protojson.Unmarshal(out, &resp); err != nil {
		return nil, nil, fmt.Errorf("parsing connector capabilities: %w", err)
	}
	decls := map[string]*connectorv1.CapabilityDeclaration{}
	for _, d := range resp.GetCapabilities() {
		if _, dup := decls[d.GetCapabilityId()]; dup {
			return nil, nil, fmt.Errorf("connector declares capability %s more than once", d.GetCapabilityId())
		}
		decls[d.GetCapabilityId()] = d
	}
	return decls, resp.GetScopeRoles(), nil
}

// buildLock locks every capability m declares to manifest.CapabilityHash of
// the connector's declaration of it. The runtime hashes the declaration from
// GetCapabilities with the same function.
func buildLock(m *manifest.Manifest, decls map[string]*connectorv1.CapabilityDeclaration) (*manifest.Lock, error) {
	sum, err := m.SHA256()
	if err != nil {
		return nil, err
	}
	l := &manifest.Lock{LockfileVersion: manifest.LockfileVersion, ManifestSHA256: sum}
	var missing []string
	for _, c := range m.Capabilities {
		d, ok := decls[c.Name]
		if !ok {
			missing = append(missing, c.Name)
			continue
		}
		if err := c.CheckConnectorDescription(d.GetDescription()); err != nil {
			return nil, err
		}
		if err := c.CheckConnectorEffect(d.GetEffect()); err != nil {
			return nil, err
		}
		hash, err := manifest.CapabilityHash(d)
		if err != nil {
			return nil, fmt.Errorf("capability %s: %w", c.Name, err)
		}
		l.Capabilities = append(l.Capabilities, manifest.LockedCapability{Name: c.Name, SchemaSHA256: hash})
	}
	if len(missing) > 0 {
		return nil, fmt.Errorf("the connector does not provide %s", strings.Join(missing, ", "))
	}
	return l, nil
}

// schemaChanges lists the capabilities locked in both have and want whose
// parameter schema differs: the connector changed what arguments the tool
// takes since have was written. Each counts as widening, since the tool may
// now accept arguments that no pin covers.
func schemaChanges(have, want *manifest.Lock) []Change {
	var changes []Change
	for _, c := range want.Capabilities {
		old, ok := have.SchemaSHA256(c.Name)
		if !ok || old == c.SchemaSHA256 {
			continue
		}
		changes = append(changes, Change{
			Class:   Widens,
			Path:    "capabilities[" + c.Name + "].schema",
			Message: "the connector's parameter schema changed since the sat was locked",
			Old:     old,
			New:     c.SchemaSHA256,
		})
	}
	return changes
}
