package manifest

import (
	"bytes"
	"encoding/json"
	"fmt"
	"maps"
	"slices"
	"strconv"

	"go.yaml.in/yaml/v3"
)

// MarshalYAML encodes the manifest as sat.yaml, with fields in the order
// the reference sats use. Parse reads the result back to an equal manifest.
func (m *Manifest) MarshalYAML() ([]byte, error) {
	doc := mapping()
	add(doc, "name", str(m.Name))
	add(doc, "version", str(m.Version))
	if m.Description != "" {
		d := str(m.Description)
		d.Style = yaml.FoldedStyle
		add(doc, "description", d)
	}

	conn := mapping()
	add(conn, "svc", str(m.Connector.Svc))
	add(conn, "name", str(m.Connector.Name))
	add(conn, "provider", str(m.Connector.Provider))
	add(conn, "image", str(m.Connector.Image))
	add(doc, "connector", conn)

	caps := &yaml.Node{Kind: yaml.SequenceNode}
	for _, c := range m.Capabilities {
		n := mapping()
		add(n, "name", str(c.Name))
		add(n, "effect", str(string(c.Effect)))
		if c.RequireApproval {
			add(n, "requireApproval", &yaml.Node{Kind: yaml.ScalarNode, Tag: "!!bool", Value: "true"})
		}
		if len(c.Pins) > 0 {
			pins, err := valueNode(c.Pins)
			if err != nil {
				return nil, fmt.Errorf("capability %s pins: %w", c.Name, err)
			}
			add(n, "pins", pins)
		}
		caps.Content = append(caps.Content, n)
	}
	add(doc, "capabilities", caps)

	if len(m.Credentials) > 0 {
		creds := &yaml.Node{Kind: yaml.SequenceNode}
		for _, c := range m.Credentials {
			n := mapping()
			add(n, "kind", str(string(c.Kind)))
			add(n, "provider", str(c.Provider))
			if len(c.Scopes) > 0 {
				add(n, "scopes", strList(c.Scopes))
			}
			creds.Content = append(creds.Content, n)
		}
		add(doc, "credentials", creds)
	}
	if len(m.Egress) > 0 {
		add(doc, "egress", strList(m.Egress))
	}
	if m.Limits != (Limits{}) {
		limits := mapping()
		if m.Limits.RatePerMinute != 0 {
			add(limits, "ratePerMinute", &yaml.Node{Kind: yaml.ScalarNode, Tag: "!!int", Value: strconv.Itoa(m.Limits.RatePerMinute)})
		}
		if m.Limits.Memory != "" {
			add(limits, "memory", str(m.Limits.Memory))
		}
		if m.Limits.CPU != "" {
			add(limits, "cpu", str(m.Limits.CPU))
		}
		add(doc, "limits", limits)
	}

	var buf bytes.Buffer
	enc := yaml.NewEncoder(&buf)
	enc.SetIndent(2)
	if err := enc.Encode(doc); err != nil {
		return nil, err
	}
	if err := enc.Close(); err != nil {
		return nil, err
	}
	return separateSections(buf.Bytes()), nil
}

func mapping() *yaml.Node { return &yaml.Node{Kind: yaml.MappingNode} }

func add(m *yaml.Node, key string, value *yaml.Node) {
	m.Content = append(m.Content, str(key), value)
}

func str(s string) *yaml.Node {
	return &yaml.Node{Kind: yaml.ScalarNode, Tag: "!!str", Value: s}
}

func strList(list []string) *yaml.Node {
	n := &yaml.Node{Kind: yaml.SequenceNode}
	for _, s := range list {
		n.Content = append(n.Content, str(s))
	}
	return n
}

// valueNode encodes a pin value. Numbers are written as written, so a
// json.Number keeps its digits and is read back as a number.
func valueNode(v any) (*yaml.Node, error) {
	switch v := v.(type) {
	case nil:
		return &yaml.Node{Kind: yaml.ScalarNode, Tag: "!!null", Value: "null"}, nil
	case string:
		return str(v), nil
	case bool:
		return &yaml.Node{Kind: yaml.ScalarNode, Tag: "!!bool", Value: strconv.FormatBool(v)}, nil
	case json.Number:
		tag := "!!int"
		if _, err := strconv.ParseInt(string(v), 10, 64); err != nil {
			tag = "!!float"
		}
		return &yaml.Node{Kind: yaml.ScalarNode, Tag: tag, Value: string(v)}, nil
	case int:
		return &yaml.Node{Kind: yaml.ScalarNode, Tag: "!!int", Value: strconv.Itoa(v)}, nil
	case []any:
		n := &yaml.Node{Kind: yaml.SequenceNode, Style: yaml.FlowStyle}
		for _, item := range v {
			c, err := valueNode(item)
			if err != nil {
				return nil, err
			}
			n.Content = append(n.Content, c)
		}
		return n, nil
	case map[string]any:
		n := mapping()
		for _, k := range slices.Sorted(maps.Keys(v)) {
			c, err := valueNode(v[k])
			if err != nil {
				return nil, err
			}
			add(n, k, c)
		}
		return n, nil
	}
	return nil, fmt.Errorf("unsupported value %T", v)
}

// separateSections puts a blank line before each top-level key after the
// description, as the reference sats do.
func separateSections(b []byte) []byte {
	lines := bytes.SplitAfter(b, []byte("\n"))
	var out bytes.Buffer
	for i, line := range lines {
		if i > 0 && len(line) > 0 && line[0] != ' ' && line[0] != '-' && line[0] != '\n' &&
			!bytes.HasPrefix(line, []byte("name:")) && !bytes.HasPrefix(line, []byte("version:")) && !bytes.HasPrefix(line, []byte("description:")) {
			out.WriteByte('\n')
		}
		out.Write(line)
	}
	return out.Bytes()
}
