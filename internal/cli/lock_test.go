package cli

import (
	"strings"
	"testing"

	"google.golang.org/protobuf/encoding/protojson"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/manifest"
)

const (
	listSchema   = `{"type": "object", "properties": {"page": {"type": "integer"}}}`
	createSchema = `{"type": "object", "properties": {"project": {"type": "string"}, "title": {"type": "string"}}}`
)

// capabilitiesJSON is what --print-capabilities prints: protobuf JSON with
// camelCase names.
func capabilitiesJSON(t *testing.T, schemas map[string]string) []byte {
	t.Helper()
	resp := &connectorv1.GetCapabilitiesResponse{}
	for id, schema := range schemas {
		resp.Capabilities = append(resp.Capabilities, &connectorv1.CapabilityDeclaration{CapabilityId: id, Provider: "demo", ParameterSchemaJson: schema})
	}
	out, err := protojson.MarshalOptions{Multiline: true}.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	return out
}

func demoCapabilities(t *testing.T) []byte {
	return capabilitiesJSON(t, map[string]string{"demo.list": listSchema, "demo.create": createSchema, "demo.delete": `{}`})
}

func (ta *testApp) answer(prefix string, out []byte) {
	ta.runner.answers[prefix] = func(call) ([]byte, error) { return out, nil }
}

func mustHash(t *testing.T, schema string) string {
	t.Helper()
	h, err := manifest.CapabilityHash(&connectorv1.CapabilityDeclaration{ParameterSchemaJson: schema})
	if err != nil {
		t.Fatal(err)
	}
	return h
}

func lockDemo(t *testing.T, yaml string, out []byte) (*manifest.Manifest, *manifest.Lock, error) {
	t.Helper()
	m := parseManifest(t, yaml)
	decls, err := parseCapabilities(out)
	if err != nil {
		return m, nil, err
	}
	l, err := buildLock(m, decls)
	return m, l, err
}

func TestBuildLock(t *testing.T) {
	m, l, err := lockDemo(t, demoSat, demoCapabilities(t))
	if err != nil {
		t.Fatal(err)
	}
	if err := l.Check(m); err != nil {
		t.Fatal(err)
	}
	if h, _ := l.SchemaSHA256("demo.list"); h != mustHash(t, listSchema) {
		t.Errorf("demo.list hash = %s", h)
	}
	if h, _ := l.SchemaSHA256("demo.create"); h != mustHash(t, createSchema) {
		t.Errorf("demo.create hash = %s", h)
	}
	if _, ok := l.SchemaSHA256("demo.delete"); ok {
		t.Error("undeclared capability was locked")
	}
}

func TestLockHashIgnoresSchemaFormatting(t *testing.T) {
	compact := capabilitiesJSON(t, map[string]string{"demo.list": `{"properties":{"page":{"type":"integer"}},"type":"object"}`, "demo.create": createSchema})
	spaced := capabilitiesJSON(t, map[string]string{"demo.list": listSchema, "demo.create": createSchema})
	m, err := manifest.Parse([]byte(demoSat))
	if err != nil {
		t.Fatal(err)
	}
	var hashes []string
	for _, out := range [][]byte{compact, spaced} {
		decls, err := parseCapabilities(out)
		if err != nil {
			t.Fatal(err)
		}
		l, err := buildLock(m, decls)
		if err != nil {
			t.Fatal(err)
		}
		h, _ := l.SchemaSHA256("demo.list")
		hashes = append(hashes, h)
	}
	if hashes[0] != hashes[1] {
		t.Fatalf("hashes differ: %v", hashes)
	}
}

func TestBuildLockMissingCapability(t *testing.T) {
	_, _, err := lockDemo(t, demoSat, capabilitiesJSON(t, map[string]string{"demo.list": listSchema}))
	if err == nil || !strings.Contains(err.Error(), "does not provide demo.create") {
		t.Fatalf("err = %v", err)
	}
}

