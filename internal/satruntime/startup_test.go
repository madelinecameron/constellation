package satruntime

import (
	"encoding/json"
	"os"
	"strings"
	"testing"
	"time"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
	"github.com/madelinecameron/constellation/internal/connectortest"
	"github.com/madelinecameron/constellation/internal/credentials"
	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/strictjson"
)

func loadDemo(t *testing.T, files satFiles) (*sat, error) {
	t.Helper()
	return loadSat(files.manifest, files.lock, files.credentials, nil, time.Now)
}

func TestLoadSat(t *testing.T) {
	files := writeSat(t, demoManifest, demoCapabilities(), time.Now().Add(time.Hour))
	s, err := loadDemo(t, files)
	if err != nil {
		t.Fatal(err)
	}
	if _, token := s.creds.current(); token != accessOne {
		t.Errorf("loaded access token %q, want the file's", token)
	}
}

func TestLoadSatLockMismatch(t *testing.T) {
	files := writeSat(t, demoManifest, demoCapabilities(), time.Now().Add(time.Hour))
	edited := strings.Replace(demoManifest, "in: [INBOX, DONE]", "in: [INBOX, DONE, SPAM]", 1)
	if err := os.WriteFile(files.manifest, []byte(edited), 0o644); err != nil {
		t.Fatal(err)
	}
	_, err := loadDemo(t, files)
	if err == nil || !strings.Contains(err.Error(), "manifest sha256") {
		t.Fatalf("err = %v, want a manifest hash mismatch", err)
	}
}

func TestLoadSatLockMissingCapability(t *testing.T) {
	files := writeSat(t, demoManifest, demoCapabilities()[:2], time.Now().Add(time.Hour))
	_, err := loadDemo(t, files)
	if err == nil || !strings.Contains(err.Error(), "demo.delete_item is not locked") {
		t.Fatalf("err = %v, want an unlocked capability", err)
	}
}

func TestLoadSatCredentialsMismatch(t *testing.T) {
	files := writeSat(t, demoManifest, demoCapabilities(), time.Now().Add(time.Hour))
	f, err := credentials.Load(files.credentials)
	if err != nil {
		t.Fatal(err)
	}
	f.Provider = "outlook"
	if err := f.Write(files.credentials); err != nil {
		t.Fatal(err)
	}
	if _, err := loadDemo(t, files); err == nil || !strings.Contains(err.Error(), "does not declare") {
		t.Fatalf("err = %v, want a credentials mismatch", err)
	}
}

func TestLoadSatWithoutCredentials(t *testing.T) {
	yaml := demoManifest[:strings.Index(demoManifest, "credentials:")]
	files := writeSat(t, yaml, demoCapabilities(), time.Now().Add(time.Hour))
	files.credentials = "/nonexistent/sat-credentials"
	s, err := loadDemo(t, files)
	if err != nil {
		t.Fatal(err)
	}
	if creds, _ := s.creds.current(); creds.Token != nil || creds.Values != nil {
		t.Errorf("credentials = %+v, want none", creds)
	}
}

func checkDemo(t *testing.T, decls []*connectorv1.CapabilityDeclaration) error {
	t.Helper()
	files := writeSat(t, demoManifest, demoCapabilities(), time.Now().Add(time.Hour))
	s, err := loadDemo(t, files)
	if err != nil {
		t.Fatal(err)
	}
	_, err = checkCapabilities(s.manifest, s.lock, decls)
	return err
}

func TestCheckCapabilities(t *testing.T) {
	files := writeSat(t, demoManifest, demoCapabilities(), time.Now().Add(time.Hour))
	s, err := loadDemo(t, files)
	if err != nil {
		t.Fatal(err)
	}
	tools, err := checkCapabilities(s.manifest, s.lock, demoCapabilities())
	if err != nil {
		t.Fatal(err)
	}
	if len(tools) != 3 {
		t.Errorf("got %d tools, want the 3 declared", len(tools))
	}
	if _, ok := tools["demo.send_message"]; ok {
		t.Error("undeclared demo.send_message became a tool")
	}
}

func TestCheckCapabilitiesMissing(t *testing.T) {
	err := checkDemo(t, demoCapabilities()[1:])
	if err == nil || !strings.Contains(err.Error(), "connector does not provide demo.list_items") {
		t.Fatalf("err = %v, want a missing capability", err)
	}
}

func TestCheckCapabilitiesSchemaHashMismatch(t *testing.T) {
	decls := demoCapabilities()
	decls[0] = connectortest.Capability("demo.list_items", "List items.",
		`{"type":"object","properties":{"query":{"type":"string"},"limit":{"type":"integer"}}}`)
	err := checkDemo(t, decls)
	if err == nil || !strings.Contains(err.Error(), "the schema changed since sat.lock for demo.list_items") {
		t.Fatalf("err = %v, want a schema hash mismatch", err)
	}
}

