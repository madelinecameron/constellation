package satruntime

import (
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"net/url"
	"regexp"
	"slices"
	"strconv"
	"strings"

	"github.com/santhosh-tekuri/jsonschema/v6"
)

// inputSchema is a capability's parameter schema with its object schemas
// closed to properties they do not name, compiled as JSON Schema draft 7.
type inputSchema struct {
	// doc is the closed schema advertised in tools/list.
	doc      map[string]any
	compiled *jsonschema.Schema
}

// compileInputSchema prepares a connector's parameter_schema_json for
// validating tool arguments. Only draft 7 and local JSON pointer $refs are
// allowed, and formats are asserted, as in Constellation's execution handler.
// Object schemas are closed as closer describes, and the root is closed
// even if it names no properties. A root without a type becomes type
// object.
func compileInputSchema(name, raw string) (*inputSchema, error) {
	parsed, err := jsonschema.UnmarshalJSON(strings.NewReader(raw))
	if err != nil {
		return nil, fmt.Errorf("parameter schema is not JSON: %w", err)
	}
	doc, ok := parsed.(map[string]any)
	if !ok {
		return nil, errors.New("parameter schema must be an object")
	}
	if s, ok := doc["$schema"]; ok && !draft7.MatchString(fmt.Sprint(s)) {
		return nil, fmt.Errorf("parameter schema must be draft 7, not %v", s)
	}
	if err := localReferences(doc, true); err != nil {
		return nil, err
	}
	switch t := doc["type"]; t {
	case nil:
		doc["type"] = "object"
	case "object":
	default:
		return nil, fmt.Errorf("parameter schema type must be object, not %v", t)
	}
	c := &closer{root: doc}
	c.closeObject(doc, true)
	c.walk(doc)
	if c.unresolved != "" {
		return nil, fmt.Errorf("parameter schema reference %s does not resolve to a schema in the document", c.unresolved)
	}

	id := "sat:///capabilities/" + name + ".json"
	compiler := jsonschema.NewCompiler()
	compiler.DefaultDraft(jsonschema.Draft7)
	compiler.AssertFormat()
	compiler.UseLoader(noRemoteLoader{})
	if err := compiler.AddResource(id, doc); err != nil {
		return nil, fmt.Errorf("parameter schema: %w", err)
	}
	compiled, err := compiler.Compile(id)
	if err != nil {
		return nil, fmt.Errorf("parameter schema: %w", err)
	}
	return &inputSchema{doc: doc, compiled: compiled}, nil
}

var draft7 = regexp.MustCompile(`^https?://json-schema\.org/draft-07/schema#?$`)

type noRemoteLoader struct{}

func (noRemoteLoader) Load(url string) (any, error) {
	return nil, fmt.Errorf("parameter schema references must be local, not %s", url)
}

// localReferences rejects $refs that are not JSON pointers into the
// document and an $id below the root, which would change what they point
// to.
func localReferences(value any, root bool) error {
	switch node := value.(type) {
	case map[string]any:
		if ref, ok := node["$ref"].(string); ok && ref != "#" && !strings.HasPrefix(ref, "#/") {
			return errors.New("parameter schema references must be JSON pointers into the schema")
		}
		if _, ok := node["$id"].(string); ok && !root {
			return errors.New("parameter schema must not set $id below its root")
		}
		for _, child := range node {
			if err := localReferences(child, false); err != nil {
				return err
			}
		}
	case []any:
		for _, child := range node {
			if err := localReferences(child, false); err != nil {
				return err
			}
		}
	}
	return nil
}

// closer closes the object schemas in a draft 7 schema. An object schema
// names its properties in properties, in the subschemas that apply to the
// same instance (allOf, anyOf, oneOf, then, else and dependencies) and in
// the local schemas those $ref. Unless one of them lets other properties
// through with additionalProperties or patternProperties, the object
// allows only the names, by additionalProperties false or, when they are
// spread over subschemas, by propertyNames.
//
// Subschemas that apply to the same instance are not closed themselves,
// since each sees only part of the object's properties. Neither are if and
// not or anything below them: closing them changes which instances they
// match, which can loosen the schema.
type closer struct {
	root       map[string]any
	unresolved string
}

// walk closes the object schemas below node.
func (c *closer) walk(node map[string]any) {
	for key, child := range node {
		switch key {
		case "additionalItems", "additionalProperties", "contains":
			c.closeChild(child)
		case "items":
			if list, ok := child.([]any); ok {
				for _, item := range list {
					c.closeChild(item)
				}
			} else {
				c.closeChild(child)
			}
		case "properties", "patternProperties":
			schemas, _ := child.(map[string]any)
			for _, s := range schemas {
				c.closeChild(s)
			}
		case "allOf", "anyOf", "oneOf":
			list, _ := child.([]any)
			for _, item := range list {
				if s, ok := item.(map[string]any); ok {
					c.walk(s)
				}
			}
		case "then", "else":
			if s, ok := child.(map[string]any); ok {
				c.walk(s)
			}
		case "dependencies", "definitions", "$defs":
			schemas, _ := child.(map[string]any)
			for _, item := range schemas {
				if s, ok := item.(map[string]any); ok {
					c.walk(s)
				}
			}
		}
	}
}

