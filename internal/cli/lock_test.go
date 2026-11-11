package cli

import (
	"os"
	"path/filepath"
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
	h, err := manifest.SchemaHash([]byte(schema))
	if err != nil {
		t.Fatal(err)
	}
	return h
}

func TestLockFromImage(t *testing.T) {
	ta := newTestApp(t)
	ta.answer("docker run --rm --network none --entrypoint python example.com/sat-demo@sha256:", demoCapabilities(t))
	dir := satDir(t, demoSat)
	if code := ta.run("lock", dir, "--image", "example.com/sat-demo@sha256:"+strings.Repeat("a", 64)); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	l, err := manifest.LoadLock(filepath.Join(dir, "sat.lock"))
	if err != nil {
		t.Fatal(err)
	}
	m, err := manifest.Load(filepath.Join(dir, "sat.yaml"))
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
	want := "docker run --rm --network none --entrypoint python example.com/sat-demo@sha256:" + strings.Repeat("a", 64) + " main.py --print-capabilities"
	if got := ta.runner.calls[0].String(); got != want {
		t.Errorf("ran %q, want %q", got, want)
	}
}

func TestLockFromConnectorDir(t *testing.T) {
	ta := newTestApp(t)
	ta.answer("python3 main.py --print-capabilities", demoCapabilities(t))
	dir := satDir(t, demoSat)
	src := t.TempDir()
	if code := ta.run("lock", dir, "--connector-dir", src, "--python", "python3"); code != ExitOK {
		t.Fatalf("exit = %d: %s", code, ta.stderr)
	}
	if ta.runner.calls[0].dir != src {
		t.Errorf("ran in %q, want %q", ta.runner.calls[0].dir, src)
	}
	if _, err := os.Stat(filepath.Join(dir, "sat.lock")); err != nil {
		t.Fatal(err)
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

func TestLockMissingCapability(t *testing.T) {
	ta := newTestApp(t)
	ta.answer("docker run", capabilitiesJSON(t, map[string]string{"demo.list": listSchema}))
	dir := satDir(t, demoSat)
	if code := ta.run("lock", dir, "--image", "img"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if !strings.Contains(ta.stderr.String(), "does not provide demo.create") {
		t.Fatalf("stderr = %s", ta.stderr)
	}
	if _, err := os.Stat(filepath.Join(dir, "sat.lock")); !os.IsNotExist(err) {
		t.Fatal("lock written despite missing capability")
	}
}

func TestLockRejectsReadCapabilityMarkedDestructive(t *testing.T) {
	resp := &connectorv1.GetCapabilitiesResponse{Capabilities: []*connectorv1.CapabilityDeclaration{
		{CapabilityId: "demo.list", Description: manifest.DestructivePrefix + "List.", ParameterSchemaJson: listSchema},
		{CapabilityId: "demo.create", Description: manifest.DestructivePrefix + "Create.", ParameterSchemaJson: createSchema},
	}}
	out, err := protojson.Marshal(resp)
	if err != nil {
		t.Fatal(err)
	}
	for _, args := range [][]string{{"--image", "img"}, {"--image", "img", "--check"}} {
		ta := newTestApp(t)
		ta.answer("docker run", out)
		dir := satDir(t, demoSat)
		if code := ta.run(append([]string{"lock", dir}, args...)...); code != ExitError {
			t.Fatalf("lock %v exit = %d", args, code)
		}
		if want := "sat.yaml declares demo.list with effect read, but the connector marks it destructive"; !strings.Contains(ta.stderr.String(), want) {
			t.Errorf("lock %v stderr = %s, want %q", args, ta.stderr, want)
		}
		if _, err := os.Stat(filepath.Join(dir, "sat.lock")); !os.IsNotExist(err) {
			t.Errorf("lock %v wrote sat.lock", args)
		}
	}
}

func TestLockRejectsBadOutput(t *testing.T) {
	for name, out := range map[string]string{
		"not json":     "Traceback (most recent call last):",
		"bad schema":   `{"capabilities":[{"capabilityId":"demo.list","parameterSchemaJson":"{"},{"capabilityId":"demo.create","parameterSchemaJson":"{}"}]}`,
		"duplicate id": `{"capabilities":[{"capabilityId":"demo.list"},{"capabilityId":"demo.list"}]}`,
	} {
		t.Run(name, func(t *testing.T) {
			ta := newTestApp(t)
			ta.answer("docker run", []byte(out))
			if code := ta.run("lock", satDir(t, demoSat), "--image", "img"); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
		})
	}
}

func TestLockUsage(t *testing.T) {
	for name, args := range map[string][]string{
		"no source":   {"lock", "dir"},
		"two sources": {"lock", "dir", "--image", "i", "--connector-dir", "d"},
		"no dir":      {"lock", "--image", "i"},
	} {
		t.Run(name, func(t *testing.T) {
			ta := newTestApp(t)
			if code := ta.run(args...); code != ExitError {
				t.Fatalf("exit = %d", code)
			}
		})
	}
}

func TestLockCheck(t *testing.T) {
	tests := []struct {
		name   string
		before func(t *testing.T, dir string)
		schema string
		code   int
		want   string
	}{
		{"up to date", nil, listSchema, ExitOK, "up to date"},
		{"missing", func(t *testing.T, dir string) { _ = os.Remove(filepath.Join(dir, "sat.lock")) }, listSchema, ExitFindings, "is missing"},
		{"schema changed", nil, `{"type":"object"}`, ExitFindings, "capability demo.list schema is"},
		{"manifest changed", func(t *testing.T, dir string) {
			path := filepath.Join(dir, "sat.yaml")
			data, _ := os.ReadFile(path)
			if err := os.WriteFile(path, []byte(strings.Replace(string(data), "eq: alpha", "eq: beta", 1)), 0o644); err != nil {
				t.Fatal(err)
			}
		}, listSchema, ExitFindings, "manifest_sha256 is"},
		{"invalid lock", func(t *testing.T, dir string) {
			if err := os.WriteFile(filepath.Join(dir, "sat.lock"), []byte(`{"lockfile_version":1}`), 0o644); err != nil {
				t.Fatal(err)
			}
		}, listSchema, ExitFindings, "is invalid"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			dir := satDir(t, demoSat)
			ta := newTestApp(t)
			ta.answer("docker run", demoCapabilities(t))
			if code := ta.run("lock", dir, "--image", "img"); code != ExitOK {
				t.Fatalf("lock exit = %d: %s", code, ta.stderr)
			}
			if tt.before != nil {
				tt.before(t, dir)
			}
			before, _ := os.ReadFile(filepath.Join(dir, "sat.lock"))
			ta = newTestApp(t)
			ta.answer("docker run", capabilitiesJSON(t, map[string]string{"demo.list": tt.schema, "demo.create": createSchema}))
			if code := ta.run("lock", dir, "--image", "img", "--check"); code != tt.code {
				t.Fatalf("exit = %d, want %d: %s%s", code, tt.code, ta.stdout, ta.stderr)
			}
			if !strings.Contains(ta.stdout.String(), tt.want) {
				t.Fatalf("stdout = %s, want %q", ta.stdout, tt.want)
			}
			after, _ := os.ReadFile(filepath.Join(dir, "sat.lock"))
			if string(before) != string(after) {
				t.Fatal("--check changed sat.lock")
			}
		})
	}
}

func TestLockRejectsImageThatIsAFlag(t *testing.T) {
	ta := newTestApp(t)
	if code := ta.run("lock", satDir(t, demoSat), "--image=--privileged"); code != ExitError {
		t.Fatalf("exit = %d", code)
	}
	if len(ta.runner.calls) > 0 {
		t.Fatalf("ran %s", ta.runner.calls[0])
	}
}
