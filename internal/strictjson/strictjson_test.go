package strictjson

import (
	"encoding/json"
	"strings"
	"testing"
)

type inner struct {
	Kind string `json:"kind"`
}

type outer struct {
	Name   string           `json:"name,omitempty"`
	Items  []inner          `json:"items"`
	ByName map[string]inner `json:"by_name"`
	Extra  map[string]any   `json:"extra"`
	Plain  string
	Hidden string `json:"-"`
}

func TestDecode(t *testing.T) {
	var v outer
	err := Decode([]byte(`{"name":"a","items":[{"kind":"x"}],"by_name":{"K":{"kind":"y"}},"extra":{"Any":1,"any":2.50},"Plain":"p"}`), &v)
	if err != nil {
		t.Fatal(err)
	}
	if v.Name != "a" || v.Items[0].Kind != "x" || v.ByName["K"].Kind != "y" || v.Extra["any"] != json.Number("2.50") || v.Plain != "p" {
		t.Fatalf("decoded %+v", v)
	}
}

func TestDecodeRejects(t *testing.T) {
	tests := map[string]string{
		"duplicate key":         `{"name":"a","name":"b"}`,
		"escaped duplicate key": `{"name":"a","name":"b"}`,
		"nested duplicate key":  `{"extra":{"x":[{"a":1,"a":2}]}}`,
		"case variant":          `{"Name":"a"}`,
		"nested case variant":   `{"items":[{"Kind":"x"}]}`,
		"case variant in map":   `{"by_name":{"k":{"KIND":"x"}}}`,
		"unknown field":         `{"colour":"blue"}`,
		"ignored field":         `{"Hidden":"x"}`,
		"trailing data":         `{} {}`,
		"truncated":             `{"name":`,
		"too deep":              strings.Repeat("[", 20000) + strings.Repeat("]", 20000),
	}
	for name, doc := range tests {
		t.Run(name, func(t *testing.T) {
			var v outer
			if err := Decode([]byte(doc), &v); err == nil {
				t.Fatalf("decoded %+v", v)
			}
		})
	}
}

func TestDecodeMapRejectsDuplicates(t *testing.T) {
	var v map[string]any
	if err := Decode([]byte(`{"a":"SENT","a":"INBOX"}`), &v); err == nil {
		t.Fatalf("decoded %v", v)
	}
	if err := Decode([]byte(`{"a":1,"A":2}`), &v); err != nil {
		t.Fatalf("map keys differing in case: %v", err)
	}
}
