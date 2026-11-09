// Package strictjson decodes JSON that must mean exactly one thing to every
// reader: duplicate object keys, struct fields matched only by case, unknown
// fields and trailing data are errors, and numbers decode as json.Number.
package strictjson

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"reflect"
	"strings"
	"unicode"
)

// Decode decodes a single JSON value from data into v.
func Decode(data []byte, v any) error {
	dec := json.NewDecoder(bytes.NewReader(data))
	dec.DisallowUnknownFields()
	dec.UseNumber()
	if err := dec.Decode(v); err != nil {
		return err
	}
	if _, err := dec.Token(); err != io.EOF {
		return fmt.Errorf("unexpected data after JSON value")
	}

	// The decode above bounds nesting depth, so these walks cannot recurse
	// without limit.
	tokens := json.NewDecoder(bytes.NewReader(data))
	tokens.UseNumber()
	if err := checkDuplicates(tokens, "$"); err != nil {
		return err
	}
	var generic any
	if err := json.Unmarshal(data, &generic); err != nil {
		return err
	}
	return checkFieldNames(generic, reflect.TypeOf(v), "$")
}

func checkDuplicates(dec *json.Decoder, path string) error {
	tok, err := dec.Token()
	if err != nil {
		return err
	}
	switch tok {
	case json.Delim('{'):
		seen := map[string]bool{}
		for dec.More() {
			tok, err := dec.Token()
			if err != nil {
				return err
			}
			key := tok.(string)
			if seen[key] {
				return fmt.Errorf("%s: duplicate key %q", path, key)
			}
			seen[key] = true
			if err := checkDuplicates(dec, path+"."+key); err != nil {
				return err
			}
		}
	case json.Delim('['):
		for i := 0; dec.More(); i++ {
			if err := checkDuplicates(dec, fmt.Sprintf("%s[%d]", path, i)); err != nil {
				return err
			}
		}
	default:
		return nil
	}
	_, err = dec.Token()
	return err
}

var unmarshalerType = reflect.TypeFor[json.Unmarshaler]()

// checkFieldNames rejects object keys that encoding/json matched to a struct
// field case-insensitively. Types that decode themselves are not checked.
func checkFieldNames(value any, t reflect.Type, path string) error {
	for t.Kind() == reflect.Pointer {
		t = t.Elem()
	}
	if reflect.PointerTo(t).Implements(unmarshalerType) {
		return nil
	}
	switch t.Kind() {
	case reflect.Struct:
		obj, _ := value.(map[string]any)
		fields := fieldTypes(t)
		for key, v := range obj {
			ft, ok := fields[key]
			if !ok {
				return fmt.Errorf("%s: unknown field %q", path, key)
			}
			if err := checkFieldNames(v, ft, path+"."+key); err != nil {
				return err
			}
		}
	case reflect.Slice, reflect.Array:
		list, _ := value.([]any)
		for i, v := range list {
			if err := checkFieldNames(v, t.Elem(), fmt.Sprintf("%s[%d]", path, i)); err != nil {
				return err
			}
		}
	case reflect.Map:
		obj, _ := value.(map[string]any)
		for key, v := range obj {
			if err := checkFieldNames(v, t.Elem(), path+"."+key); err != nil {
				return err
			}
		}
	}
	return nil
}

type field struct {
	name   string
	typ    reflect.Type
	depth  int
	tagged bool
}

// fieldTypes returns the JSON names of t's fields the way encoding/json
// sees them: untagged embedded structs are flattened breadth first, and a
// name promoted from several embedded structs goes to the shallowest field,
// then to the only tagged one, or else to none.
func fieldTypes(t reflect.Type) map[string]reflect.Type {
	var all []field
	var current []reflect.Type
	next := []reflect.Type{t}
	var count map[reflect.Type]int
	nextCount := map[reflect.Type]int{t: 1}
	visited := map[reflect.Type]bool{}
	for depth := 0; len(next) > 0; depth++ {
		current, next = next, current[:0]
		count, nextCount = nextCount, map[reflect.Type]int{}
		for _, st := range current {
			if visited[st] {
				continue
			}
			visited[st] = true
			for sf := range st.Fields() {
				if sf.Anonymous {
					et := sf.Type
					if et.Kind() == reflect.Pointer {
						et = et.Elem()
					}
					if !sf.IsExported() && et.Kind() != reflect.Struct {
						continue
					}
				} else if !sf.IsExported() {
					continue
				}
				tag := sf.Tag.Get("json")
				if tag == "-" {
					continue
				}
				name, _, _ := strings.Cut(tag, ",")
				if !isValidTag(name) {
					name = ""
				}
				ft := sf.Type
				if ft.Name() == "" && ft.Kind() == reflect.Pointer {
					ft = ft.Elem()
				}
				if name != "" || !sf.Anonymous || ft.Kind() != reflect.Struct {
					f := field{name: name, typ: sf.Type, depth: depth, tagged: name != ""}
					if f.name == "" {
						f.name = sf.Name
					}
					all = append(all, f)
					if count[st] > 1 {
						all = append(all, f)
					}
					continue
				}
				nextCount[ft]++
				if nextCount[ft] == 1 {
					next = append(next, ft)
				}
			}
		}
	}

	byName := map[string][]field{}
	for _, f := range all {
		byName[f.name] = append(byName[f.name], f)
	}
	fields := map[string]reflect.Type{}
	for name, candidates := range byName {
		if f, ok := dominantField(candidates); ok {
			fields[name] = f.typ
		}
	}
	return fields
}

func dominantField(fields []field) (field, bool) {
	minDepth := fields[0].depth
	for _, f := range fields {
		minDepth = min(minDepth, f.depth)
	}
	var shallow, tagged []field
	for _, f := range fields {
		if f.depth != minDepth {
			continue
		}
		shallow = append(shallow, f)
		if f.tagged {
			tagged = append(tagged, f)
		}
	}
	switch {
	case len(tagged) == 1:
		return tagged[0], true
	case len(tagged) == 0 && len(shallow) == 1:
		return shallow[0], true
	}
	return field{}, false
}

func isValidTag(s string) bool {
	if s == "" {
		return false
	}
	for _, c := range s {
		switch {
		case strings.ContainsRune("!#$%&()*+-./:;<=>?@[]^_{|}~ ", c):
		case !unicode.IsLetter(c) && !unicode.IsDigit(c):
			return false
		}
	}
	return true
}
