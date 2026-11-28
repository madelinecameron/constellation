package manifest

import (
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"

	connectorv1 "github.com/madelinecameron/constellation/gen/connector/v1"
)

const validYAML = `
name: demo
version: 1.0.0
connector:
  svc: svc-email
  name: connector-gmail
  provider: gmail
  image: ghcr.io/clawband/connector-gmail:v1
capabilities:
  - name: gmail.list_messages
    effect: read
  - name: gmail.modify_labels
    effect: write
    requireApproval: true
    pins:
      remove_labels: {in: [INBOX]}
      max_results: {lte: 9007199254740993}
credentials:
  - kind: oauth2
    provider: google
    scopes: [https://www.googleapis.com/auth/gmail.modify]
egress: [gmail.googleapis.com]
limits: {ratePerMinute: 60, memory: 256Mi, cpu: 500m}
`

func TestLoadExample(t *testing.T) {
	m, err := Load(filepath.Join("..", "..", "sats", "gmail-triage", "sat.yaml"))
	if err != nil {
		t.Fatal(err)
	}
	c, ok := m.Capability("gmail.modify_labels")
	if !ok || c.Effect != EffectWrite || c.Pins["remove_labels"] == nil {
		t.Fatalf("modify_labels = %+v, %v", c, ok)
	}
	for _, c := range m.Capabilities {
		if c.Name != "gmail.modify_labels" && c.Effect != EffectRead {
			t.Errorf("%s has effect %s, want read", c.Name, c.Effect)
		}
	}
}

func TestParseKeepsNumberPrecision(t *testing.T) {
	m, err := Parse([]byte(validYAML))
	if err != nil {
		t.Fatal(err)
	}
	if err := m.Validate(); err != nil {
		t.Fatal(err)
	}
	c, _ := m.Capability("gmail.modify_labels")
	got := c.Pins["max_results"].(map[string]any)["lte"]
	if got != json.Number("9007199254740993") {
		t.Fatalf("lte = %#v", got)
	}
}

func TestParseRejectsUnknownFields(t *testing.T) {
	_, err := Parse([]byte(validYAML + "colour: blue\n"))
	if err == nil || !strings.Contains(err.Error(), "colour") {
		t.Fatalf("err = %v", err)
	}
}

func TestValidate(t *testing.T) {
	tests := []struct {
		name   string
		mutate func(*Manifest)
		field  string
	}{
		{"missing name", func(m *Manifest) { m.Name = "" }, "name"},
		{"uppercase name", func(m *Manifest) { m.Name = "Demo" }, "name"},
		{"bad version", func(m *Manifest) { m.Version = "1.0" }, "version"},
		{"bad svc", func(m *Manifest) { m.Connector.Svc = "email" }, "connector.svc"},
		{"bad connector name", func(m *Manifest) { m.Connector.Name = "gmail" }, "connector.name"},
		{"dashed provider", func(m *Manifest) { m.Connector.Provider = "one-password" }, "connector.provider"},
		{"missing image", func(m *Manifest) { m.Connector.Image = "" }, "connector.image"},
		{"image that is a flag", func(m *Manifest) { m.Connector.Image = "--privileged" }, "connector.image"},
		{"uppercase image", func(m *Manifest) { m.Connector.Image = "ghcr.io/Clawband/x:1" }, "connector.image"},
		{"image with bad digest", func(m *Manifest) { m.Connector.Image = "ghcr.io/x/y@sha256:abc" }, "connector.image"},
		{"no capabilities", func(m *Manifest) { m.Capabilities = nil }, "capabilities"},
		{"bad capability name", func(m *Manifest) { m.Capabilities[0].Name = "list_messages" }, "capabilities[0].name"},
		{"duplicate capability", func(m *Manifest) { m.Capabilities[1].Name = m.Capabilities[0].Name }, "capabilities[1].name"},
		{"missing effect", func(m *Manifest) { m.Capabilities[0].Effect = "" }, "capabilities[0].effect"},
		{"unknown effect", func(m *Manifest) { m.Capabilities[0].Effect = "admin" }, "capabilities[0].effect"},
		{"unknown pin operator", func(m *Manifest) {
			m.Capabilities[1].Pins = map[string]any{"x": map[string]any{"lt": json.Number("1")}}
		}, "capabilities[1].pins"},
		{"bad pin regex", func(m *Manifest) {
			m.Capabilities[1].Pins = map[string]any{"x": map[string]any{"matches": "["}}
		}, "capabilities[1].pins"},
		{"unknown credential kind", func(m *Manifest) { m.Credentials[0].Kind = "basic" }, "credentials[0].kind"},
		{"oauth2 without scopes", func(m *Manifest) { m.Credentials[0].Scopes = nil }, "credentials[0].scopes"},
		{"key credential with scopes", func(m *Manifest) {
			m.Credentials[0] = Credential{Provider: "google", Kind: CredentialAPIKey, Scopes: []string{"s"}}
		}, "credentials[0].scopes"},
		{"missing credential provider", func(m *Manifest) { m.Credentials[0].Provider = "" }, "credentials[0].provider"},
		{"credential provider with escape", func(m *Manifest) { m.Credentials[0].Provider = "google\x1b[2J" }, "credentials[0].provider"},
		{"uppercase credential provider", func(m *Manifest) { m.Credentials[0].Provider = "Google" }, "credentials[0].provider"},
		{"credential provider path", func(m *Manifest) { m.Credentials[0].Provider = "../google" }, "credentials[0].provider"},
		{"egress url", func(m *Manifest) { m.Egress = []string{"https://gmail.googleapis.com"} }, "egress[0]"},
		{"egress port", func(m *Manifest) { m.Egress = []string{"gmail.googleapis.com:443"} }, "egress[0]"},
		{"egress wildcard", func(m *Manifest) { m.Egress = []string{"*.googleapis.com"} }, "egress[0]"},
		{"duplicate egress", func(m *Manifest) { m.Egress = []string{"a.example.com", "a.example.com"} }, "egress[1]"},
		{"negative rate", func(m *Manifest) { m.Limits.RatePerMinute = -1 }, "limits.ratePerMinute"},
		{"bad memory", func(m *Manifest) { m.Limits.Memory = "256MB" }, "limits.memory"},
		{"bad cpu", func(m *Manifest) { m.Limits.CPU = "half" }, "limits.cpu"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			m, err := Parse([]byte(validYAML))
			if err != nil {
				t.Fatal(err)
			}
			tt.mutate(m)
			err = m.Validate()
			var verr ValidationError
			if !errors.As(err, &verr) {
				t.Fatalf("err = %v, want ValidationError", err)
			}
			for _, fe := range verr {
				if fe.Field == tt.field {
					return
				}
			}
			t.Fatalf("no error for %s in %v", tt.field, err)
		})
	}
}