func (c *closer) closeChild(value any) {
	if node, ok := value.(map[string]any); ok {
		c.closeObject(node, false)
		c.walk(node)
	}
}

// closeObject closes node if it is an object schema, or if it is the root.
func (c *closer) closeObject(node map[string]any, root bool) {
	names := map[string]bool{}
	open, named := c.shape(node, names, map[string]bool{})
	if open || !named && !root {
		return
	}
	if ref, ok := node["$ref"].(string); ok {
		// Keywords beside $ref are ignored in draft 7, so the $ref moves
		// into allOf for the closing keyword to apply.
		delete(node, "$ref")
		allOf, _ := node["allOf"].([]any)
		node["allOf"] = append([]any{map[string]any{"$ref": ref}}, allOf...)
	}
	if len(sameInstance(node)) == 0 || len(names) == 0 {
		node["additionalProperties"] = false
		return
	}
	enum := make([]any, 0, len(names))
	for _, n := range slices.Sorted(maps.Keys(names)) {
		enum = append(enum, n)
	}
	var only any = map[string]any{"enum": enum}
	if existing, ok := node["propertyNames"]; ok {
		only = map[string]any{"allOf": []any{existing, only}}
	}
	node["propertyNames"] = only
}

// shape adds the property names node allows to names and reports whether
// it lets others through and whether it names any.
func (c *closer) shape(node map[string]any, names, visiting map[string]bool) (open, named bool) {
	if ref, ok := node["$ref"].(string); ok {
		target, ok := c.resolve(ref)
		if !ok {
			c.unresolved = ref
			return false, false
		}
		if visiting[ref] {
			return false, false
		}
		visiting[ref] = true
		defer delete(visiting, ref)
		return c.shape(target, names, visiting)
	}
	if additional, ok := node["additionalProperties"]; ok && additional != false {
		open = true
	}
	if _, ok := node["patternProperties"]; ok {
		open = true
	}
	if props, ok := node["properties"].(map[string]any); ok {
		named = true
		for n := range props {
			names[n] = true
		}
	}
	for _, sub := range sameInstance(node) {
		o, n := c.shape(sub, names, visiting)
		open, named = open || o, named || n
	}
	return open, named
}

// sameInstance returns the subschemas of node that apply to the instance
// node does, other than if and not.
func sameInstance(node map[string]any) []map[string]any {
	var out []map[string]any
	for _, key := range []string{"allOf", "anyOf", "oneOf"} {
		list, _ := node[key].([]any)
		for _, item := range list {
			if s, ok := item.(map[string]any); ok {
				out = append(out, s)
			}
		}
	}
	for _, key := range []string{"then", "else"} {
		if s, ok := node[key].(map[string]any); ok {
			out = append(out, s)
		}
	}
	deps, _ := node["dependencies"].(map[string]any)
	for _, d := range deps {
		if s, ok := d.(map[string]any); ok {
			out = append(out, s)
		}
	}
	return out
}

// resolve follows a JSON pointer $ref from the root.
func (c *closer) resolve(ref string) (map[string]any, bool) {
	var cur any = c.root
	if pointer := strings.TrimPrefix(ref, "#"); pointer != "" {
		for _, token := range strings.Split(pointer[1:], "/") {
			token, err := url.PathUnescape(token)
			if err != nil {
				return nil, false
			}
			token = strings.NewReplacer("~1", "/", "~0", "~").Replace(token)
			switch node := cur.(type) {
			case map[string]any:
				cur = node[token]
			case []any:
				i, err := strconv.Atoi(token)
				if err != nil || i < 0 || i >= len(node) {
					return nil, false
				}
				cur = node[i]
			default:
				return nil, false
			}
		}
	}
	node, ok := cur.(map[string]any)
	return node, ok
}

// validate checks args, decoded with numbers as json.Number, against the
// schema. The error lists each failure as "location: message".
func (s *inputSchema) validate(args map[string]any) *schemaError {
	err := s.compiled.Validate(args)
	if err == nil {
		return nil
	}
	var verr *jsonschema.ValidationError
	if !errors.As(err, &verr) {
		return &schemaError{messages: []string{err.Error()}, keywords: []string{"(validation)"}}
	}
	out := &schemaError{}
	for _, unit := range verr.BasicOutput().Errors {
		if unit.Error == nil {
			continue
		}
		msg := unit.Error.String()
		if unit.InstanceLocation != "" {
			msg = unit.InstanceLocation + ": " + msg
		}
		out.messages = append(out.messages, msg)
		out.keywords = append(out.keywords, unit.KeywordLocation)
	}
	if len(out.messages) == 0 {
		out.messages = []string{"arguments do not match the input schema"}
		out.keywords = []string{"(root)"}
	}
	return out
}

// schemaError is a failed validation. messages may quote argument values
// and go to the caller; keywords are schema locations and are safe to log.
type schemaError struct {
	messages []string
	keywords []string
}

func (e *schemaError) Error() string { return strings.Join(e.messages, "; ") }

func (s *inputSchema) advertised() json.RawMessage {
	data, _ := json.Marshal(s.doc)
	return data
}
