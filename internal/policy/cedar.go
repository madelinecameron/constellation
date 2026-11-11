package policy

import (
	"encoding/json"
	"maps"
	"math"
	"regexp"
	"slices"
	"strings"

	"github.com/cedar-policy/cedar-go"

	"github.com/madelinecameron/constellation/internal/manifest"
	"github.com/madelinecameron/constellation/internal/parampolicy"
)

var identifier = regexp.MustCompile(`^[A-Za-z_][A-Za-z0-9_]*$`)

// splitPins sorts a capability's pins into those Cedar can evaluate and those
// left to the Go checker.
func splitPins(c manifest.Capability) *tool {
	t := &tool{capability: c, cedarPins: map[string]map[string]any{}, goPins: map[string]any{}}
	for name, raw := range c.Pins {
		node, _ := raw.(map[string]any)
		if !identifier.MatchString(name) || !parampolicy.IsLeaf(node) {
			t.goPins[name] = raw
			continue
		}
		cedarOps, goOps := map[string]any{}, map[string]any{}
		for op, operand := range node {
			if cedarExpressible(op, operand) {
				cedarOps[op] = operand
			} else {
				goOps[op] = operand
			}
		}
		if len(cedarOps) > 0 {
			t.cedarPins[name] = cedarOps
		}
		if len(goOps) > 0 {
			t.goPins[name] = goOps
		}
	}
	return t
}

// cedarExpressible reports whether Cedar can evaluate a pin. Only the
// allowlist operators qualify: Cedar compares types strictly, which denies a
// "5" against in: [5] but would let "5" past notIn: [5].
func cedarExpressible(op string, operand any) bool {
	switch op {
	case "eq":
		_, ok := cedarValue(operand)
		return ok
	case "in":
		list, ok := operand.([]any)
		if !ok {
			return false
		}
		for _, v := range list {
			if _, ok := cedarValue(v); !ok {
				return false
			}
		}
		return true
	}
	return false
}

// cedarValue converts a decoded JSON scalar to a Cedar value. Only strings,
// booleans and integers in the Long range convert.
func cedarValue(v any) (cedar.Value, bool) {
	switch v := v.(type) {
	case string:
		return cedar.String(v), true
	case bool:
		return cedar.Boolean(v), true
	case json.Number, float64, int, int64:
		n, ok := parampolicy.Number(v)
		if !ok || !n.IsInt() || !n.Num().IsInt64() {
			return nil, false
		}
		i := n.Num().Int64()
		if i == math.MinInt64 {
			return nil, false
		}
		return cedar.Long(i), true
	}
	return nil, false
}

func writePermit(b *strings.Builder, t *tool) {
	c := t.capability
	b.WriteString("@id(" + literal(c.Name) + ")\n")
	b.WriteString("@effect(" + literal(string(c.Effect)) + ")\n")
	if c.RequireApproval {
		b.WriteString("@requireApproval(\"true\")\n")
	}
	b.WriteString("permit (\n  principal,\n  action == Action::\"call_tool\",\n")
	b.WriteString("  resource == Tool::" + literal(c.Name) + "\n)")

	var conds []string
	for _, name := range slices.Sorted(maps.Keys(t.cedarPins)) {
		ops := t.cedarPins[name]
		arg := "context.arg_" + name
		for _, op := range slices.Sorted(maps.Keys(ops)) {
			var cond string
			switch op {
			case "eq":
				cond = arg + " == " + valueLiteral(ops[op])
			case "in":
				cond = setLiteral(ops[op].([]any)) + ".contains(" + arg + ")"
			}
			conds = append(conds, "(!(context has arg_"+name+") || "+cond+")")
		}
	}
	if len(conds) > 0 {
		b.WriteString("\nwhen {\n  " + strings.Join(conds, " &&\n  ") + "\n}")
	}
	b.WriteString(";\n")
}

func literal(s string) string { return string(cedar.String(s).MarshalCedar()) }

func valueLiteral(v any) string {
	cv, _ := cedarValue(v)
	return string(cv.MarshalCedar())
}

func setLiteral(list []any) string {
	parts := make([]string, len(list))
	for i, v := range list {
		parts[i] = valueLiteral(v)
	}
	return "[" + strings.Join(parts, ", ") + "]"
}
