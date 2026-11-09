package strictjson

import (
	"encoding/json"
	"runtime"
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

type Base struct {
	ID   string `json:"id"`
	Note string `json:"note"`
}

type Meta struct {
	Owner string `json:"owner"`
}

type audit struct {
	By string `json:"by"`
}

type embedded struct {
	Base
	*Meta
	audit
	Tagged Base   `json:"tagged"`
	Note   string `json:"note"`
}

type Left struct {
	Dup string
}

type Right struct {
	Dup string
}

type conflicting struct {
	Left
	Right
}

type TaggedDup struct {
	Dup string `json:"Dup"`
}

type PlainDup struct {
	Dup string
}

type taggedWins struct {
	TaggedDup
	PlainDup
}

func TestDecodeEmbedded(t *testing.T) {
	var v embedded
	doc := `{"id":"1","owner":"o","by":"b","tagged":{"id":"2","note":"inner"},"note":"outer"}`
	if err := Decode([]byte(doc), &v); err != nil {
		t.Fatal(err)
	}
	if v.ID != "1" || v.Meta == nil || v.Owner != "o" || v.By != "b" || v.Tagged.ID != "2" || v.Tagged.Note != "inner" || v.Note != "outer" || v.Base.Note != "" {
		t.Fatalf("decoded %+v", v)
	}

	for name, doc := range map[string]string{
		"embedded struct name":     `{"Base":{"id":"1"}}`,
		"case variant of promoted": `{"ID":"1"}`,
		"unknown in tagged embed":  `{"tagged":{"owner":"o"}}`,
	} {
		t.Run(name, func(t *testing.T) {
			var v embedded
			if err := Decode([]byte(doc), &v); err == nil {
				t.Fatalf("decoded %+v", v)
			}
		})
	}
}

func TestDecodeEmbeddedConflicts(t *testing.T) {
	var c conflicting
	if err := Decode([]byte(`{"Dup":"x"}`), &c); err == nil {
		t.Fatalf("ambiguous promoted field decoded: %+v", c)
	}
	var w taggedWins
	if err := Decode([]byte(`{"Dup":"x"}`), &w); err != nil || w.TaggedDup.Dup != "x" {
		t.Fatalf("tagged field should win: %+v, %v", w, err)
	}
}

type selfDecoding struct {
	Fields map[string]string
}

func (s *selfDecoding) UnmarshalJSON(data []byte) error {
	return json.Unmarshal(data, &s.Fields)
}

func TestDecodeLeavesUnmarshalersAlone(t *testing.T) {
	var v struct {
		Custom selfDecoding `json:"custom"`
	}
	if err := Decode([]byte(`{"custom":{"anything":"x"}}`), &v); err != nil || v.Custom.Fields["anything"] != "x" {
		t.Fatalf("decoded %+v, %v", v, err)
	}
}

func TestDecodeErrorsNameThePath(t *testing.T) {
	tests := map[string]string{
		`{"extra":{"x":[1,{"a":1,"a":2}]}}`:     `$.extra.x[1]: duplicate key "a"`,
		`{"items":[{"kind":"x"},{"Kind":"y"}]}`: `$.items[1]: unknown field "Kind"`,
	}
	for doc, want := range tests {
		var v outer
		if err := Decode([]byte(doc), &v); err == nil || err.Error() != want {
			t.Errorf("Decode(%s) = %v, want %s", doc, err, want)
		}
	}
}

func TestDecodeBytesStayLinearInDepth(t *testing.T) {
	const depth, leaves = 5000, 20000
	doc := []byte(`{"a":` + strings.Repeat("[", depth) + strings.Repeat("1,", leaves) + "1" + strings.Repeat("]", depth) + "}")
	var before, after runtime.MemStats
	runtime.ReadMemStats(&before)
	var v map[string]any
	if err := Decode(doc, &v); err != nil {
		t.Fatal(err)
	}
	runtime.ReadMemStats(&after)
	if allocated := after.TotalAlloc - before.TotalAlloc; allocated > 1000*uint64(len(doc)) {
		t.Errorf("decoding %d bytes nested %d deep allocated %d bytes", len(doc), depth, allocated)
	}
}
