package satruntime

import (
	"encoding/json"
	"errors"
	"fmt"
	"strings"

	"github.com/santhosh-tekuri/jsonschema/v6"
)

// inputSchema is a capability's parameter schema with every object that
// lists its properties closed to others, compiled as JSON Schema draft 7.
type inputSchema struct {
	// doc is the closed schema advertised in tools/list.
	doc      map[string]any
	compiled *jsonschema.Schema
}

// compileInputSchema prepares a connector's parameter_schema_json for
// validating tool arguments. Only local $refs are allowed and formats are
// asserted, as in Clawband's execution handler. Objects that declare
// properties without additionalProperties or patternProperties get
// additionalProperties: false, and so does the root unless it opts out the
// same way. A root without a type becomes type object.
func compileInputSchema(name, raw string) (*inputSchema, error) {
	parsed, err := jsonschema.UnmarshalJSON(strings.NewReader(raw))
	if err != nil {
		return nil, fmt.Errorf("parameter schema is not JSON: %w", err)
	}
	doc, ok := parsed.(map[string]any)
	if !ok {
		return nil, errors.New("parameter schema must be an object")
	}
	if err := localReferences(doc); err != nil {
		return nil, err
	}
	switch t := doc["type"]; t {
	case nil:
		doc["type"] = "object"
	case "object":
	default:
		return nil, fmt.Errorf("parameter schema type must be object, not %v", t)
	}
	closeObjects(doc, false)
	if !opensProperties(doc) {
		doc["additionalProperties"] = false
	}

	url := "sat:///capabilities/" + name + ".json"
	c := jsonschema.NewCompiler()
	c.DefaultDraft(jsonschema.Draft7)
	c.AssertFormat()
	c.UseLoader(noRemoteLoader{})
	if err := c.AddResource(url, doc); err != nil {
		return nil, fmt.Errorf("parameter schema: %w", err)
	}
	compiled, err := c.Compile(url)
	if err != nil {
		return nil, fmt.Errorf("parameter schema: %w", err)
	}
	return &inputSchema{doc: doc, compiled: compiled}, nil
}

type noRemoteLoader struct{}

func (noRemoteLoader) Load(url string) (any, error) {
	return nil, fmt.Errorf("parameter schema references must be local, not %s", url)
}

func localReferences(value any) error {
	switch node := value.(type) {
	case map[string]any:
		if ref, ok := node["$ref"].(string); ok && !strings.HasPrefix(ref, "#") {
			return errors.New("parameter schema references must be local")
		}
		for _, child := range node {
			if err := localReferences(child); err != nil {
				return err
			}
		}
	case []any:
		for _, child := range node {
			if err := localReferences(child); err != nil {
				return err
			}
		}
	}
	return nil
}

func opensProperties(node map[string]any) bool {
	_, additional := node["additionalProperties"]
	_, pattern := node["patternProperties"]
	_, allOf := node["allOf"]
	return additional || pattern || allOf
}

// closeObjects walks the subschemas of a draft 7 schema. Members of allOf
// stay open because each sees only part of the object's properties.
func closeObjects(value any, inAllOf bool) {
	node, ok := value.(map[string]any)
	if !ok {
		return
	}
	if _, hasProps := node["properties"]; hasProps && !inAllOf && !opensProperties(node) {
		node["additionalProperties"] = false
	}
	for key, child := range node {
		switch key {
		case "additionalItems", "additionalProperties", "contains", "propertyNames", "not", "if", "then", "else":
			closeObjects(child, false)
		case "items":
			if list, ok := child.([]any); ok {
				for _, item := range list {
					closeObjects(item, false)
				}
			} else {
				closeObjects(child, false)
			}
		case "anyOf", "oneOf", "allOf":
			list, _ := child.([]any)
			for _, item := range list {
				closeObjects(item, key == "allOf")
			}
		case "properties", "patternProperties", "definitions", "dependencies":
			schemas, _ := child.(map[string]any)
			for _, s := range schemas {
				closeObjects(s, false)
			}
		}
	}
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
