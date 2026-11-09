package manifest

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const pinYAML = `
name: demo
version: 1.0.0
connector: {svc: svc-email, name: connector-gmail, provider: gmail, image: i}
capabilities:
  - name: gmail.list_messages
    effect: read
    pins:
      v: {%s}
`

func parsePin(t *testing.T, pin string) (any, error) {
	t.Helper()
	m, err := Parse([]byte(strings.Replace(pinYAML, "%s", pin, 1)))
	if err != nil {
		return nil, err
	}
	return m.Capabilities[0].Pins["v"], nil
}

func TestParseReadsScalarsAsYAML12(t *testing.T) {
	tests := []struct {
		pin  string
		want string
	}{
		{"notIn: [no, off, y, yes, on, NO]", `{"notIn":["no","off","y","yes","on","NO"]}`},
		{"eq: true", `{"eq":true}`},
		{"eq: !!str 5", `{"eq":"5"}`},
		{"eq: ~", `{"eq":null}`},
		{"eq: 2026-01-01", `{"eq":"2026-01-01"}`},
		{"eq: '017'", `{"eq":"017"}`},
		{"lte: 99999999999999999999", `{"lte":99999999999999999999}`},
		{"lte: 1.50", `{"lte":1.50}`},
		{"gte: -2e3", `{"gte":-2e3}`},
	}
	for _, tt := range tests {
		t.Run(tt.pin, func(t *testing.T) {
			got, err := parsePin(t, tt.pin)
			if err != nil {
				t.Fatal(err)
			}
			b, _ := json.Marshal(got)
			if string(b) != tt.want {
				t.Fatalf("got %s, want %s", b, tt.want)
			}
		})
	}
}

func TestParseRejectsAmbiguousNumbers(t *testing.T) {
	for _, pin := range []string{"eq: 0x10", "eq: 0o17", "eq: 017", "eq: 1_000", "lte: .inf", "lte: .nan", "eq: +1", "eq: True", "eq: !!binary aGk="} {
		if v, err := parsePin(t, pin); err == nil {
			t.Errorf("%s parsed as %#v", pin, v)
		}
	}
}

func TestParseRejectsAmbiguousDocuments(t *testing.T) {
	tests := map[string]string{
		"duplicate pin":       strings.Replace(pinYAML, "%s", "in: [a]}\n      v: {in: [b]", 1),
		"duplicate top level": validYAML + "capabilities: [{name: gmail.send, effect: write}]\n",
		"case variant field":  strings.Replace(validYAML, "    effect: read\n", "    effect: read\n    Effect: destructive\n", 1),
		"capitalised field":   strings.Replace(validYAML, "name: demo", "Name: demo", 1),
		"second document":     validYAML + "---\nname: other\n",
		"alias":               strings.Replace(validYAML, "remove_labels: {in: [INBOX]}", "remove_labels: &p {in: [INBOX]}\n      add_labels: *p", 1),
		"merge key":           strings.Replace(validYAML, "remove_labels: {in: [INBOX]}", "remove_labels: {<<: {in: [INBOX]}}", 1),
		"custom tag":          strings.Replace(validYAML, "{in: [INBOX]}", "{in: [!secret INBOX]}", 1),
		"non-string key":      strings.Replace(validYAML, "remove_labels:", "1:", 1),
		"empty document":      "",
	}
	for name, doc := range tests {
		t.Run(name, func(t *testing.T) {
			if _, err := Parse([]byte(doc)); err == nil {
				t.Fatal("parsed")
			}
		})
	}
}

func TestLoadLockRejectsAmbiguousJSON(t *testing.T) {
	m, err := Parse([]byte(validYAML))
	if err != nil {
		t.Fatal(err)
	}
	data, err := testLock(t, m).Marshal()
	if err != nil {
		t.Fatal(err)
	}
	sum, err := m.SHA256()
	if err != nil {
		t.Fatal(err)
	}
	field := `"manifest_sha256": "` + sum + `",`
	other := `"manifest_sha256": "` + strings.Repeat("f", 64) + `",`
	for name, doc := range map[string]string{
		"duplicate key": strings.Replace(string(data), field, field+other, 1),
		"case variant":  strings.Replace(string(data), field, field+strings.Replace(other, "manifest_sha256", "Manifest_SHA256", 1), 1),
	} {
		t.Run(name, func(t *testing.T) {
			if doc == string(data) {
				t.Fatal("test document unchanged")
			}
			path := filepath.Join(t.TempDir(), "sat.lock")
			if err := os.WriteFile(path, []byte(doc), 0o644); err != nil {
				t.Fatal(err)
			}
			if l, err := LoadLock(path); err == nil {
				t.Fatalf("loaded manifest_sha256 %s", l.ManifestSHA256)
			}
		})
	}
}
