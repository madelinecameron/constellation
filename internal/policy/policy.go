// Package policy decides whether a sat may run a tool call.
//
// A manifest compiles to Cedar text in the shape ToolHive uses: any
// principal, Action::"call_tool", resource Tool::"<capability>", and the call's
// top-level scalar arguments in the context as arg_<name>. Every declared
// capability gets one permit; anything else is denied by Cedar's default.
//
// Cedar carries the eq, in and notIn pins on top-level arguments. Every other
// pin (present, lte, gte, minLength, maxLength, matches, nested arguments) is
// checked in Go after Cedar allows the call, as is any Cedar pin whose
// argument is not a string, boolean or integer at call time.
package policy

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"regexp"
	"strings"

	"github.com/cedar-policy/cedar-go"

	"github.com/clawband/constellation/internal/manifest"
)

var (
	actionCallTool = cedar.NewEntityUID("Action", "call_tool")
	principalAny   = cedar.NewEntityUID("Client", "anonymous")
)

// Decision is the outcome of evaluating one tool call.
type Decision struct {
	Allowed bool
	// RequireApproval is set on allowed calls to capabilities declared with
	// requireApproval.
	RequireApproval bool
	// Reasons explains a denial.
	Reasons []string
}

// Policy is a compiled manifest.
type Policy struct {
	text   string
	set    *cedar.PolicySet
	tools  map[string]*tool
	regexp map[string]*regexp.Regexp
}

type tool struct {
	capability manifest.Capability
	// cedarPins are the top-level eq/in/notIn pins Cedar evaluates, keyed by
	// argument name.
	cedarPins map[string]map[string]any
	// goPins are the remaining pins in parampolicy form.
	goPins map[string]any
}

// Compile validates m and builds its policy.
func Compile(m *manifest.Manifest) (*Policy, error) {
	if err := m.Validate(); err != nil {
		return nil, err
	}
	p := &Policy{tools: map[string]*tool{}, regexp: map[string]*regexp.Regexp{}}
	var text strings.Builder
	for i, c := range m.Capabilities {
		t := splitPins(c)
		p.tools[c.Name] = t
		if err := p.compileRegexps(t.goPins); err != nil {
			return nil, fmt.Errorf("capability %s: %w", c.Name, err)
		}
		if i > 0 {
			text.WriteString("\n")
		}
		writePermit(&text, t)
	}
	p.text = text.String()
	set, err := cedar.NewPolicySetFromBytes("sat.cedar", []byte(p.text))
	if err != nil {
		return nil, fmt.Errorf("compiling cedar policy: %w", err)
	}
	p.set = set
	return p, nil
}

// Cedar returns the policy as Cedar text.
func (p *Policy) Cedar() string { return p.text }

// Evaluate decides whether the tool may be called with args, a JSON object.
// Empty or null args mean no arguments. The error is set only when args is
// not a JSON object.
func (p *Policy) Evaluate(toolName string, args json.RawMessage) (Decision, error) {
	params, err := decodeArgs(args)
	if err != nil {
		return Decision{}, err
	}
	context := cedar.RecordMap{}
	for name, value := range params {
		if !identifier.MatchString(name) {
			continue
		}
		if v, ok := cedarValue(value); ok {
			context[cedar.String("arg_"+name)] = v
		}
	}
	req := cedar.Request{
		Principal: principalAny,
		Action:    actionCallTool,
		Resource:  cedar.NewEntityUID("Tool", cedar.String(toolName)),
		Context:   cedar.NewRecord(context),
	}
	decision, diag := cedar.Authorize(p.set, cedar.EntityMap{}, req)

	t, declared := p.tools[toolName]
	if !declared {
		return Decision{Reasons: []string{fmt.Sprintf("tool %q is not declared by this sat", toolName)}}, nil
	}
	if decision != cedar.Allow {
		reasons := p.check(params, cedarPinsAsPolicy(t.cedarPins))
		for _, e := range diag.Errors {
			reasons = append(reasons, "cedar: "+e.Message)
		}
		if len(reasons) == 0 {
			reasons = []string{fmt.Sprintf("call to %q denied by policy", toolName)}
		}
		return Decision{Reasons: reasons}, nil
	}

	pins := t.goPins
	if fallback := uncarried(t.cedarPins, params, context); len(fallback) > 0 {
		pins = mergePins(pins, fallback)
	}
	if reasons := p.check(params, pins); len(reasons) > 0 {
		return Decision{Reasons: reasons}, nil
	}
	return Decision{Allowed: true, RequireApproval: t.capability.RequireApproval}, nil
}

func decodeArgs(raw json.RawMessage) (map[string]any, error) {
	if len(bytes.TrimSpace(raw)) == 0 {
		return map[string]any{}, nil
	}
	dec := json.NewDecoder(bytes.NewReader(raw))
	dec.UseNumber()
	var params map[string]any
	if err := dec.Decode(&params); err != nil {
		return nil, fmt.Errorf("arguments must be a JSON object: %w", err)
	}
	if _, err := dec.Token(); err != io.EOF {
		return nil, fmt.Errorf("arguments must be a single JSON object")
	}
	if params == nil {
		params = map[string]any{}
	}
	return params, nil
}

// uncarried returns the Cedar pins whose argument was supplied but could not
// be put in the Cedar context, so Cedar treated it as absent.
func uncarried(cedarPins map[string]map[string]any, params map[string]any, context cedar.RecordMap) map[string]any {
	out := map[string]any{}
	for name, ops := range cedarPins {
		if _, supplied := params[name]; !supplied {
			continue
		}
		if _, carried := context[cedar.String("arg_"+name)]; carried {
			continue
		}
		out[name] = toAny(ops)
	}
	return out
}

func cedarPinsAsPolicy(cedarPins map[string]map[string]any) map[string]any {
	out := make(map[string]any, len(cedarPins))
	for name, ops := range cedarPins {
		out[name] = toAny(ops)
	}
	return out
}

func toAny(ops map[string]any) map[string]any {
	out := make(map[string]any, len(ops))
	for k, v := range ops {
		out[k] = v
	}
	return out
}

func mergePins(a, b map[string]any) map[string]any {
	out := make(map[string]any, len(a)+len(b))
	for k, v := range a {
		out[k] = v
	}
	for k, v := range b {
		if existing, ok := out[k].(map[string]any); ok {
			merged := toAny(existing)
			for op, operand := range v.(map[string]any) {
				merged[op] = operand
			}
			out[k] = merged
			continue
		}
		out[k] = v
	}
	return out
}