func TestValidateAcceptsKeyCredential(t *testing.T) {
	m, err := Parse([]byte(validYAML))
	if err != nil {
		t.Fatal(err)
	}
	m.Credentials = []Credential{{Provider: "resend", Kind: CredentialAPIKey}}
	m.Limits = Limits{}
	if err := m.Validate(); err != nil {
		t.Fatal(err)
	}
}

func TestManifestSHA256IgnoresFormatting(t *testing.T) {
	a, err := Parse([]byte(validYAML))
	if err != nil {
		t.Fatal(err)
	}
	b, err := Parse([]byte("# comment\n" + strings.ReplaceAll(validYAML, "{in: [INBOX]}", "\n        in:\n          - INBOX")))
	if err != nil {
		t.Fatal(err)
	}
	ha, _ := a.SHA256()
	hb, _ := b.SHA256()
	if ha != hb {
		t.Fatalf("hashes differ: %s %s", ha, hb)
	}
	b.Capabilities[1].RequireApproval = false
	if hc, _ := b.SHA256(); hc == ha {
		t.Fatal("semantic change kept the hash")
	}
}

func TestSchemaHash(t *testing.T) {
	// parameter_schema_json of gmail.modify_labels in Clawband's catalog, which
	// is already canonical, and the SHA-256 of those exact bytes.
	catalog := `{"properties":{"add_labels":{"items":{"type":"string","x-enum-from":"gmail.list_labels","x-enum-label-path":"$.labels[*].name","x-enum-value-path":"$.labels[*].id"},"type":"array"},"message_id":{"type":"string"},"remove_labels":{"items":{"type":"string","x-enum-from":"gmail.list_labels","x-enum-label-path":"$.labels[*].name","x-enum-value-path":"$.labels[*].id"},"type":"array"}},"required":["message_id"],"type":"object"}`
	catalogSum := "253eb8b275656e75243f9a80ab8533c0416b1241f54a9e2ca2442e45cb4d66a5"
	properties := catalog[len(`{"properties":`):strings.LastIndex(catalog, `,"required"`)]

	tests := []struct {
		name   string
		schema string
		want   string
	}{
		{"catalog bytes", catalog, catalogSum},
		{"reordered and indented", "{\n  \"type\": \"object\",\n  \"required\": [\"message_id\"],\n  \"properties\": " + properties + "\n}", catalogSum},
		{"html characters stay unescaped", `{"pattern":"<a&b>"}`, hashBytes([]byte(`{"pattern":"<a&b>"}`))},
		{"numbers kept as written", `{"maximum": 1.50}`, hashBytes([]byte(`{"maximum":1.50}`))},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			got, err := SchemaHash([]byte(tt.schema))
			if err != nil {
				t.Fatal(err)
			}
			if got != tt.want {
				t.Fatalf("got %s, want %s", got, tt.want)
			}
		})
	}
	for _, bad := range []string{``, `{`, `{} {}`} {
		if _, err := SchemaHash([]byte(bad)); err == nil {
			t.Errorf("SchemaHash(%q) succeeded", bad)
		}
	}
}

