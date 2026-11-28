package manifest

import (
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"regexp"
	"slices"
	"strings"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/strictjson"
)

// LockfileVersion is the sat.lock format this package reads and writes.
const LockfileVersion = 2

var sha256Pattern = regexp.MustCompile(`^[0-9a-f]{64}$`)

// Lock is the parsed form of a sat.lock file. It pins what a reviewed sat.yaml
// resolved to, so a runtime can refuse to start when anything drifts. The lock
// is baked into the sat image, so it cannot name that image's digest; deploy
// config pins the image by digest instead.
type Lock struct {
	LockfileVersion int                `json:"lockfile_version"`
	ManifestSHA256  string             `json:"manifest_sha256"`
	Capabilities    []LockedCapability `json:"capabilities"`
}

type LockedCapability struct {
	Name string `json:"name"`
	// SchemaSHA256 is CapabilityHash of the connector's declaration: its
	// input schema, and its effect and unscoped flag when it sets them.
	SchemaSHA256 string `json:"schema_sha256"`
}

// DestructivePrefix is what the Python connector SDK puts before the
// description of a capability the connector marks destructive.
const DestructivePrefix = "[Destructive — confirm with user before invoking] "

// CheckConnectorDescription fails if c's effect is read but the connector
// marks it destructive, since then the manifest mislabels it.
func (c Capability) CheckConnectorDescription(description string) error {
	if c.Effect == EffectRead && strings.HasPrefix(description, DestructivePrefix) {
		return fmt.Errorf("sat.yaml declares %s with effect read, but the connector marks it destructive", c.Name)
	}
	return nil
}

// CheckConnectorEffect fails if c's effect is read but the connector declares
// the capability as writing or destructive.
func (c Capability) CheckConnectorEffect(e connectorv1.Effect) error {
	if c.Effect == EffectRead && (e == connectorv1.Effect_EFFECT_WRITE || e == connectorv1.Effect_EFFECT_DESTRUCTIVE) {
		return fmt.Errorf("sat.yaml declares %s with effect read, but the connector declares effect %s", c.Name, connectorEffects[e])
	}
	return nil
}

// SchemaSHA256 returns the locked schema hash for a capability.
func (l *Lock) SchemaSHA256(capability string) (string, bool) {
	for _, c := range l.Capabilities {
		if c.Name == capability {
			return c.SchemaSHA256, true
		}
	}
	return "", false
}

// LoadLock reads and validates a sat.lock file.
func LoadLock(path string) (*Lock, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var l Lock
	if err := strictjson.Decode(data, &l); err != nil {
		return nil, fmt.Errorf("%s: parsing lock: %w", path, err)
	}
	if err := l.Validate(); err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	return &l, nil
}

// WriteLock validates l and writes it to path with capabilities sorted by
// name, two-space indentation and a trailing newline.
func WriteLock(path string, l *Lock) error {
	data, err := l.Marshal()
	if err != nil {
		return err
	}
	return os.WriteFile(path, data, 0o644)
}

// Marshal returns the bytes WriteLock writes.
func (l *Lock) Marshal() ([]byte, error) {
	out := *l
	out.Capabilities = slices.Clone(l.Capabilities)
	slices.SortFunc(out.Capabilities, func(a, b LockedCapability) int { return strings.Compare(a.Name, b.Name) })
	if err := out.Validate(); err != nil {
		return nil, err
	}
	var buf bytes.Buffer
	enc := json.NewEncoder(&buf)
	enc.SetEscapeHTML(false)
	enc.SetIndent("", "  ")
	if err := enc.Encode(out); err != nil {
		return nil, err
	}
	return buf.Bytes(), nil
}

// Validate checks the lock's own consistency.
func (l *Lock) Validate() error {
	v := &validator{}
	if l.LockfileVersion != LockfileVersion {
		v.add("lockfile_version", "%d is not supported (want %d)", l.LockfileVersion, LockfileVersion)
	}
	v.match("manifest_sha256", l.ManifestSHA256, sha256Pattern, "a hex SHA-256")
	if len(l.Capabilities) == 0 {
		v.add("capabilities", "at least one capability is required")
	}
	seen := map[string]bool{}
	for i, c := range l.Capabilities {
		field := fmt.Sprintf("capabilities[%d]", i)
		v.match(field+".name", c.Name, capabilityPattern, "a capability ID")
		if seen[c.Name] {
			v.add(field+".name", "%q is locked more than once", c.Name)
		}
		seen[c.Name] = true
		v.match(field+".schema_sha256", c.SchemaSHA256, sha256Pattern, "a hex SHA-256")
	}
	if err := v.err(); err != nil {
		return fmt.Errorf("invalid lock: %w", err)
	}
	return nil
}

// Check reports whether the lock was produced from m: the manifest hash must
// match and the lock must cover exactly the declared capabilities.
func (l *Lock) Check(m *Manifest) error {
	sum, err := m.SHA256()
	if err != nil {
		return err
	}
	var problems []string
	if sum != l.ManifestSHA256 {
		problems = append(problems, fmt.Sprintf("manifest sha256 is %s, lock has %s", sum, l.ManifestSHA256))
	}
	for _, c := range m.Capabilities {
		if _, ok := l.SchemaSHA256(c.Name); !ok {
			problems = append(problems, fmt.Sprintf("capability %s is not locked", c.Name))
		}
	}
	for _, c := range l.Capabilities {
		if _, ok := m.Capability(c.Name); !ok {
			problems = append(problems, fmt.Sprintf("locked capability %s is not declared", c.Name))
		}
	}
	if len(problems) > 0 {
		return fmt.Errorf("lock does not match manifest: %s", strings.Join(problems, "; "))
	}
	return nil
}
