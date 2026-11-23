package cli

import (
	"fmt"
	"maps"
	"slices"
	"strings"

	"google.golang.org/protobuf/encoding/protojson"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/manifest"
)

// parseCapabilities decodes --print-capabilities output, the protobuf JSON
// form of GetCapabilitiesResponse.
func parseCapabilities(out []byte) (map[string]*connectorv1.CapabilityDeclaration, error) {
	var resp connectorv1.GetCapabilitiesResponse
	if err := protojson.Unmarshal(out, &resp); err != nil {
		return nil, fmt.Errorf("parsing connector capabilities: %w", err)
	}
	decls := map[string]*connectorv1.CapabilityDeclaration{}
	for _, d := range resp.GetCapabilities() {
		if _, dup := decls[d.GetCapabilityId()]; dup {
			return nil, fmt.Errorf("connector declares capability %s more than once", d.GetCapabilityId())
		}
		decls[d.GetCapabilityId()] = d
	}
	return decls, nil
}

// buildLock locks every capability m declares to the hash of the connector's
// parameter_schema_json for it. The runtime hashes the same string from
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
		hash, err := manifest.SchemaHash([]byte(d.GetParameterSchemaJson()))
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

// lockDrift lists how have differs from want, the lock sat.yaml and the
// connector's capabilities produce now.
func lockDrift(have, want *manifest.Lock) []string {
	var problems []string
	if have.ManifestSHA256 != want.ManifestSHA256 {
		problems = append(problems, fmt.Sprintf("manifest_sha256 is %s, sat.yaml hashes to %s", have.ManifestSHA256, want.ManifestSHA256))
	}
	names := map[string]bool{}
	for _, c := range have.Capabilities {
		names[c.Name] = true
	}
	for _, c := range want.Capabilities {
		names[c.Name] = true
	}
	for _, name := range slices.Sorted(maps.Keys(names)) {
		h, inHave := have.SchemaSHA256(name)
		w, inWant := want.SchemaSHA256(name)
		switch {
		case !inHave:
			problems = append(problems, fmt.Sprintf("capability %s is not locked", name))
		case !inWant:
			problems = append(problems, fmt.Sprintf("locked capability %s is no longer declared", name))
		case h != w:
			problems = append(problems, fmt.Sprintf("capability %s schema is %s, lock has %s", name, w, h))
		}
	}
	return problems
}
