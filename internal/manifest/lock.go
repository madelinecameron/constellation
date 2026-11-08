package manifest

import (
	"bytes"
	"encoding/json"
	"fmt"
	"os"
	"regexp"
	"slices"
	"strings"

	"github.com/clawband/constellation/internal/strictjson"
)

// LockfileVersion is the sat.lock format this package reads and writes.
const LockfileVersion = 1

var (
	digestRefPattern = regexp.MustCompile(`^[^@\s]+@sha256:[0-9a-f]{64}$`)
	sha256Pattern    = regexp.MustCompile(`^[0-9a-f]{64}$`)
)

// Lock is the parsed form of a sat.lock file. It pins what a reviewed sat.yaml
// resolved to, so a runtime can refuse to start when anything drifts.
type Lock struct {
	LockfileVersion int `json:"lockfile_version"`
	// Image is the sat image pinned by digest, e.g. "ghcr.io/x/y@sha256:…".
	Image          string             `json:"image"`
	ManifestSHA256 string             `json:"manifest_sha256"`
	Capabilities   []LockedCapability `json:"capabilities"`
}

type LockedCapability struct {
	Name string `json:"name"`
	// SchemaSHA256 is SchemaHash of the capability's input schema.
	SchemaSHA256 string `json:"schema_sha256"`
}

// Digest returns the "sha256:…" part of Image.
func (l *Lock) Digest() string {
	_, digest, _ := strings.Cut(l.Image, "@")
	return digest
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
	v.match("image", l.Image, digestRefPattern, "an image reference pinned by sha256 digest")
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
