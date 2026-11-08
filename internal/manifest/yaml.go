package manifest

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"regexp"

	"go.yaml.in/yaml/v3"
)

var jsonNumber = regexp.MustCompile(`^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?$`)

// yamlToJSON converts a single YAML document to JSON. Scalars resolve by YAML
// 1.2, so no, off and yes stay strings. Numbers keep their written digits and
// must be plain decimals. Duplicate keys, non-string keys, aliases, merge keys
// and custom tags are rejected, since each lets a reviewer read the document
// differently from the parser.
func yamlToJSON(data []byte) ([]byte, error) {
	dec := yaml.NewDecoder(bytes.NewReader(data))
	var doc yaml.Node
	if err := dec.Decode(&doc); err != nil {
		if errors.Is(err, io.EOF) {
			return nil, fmt.Errorf("empty document")
		}
		return nil, err
	}
	var extra yaml.Node
	if err := dec.Decode(&extra); !errors.Is(err, io.EOF) {
		return nil, fmt.Errorf("only one YAML document is allowed")
	}
	if len(doc.Content) != 1 {
		return nil, fmt.Errorf("empty document")
	}
	value, err := yamlValue(doc.Content[0])
	if err != nil {
		return nil, err
	}
	return json.Marshal(value)
}

func yamlValue(n *yaml.Node) (any, error) {
	switch n.Kind {
	case yaml.MappingNode:
		obj := make(map[string]any, len(n.Content)/2)
		for i := 0; i < len(n.Content); i += 2 {
			k := n.Content[i]
			if k.ShortTag() == "!!merge" {
				return nil, fmt.Errorf("line %d: merge keys are not supported", k.Line)
			}
			if k.Kind != yaml.ScalarNode || k.ShortTag() != "!!str" {
				return nil, fmt.Errorf("line %d: key %q must be a string; quote it", k.Line, k.Value)
			}
			if _, dup := obj[k.Value]; dup {
				return nil, fmt.Errorf("line %d: duplicate key %q", k.Line, k.Value)
			}
			v, err := yamlValue(n.Content[i+1])
			if err != nil {
				return nil, err
			}
			obj[k.Value] = v
		}
		return obj, nil
	case yaml.SequenceNode:
		list := make([]any, len(n.Content))
		for i, c := range n.Content {
			v, err := yamlValue(c)
			if err != nil {
				return nil, err
			}
			list[i] = v
		}
		return list, nil
	case yaml.ScalarNode:
		switch n.ShortTag() {
		case "!!str", "!!timestamp":
			return n.Value, nil
		case "!!bool":
			return n.Value == "true", validBool(n)
		case "!!null":
			return nil, nil
		case "!!int", "!!float":
			if !jsonNumber.MatchString(n.Value) {
				return nil, fmt.Errorf("line %d: number %s must be a plain decimal; quote it if it is a string", n.Line, n.Value)
			}
			return json.Number(n.Value), nil
		}
		return nil, fmt.Errorf("line %d: tag %s is not supported", n.Line, n.Tag)
	case yaml.AliasNode:
		return nil, fmt.Errorf("line %d: aliases are not supported", n.Line)
	}
	return nil, fmt.Errorf("line %d: unsupported YAML node", n.Line)
}

func validBool(n *yaml.Node) error {
	if n.Value != "true" && n.Value != "false" {
		return fmt.Errorf("line %d: boolean %s must be written true or false", n.Line, n.Value)
	}
	return nil
}
