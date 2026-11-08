package manifest

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
)

// CanonicalJSON re-encodes a JSON document compactly with sorted object keys,
// unescaped HTML characters and numbers kept as written. It matches the
// encoding Clawband uses for parameter_schema_json in catalog manifests, so a
// catalog schema string hashes to the same value as its canonical form.
func CanonicalJSON(raw []byte) ([]byte, error) {
	dec := json.NewDecoder(bytes.NewReader(raw))
	dec.UseNumber()
	var value any
	if err := dec.Decode(&value); err != nil {
		return nil, err
	}
	if _, err := dec.Token(); err != io.EOF {
		return nil, fmt.Errorf("unexpected data after JSON value")
	}
	return encodeCanonical(value)
}

func encodeCanonical(value any) ([]byte, error) {
	var buf bytes.Buffer
	enc := json.NewEncoder(&buf)
	enc.SetEscapeHTML(false)
	if err := enc.Encode(value); err != nil {
		return nil, err
	}
	return bytes.TrimSuffix(buf.Bytes(), []byte("\n")), nil
}

// SchemaHash is the hex SHA-256 of the canonical JSON of a capability's input
// schema.
func SchemaHash(schema []byte) (string, error) {
	canonical, err := CanonicalJSON(schema)
	if err != nil {
		return "", fmt.Errorf("schema: %w", err)
	}
	return hashBytes(canonical), nil
}

// SHA256 is the hex SHA-256 of the manifest's canonical JSON. Formatting and
// comments in sat.yaml do not change it.
func (m *Manifest) SHA256() (string, error) {
	raw, err := json.Marshal(m)
	if err != nil {
		return "", err
	}
	canonical, err := CanonicalJSON(raw)
	if err != nil {
		return "", err
	}
	return hashBytes(canonical), nil
}

func hashBytes(b []byte) string {
	sum := sha256.Sum256(b)
	return hex.EncodeToString(sum[:])
}
