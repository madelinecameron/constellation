package manifest

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
)

// CanonicalJSON re-encodes a JSON document compactly with sorted object keys,
// unescaped HTML characters and numbers kept as written. It matches the
// encoding Constellation uses for parameter_schema_json in catalog manifests, so a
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

// capabilityHashTag starts what CapabilityHash hashes, so the hashed bytes
// can never equal the canonical JSON of a schema.
const capabilityHashTag = "constellation.capability.v2\n"

// CapabilityHash is what sat.lock pins for a connector's declaration of a
// capability: the hex SHA-256 of capabilityHashTag followed by the
// canonical JSON of {"effect": ..., "schema": <schema>, "unscoped": ...}.
// The effect is "" when the connector declares none. A connector changing
// its schema or either annotation changes the hash.
func CapabilityHash(d *connectorv1.CapabilityDeclaration) (string, error) {
	schema := []byte(d.GetParameterSchemaJson())
	effect, ok := connectorEffects[d.GetEffect()]
	if !ok {
		return "", fmt.Errorf("unknown effect %d", d.GetEffect())
	}
	canonical, err := CanonicalJSON(schema)
	if err != nil {
		return "", fmt.Errorf("schema: %w", err)
	}
	raw, err := json.Marshal(map[string]any{
		"effect":   effect,
		"schema":   json.RawMessage(canonical),
		"unscoped": d.GetUnscoped(),
	})
	if err != nil {
		return "", err
	}
	canonical, err = CanonicalJSON(raw)
	if err != nil {
		return "", err
	}
	return hashBytes(append([]byte(capabilityHashTag), canonical...)), nil
}

var connectorEffects = map[connectorv1.Effect]string{
	connectorv1.Effect_EFFECT_UNSPECIFIED: "",
	connectorv1.Effect_EFFECT_READ:        string(EffectRead),
	connectorv1.Effect_EFFECT_WRITE:       string(EffectWrite),
	connectorv1.Effect_EFFECT_DESTRUCTIVE: string(EffectDestructive),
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