func TestBuildLockRejectsReadCapabilityMarkedDestructive(t *testing.T) {
	resp := &connectorv1.GetCapabilitiesResponse{Capabilities: []*connectorv1.CapabilityDeclaration{
		{CapabilityId: "demo.list", Description: manifest.DestructivePrefix + "List.", ParameterSchemaJson: listSchema},
		{CapabilityId: "demo.create", Description: manifest.DestructivePrefix + "Create.", ParameterSchemaJson: createSchema},
	}}
	out, err := protojson.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	_, _, err = lockDemo(t, demoSat, out)
	if want := "sat.yaml declares demo.list with effect read, but the connector marks it destructive"; err == nil || !strings.Contains(err.Error(), want) {
		t.Fatalf("err = %v, want %q", err, want)
	}
}

func TestBuildLockRejectsReadCapabilityDeclaredWrite(t *testing.T) {
	resp := &connectorv1.GetCapabilitiesResponse{Capabilities: []*connectorv1.CapabilityDeclaration{
		{CapabilityId: "demo.list", ParameterSchemaJson: listSchema, Effect: connectorv1.Effect_EFFECT_WRITE},
		{CapabilityId: "demo.create", ParameterSchemaJson: createSchema, Effect: connectorv1.Effect_EFFECT_WRITE},
	}}
	out, err := protojson.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	_, _, err = lockDemo(t, demoSat, out)
	if want := "sat.yaml declares demo.list with effect read, but the connector declares effect write"; err == nil || !strings.Contains(err.Error(), want) {
		t.Fatalf("err = %v, want %q", err, want)
	}
}

func TestBuildLockHashCoversEffect(t *testing.T) {
	decl := &connectorv1.CapabilityDeclaration{CapabilityId: "demo.list", ParameterSchemaJson: listSchema, Effect: connectorv1.Effect_EFFECT_READ, Unscoped: true}
	resp := &connectorv1.GetCapabilitiesResponse{Capabilities: []*connectorv1.CapabilityDeclaration{
		decl,
		{CapabilityId: "demo.create", ParameterSchemaJson: createSchema},
	}}
	out, err := protojson.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	_, l, err := lockDemo(t, demoSat, out)
	if err != nil {
		t.Fatal(err)
	}
	want, err := manifest.CapabilityHash(decl)
	if err != nil {
		t.Fatal(err)
	}
	got, _ := l.SchemaSHA256("demo.list")
	if got != want || got == mustHash(t, listSchema) {
		t.Fatalf("demo.list locked to %s, want CapabilityHash %s", got, want)
	}
}

func TestBuildLockRejectsBadOutput(t *testing.T) {
	for name, out := range map[string]string{
		"not json":     "Traceback (most recent call last):",
		"bad schema":   `{"capabilities":[{"capabilityId":"demo.list","parameterSchemaJson":"{"},{"capabilityId":"demo.create","parameterSchemaJson":"{}"}]}`,
		"duplicate id": `{"capabilities":[{"capabilityId":"demo.list"},{"capabilityId":"demo.list"}]}`,
	} {
		t.Run(name, func(t *testing.T) {
			if _, _, err := lockDemo(t, demoSat, []byte(out)); err == nil {
				t.Fatal("no error")
			}
		})
	}
}

func TestSchemaChanges(t *testing.T) {
	_, have, err := lockDemo(t, demoSat, demoCapabilities(t))
	if err != nil {
		t.Fatal(err)
	}
	for _, tt := range []struct {
		name, yaml, schema, want string
	}{
		{"up to date", demoSat, listSchema, ""},
		{"schema changed", demoSat, `{"type":"object"}`, "capabilities[demo.list].schema"},
		{"only the manifest changed", strings.Replace(demoSat, "eq: alpha", "eq: beta", 1), listSchema, ""},
	} {
		t.Run(tt.name, func(t *testing.T) {
			_, want, err := lockDemo(t, tt.yaml, capabilitiesJSON(t, map[string]string{"demo.list": tt.schema, "demo.create": createSchema}))
			if err != nil {
				t.Fatal(err)
			}
			changes := schemaChanges(have, want)
			var paths []string
			for _, c := range changes {
				if c.Class != Widens {
					t.Errorf("%s is %s, want widens", c.Path, c.Class)
				}
				paths = append(paths, c.Path)
			}
			if got := strings.Join(paths, ","); got != tt.want {
				t.Fatalf("schema changes = %q, want %q", got, tt.want)
			}
		})
	}
}
