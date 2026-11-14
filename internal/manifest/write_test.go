package manifest

import (
	"encoding/json"
	"os"
	"path/filepath"
	"reflect"
	"testing"
)

func TestMarshalYAMLRoundTripsReferenceSats(t *testing.T) {
	for _, sat := range []string{"calendar-scheduler", "github-issues", "gmail-triage"} {
		t.Run(sat, func(t *testing.T) {
			path := filepath.Join("..", "..", "sats", sat, "sat.yaml")
			data, err := os.ReadFile(path)
			if err != nil {
				t.Fatal(err)
			}
			want, err := Parse(data)
			if err != nil {
				t.Fatal(err)
			}
			out, err := want.MarshalYAML()
			if err != nil {
				t.Fatal(err)
			}
			got, err := Parse(out)
			if err != nil {
				t.Fatalf("parsing written manifest: %v\n%s", err, out)
			}
			if !reflect.DeepEqual(got, want) {
				t.Fatalf("round trip changed the manifest:\n%s", out)
			}
			wantSum, _ := want.SHA256()
			gotSum, _ := got.SHA256()
			if gotSum != wantSum {
				t.Fatalf("manifest hash changed from %s to %s", wantSum, gotSum)
			}
		})
	}
}

func TestMarshalYAMLKeepsPinValues(t *testing.T) {
	m := &Manifest{
		Name:      "pins",
		Version:   "0.1.0",
		Connector: Connector{Svc: "svc-x", Name: "connector-x", Provider: "x", Image: "x"},
		Capabilities: []Capability{{
			Name:   "x.do",
			Effect: EffectWrite,
			Pins: map[string]any{
				"id":     map[string]any{"in": []any{json.Number("12345678901234567890"), json.Number("1.5")}},
				"name":   map[string]any{"eq": "007"},
				"flag":   map[string]any{"eq": true},
				"nested": map[string]any{"inner": map[string]any{"present": "forbidden"}},
			},
		}},
	}
	out, err := m.MarshalYAML()
	if err != nil {
		t.Fatal(err)
	}
	got, err := Parse(out)
	if err != nil {
		t.Fatalf("%v\n%s", err, out)
	}
	if !reflect.DeepEqual(got.Capabilities[0].Pins, m.Capabilities[0].Pins) {
		t.Fatalf("pins changed:\n%s", out)
	}
}