func TestCheckCapabilitiesReadMarkedDestructive(t *testing.T) {
	decls := demoCapabilities()
	decls[0] = connectortest.Capability("demo.list_items", manifest.DestructivePrefix+"List items.", decls[0].GetParameterSchemaJson())
	err := checkDemo(t, decls)
	if err == nil || !strings.Contains(err.Error(), "sat.yaml declares demo.list_items with effect read, but the connector marks it destructive") {
		t.Fatalf("err = %v, want a read capability marked destructive", err)
	}
}

func TestCheckCapabilitiesEffectChangesHash(t *testing.T) {
	decls := demoCapabilities()
	decls[0].Effect = connectorv1.Effect_EFFECT_READ
	err := checkDemo(t, decls)
	if err == nil || !strings.Contains(err.Error(), "the schema changed since sat.lock for demo.list_items") {
		t.Fatalf("err = %v, want a hash mismatch from the new effect", err)
	}
}

func TestCheckCapabilitiesReadDeclaredWrite(t *testing.T) {
	decls := demoCapabilities()
	decls[0].Effect = connectorv1.Effect_EFFECT_WRITE
	files := writeSat(t, demoManifest, decls, time.Now().Add(time.Hour))
	s, err := loadDemo(t, files)
	if err != nil {
		t.Fatal(err)
	}
	_, err = checkCapabilities(s.manifest, s.lock, decls)
	if err == nil || !strings.Contains(err.Error(), "sat.yaml declares demo.list_items with effect read, but the connector declares effect write") {
		t.Fatalf("err = %v, want a read capability the connector declares write", err)
	}
}

func TestCheckCapabilitiesAnnotated(t *testing.T) {
	decls := demoCapabilities()
	decls[0].Effect = connectorv1.Effect_EFFECT_READ
	decls[0].Unscoped = true
	files := writeSat(t, demoManifest, decls, time.Now().Add(time.Hour))
	s, err := loadDemo(t, files)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := checkCapabilities(s.manifest, s.lock, decls); err != nil {
		t.Fatal(err)
	}
}

func TestCheckCapabilitiesDuplicate(t *testing.T) {
	decls := append(demoCapabilities(), demoCapabilities()[0])
	err := checkDemo(t, decls)
	if err == nil || !strings.Contains(err.Error(), "more than once") {
		t.Fatalf("err = %v, want a duplicate declaration", err)
	}
}

func TestCompileInputSchema(t *testing.T) {
	tests := []struct {
		name   string
		schema string
		valid  []string
		bad    []string
	}{
		{
			name:   "root closed",
			schema: `{"type":"object","properties":{"a":{"type":"string"}}}`,
			valid:  []string{`{}`, `{"a":"x"}`},
			bad:    []string{`{"b":1}`},
		},
		{
			name:   "root without properties closed",
			schema: `{}`,
			valid:  []string{`{}`},
			bad:    []string{`{"b":1}`},
		},
		{
			name:   "nested objects closed",
			schema: `{"type":"object","properties":{"o":{"type":"object","properties":{"a":{"type":"string"}}},"l":{"type":"array","items":{"type":"object","properties":{"a":{}}}}}}`,
			valid:  []string{`{"o":{"a":"x"},"l":[{"a":1}]}`},
			bad:    []string{`{"o":{"b":1}}`, `{"l":[{"b":1}]}`},
		},
		{
			name:   "free-form objects stay open",
			schema: `{"type":"object","properties":{"meta":{"type":"object"},"tags":{"type":"object","additionalProperties":{"type":"string"}}}}`,
			valid:  []string{`{"meta":{"anything":1},"tags":{"k":"v"}}`},
			bad:    []string{`{"tags":{"k":1}}`},
		},
		{
			name:   "anyOf branches closed",
			schema: `{"type":"object","properties":{"e":{"anyOf":[{"type":"string"},{"type":"object","properties":{"address":{"type":"string"}}}]}}}`,
			valid:  []string{`{"e":"x"}`, `{"e":{"address":"x"}}`},
			bad:    []string{`{"e":{"address":"x","extra":1}}`},
		},
		{
			name:   "allOf closed to its members' properties",
			schema: `{"type":"object","allOf":[{"properties":{"a":{"type":"string"}}},{"properties":{"b":{"type":"string"}}}]}`,
			valid:  []string{`{"a":"x","b":"y"}`},
			bad:    []string{`{"a":1}`, `{"a":"x","c":1}`},
		},
		{
			name:   "allOf with properties alongside",
			schema: `{"type":"object","properties":{"o":{"properties":{"a":{}},"allOf":[{"properties":{"b":{}}}]}}}`,
			valid:  []string{`{"o":{"a":1,"b":2}}`},
			bad:    []string{`{"o":{"c":1}}`},
		},
		{
			name:   "allOf member opening the object",
			schema: `{"type":"object","allOf":[{"properties":{"a":{}}},{"additionalProperties":{"type":"string"}}]}`,
			valid:  []string{`{"a":"x","z":"y"}`},
			bad:    []string{`{"z":1}`},
		},
		{
			name:   "allOf of a local reference",
			schema: `{"type":"object","allOf":[{"$ref":"#/definitions/base"}],"properties":{"extra":{}},"definitions":{"base":{"properties":{"a":{}}}}}`,
			valid:  []string{`{"a":1,"extra":2}`},
			bad:    []string{`{"z":1}`},
		},
		{
			name:   "$defs reference closed",
			schema: `{"type":"object","properties":{"o":{"$ref":"#/$defs/o"}},"$defs":{"o":{"type":"object","properties":{"a":{}}}}}`,
			valid:  []string{`{"o":{"a":1}}`},
			bad:    []string{`{"o":{"b":1}}`},
		},
		{
			name:   "definitions reference closed",
			schema: `{"type":"object","properties":{"l":{"type":"array","items":{"$ref":"#/definitions/o"}}},"definitions":{"o":{"type":"object","properties":{"a":{}}}}}`,
			valid:  []string{`{"l":[{"a":1}]}`},
			bad:    []string{`{"l":[{"b":1}]}`},
		},
		{
			name:   "if left as written",
			schema: `{"type":"object","properties":{"kind":{"enum":["a","b"]},"target":{"type":"string"}},"if":{"properties":{"kind":{"const":"b"}}},"then":{"properties":{"target":{"pattern":"^safe"}}}}`,
			valid:  []string{`{"kind":"a","target":"x"}`, `{"kind":"b","target":"safe1"}`},
			bad:    []string{`{"kind":"b","target":"x"}`, `{"kind":"a","z":1}`},
		},
		{
			name:   "not left as written",
			schema: `{"type":"object","properties":{"a":{},"b":{}},"not":{"properties":{"a":{"const":1}},"required":["a"]}}`,
			valid:  []string{`{"a":2,"b":2}`},
			bad:    []string{`{"a":1,"b":2}`},
		},
		{
			name:   "property named properties",
			schema: `{"type":"object","properties":{"properties":{"type":"object","properties":{"x":{}}}}}`,
			valid:  []string{`{"properties":{"x":1}}`},
			bad:    []string{`{"properties":{"y":1}}`},
		},
		{
			name:   "formats asserted",
			schema: `{"type":"object","properties":{"when":{"type":"string","format":"date-time"}}}`,
			valid:  []string{`{"when":"2026-11-08T12:00:00Z"}`},
			bad:    []string{`{"when":"tomorrow"}`},
		},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			s, err := compileInputSchema("demo.x", tt.schema)
			if err != nil {
				t.Fatal(err)
			}
			for _, args := range tt.valid {
				if err := s.validate(decodeArgs(t, args)); err != nil {
					t.Errorf("%s: %v", args, err)
				}
			}
			for _, args := range tt.bad {
				if err := s.validate(decodeArgs(t, args)); err == nil {
					t.Errorf("%s: valid, want an error", args)
				}
			}
		})
	}
}