func TestCapabilityHash(t *testing.T) {
	schema := `{"type": "object", "properties": {"owner": {"type": "string", "x-scope": "account"}}}`
	plain, err := SchemaHash([]byte(schema))
	if err != nil {
		t.Fatal(err)
	}
	hash := func(effect connectorv1.Effect, unscoped bool) string {
		t.Helper()
		got, err := CapabilityHash(&connectorv1.CapabilityDeclaration{ParameterSchemaJson: schema, Effect: effect, Unscoped: unscoped})
		if err != nil {
			t.Fatal(err)
		}
		return got
	}
	if got := hash(connectorv1.Effect_EFFECT_UNSPECIFIED, false); got != plain {
		t.Errorf("unannotated hash = %s, want SchemaHash %s", got, plain)
	}
	seen := map[string]string{plain: "unannotated"}
	for _, tt := range []struct {
		name     string
		effect   connectorv1.Effect
		unscoped bool
	}{
		{"read", connectorv1.Effect_EFFECT_READ, false},
		{"write", connectorv1.Effect_EFFECT_WRITE, false},
		{"destructive", connectorv1.Effect_EFFECT_DESTRUCTIVE, false},
		{"unscoped", connectorv1.Effect_EFFECT_UNSPECIFIED, true},
		{"read unscoped", connectorv1.Effect_EFFECT_READ, true},
	} {
		got := hash(tt.effect, tt.unscoped)
		if other, dup := seen[got]; dup {
			t.Errorf("%s hashes the same as %s", tt.name, other)
		}
		seen[got] = tt.name
	}
	body := `{"effect":"read","schema":{"properties":{"owner":{"type":"string","x-scope":"account"}},"type":"object"},"unscoped":false}`
	want := hashBytes([]byte("constellation.capability.v2\n" + body))
	if got := hash(connectorv1.Effect_EFFECT_READ, false); got != want {
		t.Errorf("read hash = %s, want %s", got, want)
	}
	if collide, err := SchemaHash([]byte(body)); err != nil || collide == want {
		t.Errorf("a schema shaped like an annotated declaration hashes the same: %s, %v", collide, err)
	}
	if _, err := CapabilityHash(&connectorv1.CapabilityDeclaration{ParameterSchemaJson: `{}`, Effect: 9}); err == nil {
		t.Error("unknown effect hashed")
	}
	if _, err := CapabilityHash(&connectorv1.CapabilityDeclaration{ParameterSchemaJson: `{`, Effect: connectorv1.Effect_EFFECT_READ}); err == nil {
		t.Error("bad schema hashed")
	}
}

func TestCheckConnectorEffect(t *testing.T) {
	for _, tt := range []struct {
		manifest  Effect
		connector connectorv1.Effect
		ok        bool
	}{
		{EffectRead, connectorv1.Effect_EFFECT_UNSPECIFIED, true},
		{EffectRead, connectorv1.Effect_EFFECT_READ, true},
		{EffectRead, connectorv1.Effect_EFFECT_WRITE, false},
		{EffectRead, connectorv1.Effect_EFFECT_DESTRUCTIVE, false},
		{EffectWrite, connectorv1.Effect_EFFECT_DESTRUCTIVE, true},
		{EffectDestructive, connectorv1.Effect_EFFECT_READ, true},
	} {
		err := Capability{Name: "demo.op", Effect: tt.manifest}.CheckConnectorEffect(tt.connector)
		if (err == nil) != tt.ok {
			t.Errorf("manifest %s, connector %s: err = %v", tt.manifest, tt.connector, err)
		}
	}
}

func testLock(t *testing.T, m *Manifest) *Lock {
	t.Helper()
	sum, err := m.SHA256()
	if err != nil {
		t.Fatal(err)
	}
	l := &Lock{
		LockfileVersion: LockfileVersion,
		ManifestSHA256:  sum,
	}
	for i := len(m.Capabilities) - 1; i >= 0; i-- {
		l.Capabilities = append(l.Capabilities, LockedCapability{Name: m.Capabilities[i].Name, SchemaSHA256: strings.Repeat("b", 64)})
	}
	return l
}