func TestCompileInputSchemaRejects(t *testing.T) {
	for name, schema := range map[string]string{
		"remote ref":     `{"type":"object","properties":{"a":{"$ref":"https://example.com/s.json"}}}`,
		"non-object":     `{"type":"string"}`,
		"invalid schema": `{"type":"object","properties":{"a":{"type":"nonsense"}}}`,
		"not json":       `{`,
		"other draft":    `{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object","properties":{"l":{"type":"array","prefixItems":[{"type":"object","properties":{"a":{}}}]}}}`,
		"nested $id":     `{"type":"object","properties":{"a":{"$id":"other","definitions":{"x":{}}}}}`,
		"anchor ref":     `{"type":"object","properties":{"a":{"$ref":"#x"}},"definitions":{"x":{"$id":"#x","type":"object","properties":{"b":{}}}}}`,
	} {
		if _, err := compileInputSchema("demo.x", schema); err == nil {
			t.Errorf("%s: compiled, want an error", name)
		}
	}
}

func TestCompileInputSchemaAddsObjectType(t *testing.T) {
	s, err := compileInputSchema("demo.x", `{"properties":{"a":{"type":"string"}}}`)
	if err != nil {
		t.Fatal(err)
	}
	var doc map[string]any
	if err := json.Unmarshal(s.advertised(), &doc); err != nil {
		t.Fatal(err)
	}
	if doc["type"] != "object" || doc["additionalProperties"] != false {
		t.Errorf("advertised schema = %v, want type object, closed", doc)
	}
}

func decodeArgs(t *testing.T, raw string) map[string]any {
	t.Helper()
	var v map[string]any
	if err := strictjson.Decode([]byte(raw), &v); err != nil {
		t.Fatal(err)
	}
	return v
}

func TestSummarizeCountsWhatItDoesNotList(t *testing.T) {
	for _, tc := range []struct {
		names []string
		want  string
	}{
		{[]string{"a"}, "a"},
		{[]string{"a", "b", "c"}, "a, b, c"},
		{[]string{"a", "b", "c", "d", "e"}, "a, b, c and 2 more"},
	} {
		if got := summarize(tc.names); got != tc.want {
			t.Errorf("summarize(%v) = %q, want %q", tc.names, got, tc.want)
		}
	}
	if got := summarizeProblems([]string{"p1", "p2", "p3", "p4"}); got != "p1; p2; p3; and 1 more" {
		t.Errorf("summarizeProblems = %q", got)
	}
}