func TestLockRoundTrip(t *testing.T) {
	m, err := Parse([]byte(validYAML))
	if err != nil {
		t.Fatal(err)
	}
	l := testLock(t, m)
	path := filepath.Join(t.TempDir(), "sat.lock")
	if err := WriteLock(path, l); err != nil {
		t.Fatal(err)
	}
	data, _ := os.ReadFile(path)
	if !strings.HasSuffix(string(data), "}\n") || !strings.Contains(string(data), "\n  \"manifest_sha256\"") {
		t.Fatalf("unexpected format:\n%s", data)
	}
	got, err := LoadLock(path)
	if err != nil {
		t.Fatal(err)
	}
	if got.Capabilities[0].Name != "gmail.list_messages" {
		t.Fatalf("capabilities not sorted: %+v", got.Capabilities)
	}
	if err := got.Check(m); err != nil {
		t.Fatal(err)
	}
	again, _ := got.Marshal()
	if string(again) != string(data) {
		t.Fatal("marshal is not stable")
	}
}

func TestLockValidate(t *testing.T) {
	m, err := Parse([]byte(validYAML))
	if err != nil {
		t.Fatal(err)
	}
	tests := []struct {
		name   string
		mutate func(*Lock)
		field  string
	}{
		{"old version", func(l *Lock) { l.LockfileVersion = 1 }, "lockfile_version"},
		{"future version", func(l *Lock) { l.LockfileVersion = 3 }, "lockfile_version"},
		{"bad manifest hash", func(l *Lock) { l.ManifestSHA256 = "xyz" }, "manifest_sha256"},
		{"no capabilities", func(l *Lock) { l.Capabilities = nil }, "capabilities"},
		{"duplicate capability", func(l *Lock) { l.Capabilities[1].Name = l.Capabilities[0].Name }, "capabilities[1].name"},
		{"bad schema hash", func(l *Lock) { l.Capabilities[0].SchemaSHA256 = "" }, "capabilities[0].schema_sha256"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			l := testLock(t, m)
			tt.mutate(l)
			err := l.Validate()
			var verr ValidationError
			if !errors.As(err, &verr) {
				t.Fatalf("err = %v, want ValidationError", err)
			}
			for _, fe := range verr {
				if fe.Field == tt.field {
					return
				}
			}
			t.Fatalf("no error for %s in %v", tt.field, err)
		})
	}
}

func TestLockCheck(t *testing.T) {
	tests := []struct {
		name   string
		mutate func(*Manifest, *Lock)
		want   string
	}{
		{"manifest changed", func(m *Manifest, _ *Lock) { m.Description = "changed" }, "manifest sha256"},
		{"capability not locked", func(_ *Manifest, l *Lock) { l.Capabilities = l.Capabilities[:1] }, "is not locked"},
		{"capability not declared", func(_ *Manifest, l *Lock) {
			l.Capabilities = append(l.Capabilities, LockedCapability{Name: "gmail.send", SchemaSHA256: strings.Repeat("c", 64)})
		}, "is not declared"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			m, err := Parse([]byte(validYAML))
			if err != nil {
				t.Fatal(err)
			}
			l := testLock(t, m)
			tt.mutate(m, l)
			err = l.Check(m)
			if err == nil || !strings.Contains(err.Error(), tt.want) {
				t.Fatalf("err = %v, want %q", err, tt.want)
			}
		})
	}
}

func TestLoadLockRejectsUnknownFields(t *testing.T) {
	path := filepath.Join(t.TempDir(), "sat.lock")
	if err := os.WriteFile(path, []byte(`{"lockfile_version":2,"extra":true}`), 0o644); err != nil {
		t.Fatal(err)
	}
	if _, err := LoadLock(path); err == nil || !strings.Contains(err.Error(), "extra") {
		t.Fatalf("err = %v", err)
	}
}

func TestLoadLockRejectsImageField(t *testing.T) {
	m, err := Parse([]byte(validYAML))
	if err != nil {
		t.Fatal(err)
	}
	data, err := testLock(t, m).Marshal()
	if err != nil {
		t.Fatal(err)
	}
	doc := strings.Replace(string(data), "{\n", "{\n  \"image\": \"ghcr.io/x/y@sha256:"+strings.Repeat("a", 64)+"\",\n", 1)
	path := filepath.Join(t.TempDir(), "sat.lock")
	if err := os.WriteFile(path, []byte(doc), 0o644); err != nil {
		t.Fatal(err)
	}
	if _, err := LoadLock(path); err == nil || !strings.Contains(err.Error(), "image") {
		t.Fatalf("err = %v", err)
	}
}
