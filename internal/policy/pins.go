package policy

import (
	"fmt"
	"maps"
	"math/big"
	"reflect"
	"regexp"
	"slices"
	"strings"
	"unicode"
	"unicode/utf8"

	"golang.org/x/text/cases"
	"golang.org/x/text/unicode/norm"

	"github.com/clawband/constellation/internal/parampolicy"
)

func (p *Policy) compileRegexps(pins map[string]any) error {
	for name, raw := range pins {
		node, _ := raw.(map[string]any)
		if !parampolicy.IsLeaf(node) {
			if err := p.compileRegexps(node); err != nil {
				return err
			}
			continue
		}
		pattern, ok := node["matches"].(string)
		if !ok {
			continue
		}
		re, err := regexp.Compile(pattern)
		if err != nil {
			return fmt.Errorf("pin %s: %w", name, err)
		}
		p.regexp[pattern] = re
	}
	return nil
}

// finding is one violated pin and the reason given for it. Reasons name the
// parameter and the rule but never the argument's value, so a denial can be
// logged without leaking what the agent sent.
type finding struct {
	Violation
	reason string
}

// check applies parampolicy-form pins to params and returns every violation.
// A pin on an argument that was not supplied passes unless it says
// present: required; nested pins on a missing object are still checked so
// their present: required leaves fire.
func (p *Policy) check(params map[string]any, pins map[string]any) []finding {
	return p.checkAt(params, pins, "")
}

func (p *Policy) checkAt(params map[string]any, pins map[string]any, prefix string) []finding {
	var found []finding
	for _, name := range slices.Sorted(maps.Keys(pins)) {
		node, ok := pins[name].(map[string]any)
		if !ok {
			continue
		}
		path := name
		if prefix != "" {
			path = prefix + "." + name
		}
		value, supplied := params[name]
		leaf := parampolicy.IsLeaf(node)
		switch {
		case !supplied && leaf:
			if node["present"] == "required" {
				found = append(found, violated(path, "present", "required by policy"))
			}
		case !supplied:
			found = append(found, p.checkAt(map[string]any{}, node, path)...)
		case !leaf:
			sub, ok := value.(map[string]any)
			if !ok {
				found = append(found, violated(path, "object", "must be an object"))
				continue
			}
			found = append(found, p.checkAt(sub, node, path)...)
		default:
			found = append(found, p.checkLeaf(path, value, node)...)
		}
	}
	return found
}

func violated(path, rule, format string, args ...any) finding {
	return finding{
		Violation: Violation{Param: path, Rule: rule},
		reason:    fmt.Sprintf("parameter %s: %s", path, fmt.Sprintf(format, args...)),
	}
}

// checkLeaf checks value against a leaf's operators. Messages may quote the
// policy's operands but never value; notIn quotes neither, since a blocked
// operand is what value matched.
func (p *Policy) checkLeaf(path string, value any, ops map[string]any) []finding {
	var found []finding
	for _, op := range slices.Sorted(maps.Keys(ops)) {
		operand := ops[op]
		fail := func(format string, args ...any) {
			found = append(found, violated(path, op, format, args...))
		}
		switch op {
		case "present":
			switch operand {
			case "required":
				if value == nil {
					fail("must not be null")
				}
			case "forbidden":
				fail("forbidden by policy")
			}

		case "in":
			list, _ := operand.([]any)
			for _, v := range elements(value) {
				if !slices.ContainsFunc(list, func(allowed any) bool { return pinEqual(allowed, v) }) {
					fail("value not in allowed list")
					break
				}
			}

		case "notIn":
			list, _ := operand.([]any)
			blocked := make([]any, len(list))
			for i, b := range list {
				blocked[i] = denyValue(b)
			}
			for _, v := range leaves(value) {
				key := denyValue(v)
				if slices.ContainsFunc(blocked, func(b any) bool { return denyEqual(b, key) }) {
					fail("value in blocked list")
					break
				}
			}

		case "eq":
			if !pinEqual(value, operand) {
				fail("must equal %v", operand)
			}

		case "lte", "gte":
			n, ok := parampolicy.Number(value)
			limit, ok2 := parampolicy.Number(operand)
			switch {
			case !ok || !ok2:
				fail("must be a finite decimal number")
			case op == "lte" && n.Cmp(limit) > 0:
				fail("must be <= %v", operand)
			case op == "gte" && n.Cmp(limit) < 0:
				fail("must be >= %v", operand)
			}

		case "minLength", "maxLength":
			s, ok := value.(string)
			limit, ok2 := parampolicy.Number(operand)
			if !ok || !ok2 {
				fail("must be a string")
				continue
			}
			length := big.NewRat(int64(utf8.RuneCountInString(s)), 1)
			if op == "minLength" && length.Cmp(limit) < 0 {
				fail("must be at least %v characters", operand)
			}
			if op == "maxLength" && length.Cmp(limit) > 0 {
				fail("exceeds max length of %v", operand)
			}

		case "matches":
			s, ok := value.(string)
			pattern, _ := operand.(string)
			re := p.regexp[pattern]
			switch {
			case !ok:
				fail("must be a string")
			case re == nil:
				fail("has invalid regex pattern")
			case !re.MatchString(s):
				fail("does not match pattern %s", pattern)
			}
		}
	}
	return found
}

// elements returns the items of an array argument, or the value itself, so
// in pins apply to every item of a list argument.
func elements(value any) []any {
	if list, ok := value.([]any); ok {
		return list
	}
	return []any{value}
}

// leaves returns every scalar and object key inside value, descending
// through arrays and objects, so nesting a blocked value cannot hide it from
// notIn. Keys count because connectors may iterate an object as its keys:
// Python's list({"TRASH": 1}) is ["TRASH"].
func leaves(value any) []any {
	return appendLeaves(nil, value)
}

func appendLeaves(out []any, value any) []any {
	switch v := value.(type) {
	case []any:
		for _, item := range v {
			out = appendLeaves(out, item)
		}
		return out
	case map[string]any:
		for _, key := range slices.Sorted(maps.Keys(v)) {
			out = appendLeaves(append(out, key), v[key])
		}
		return out
	}
	return append(out, value)
}

func pinEqual(a, b any) bool {
	_, aString := a.(string)
	_, bString := b.(string)
	if !aString && !bString {
		an, aok := parampolicy.Number(a)
		bn, bok := parampolicy.Number(b)
		if aok && bok {
			return an.Cmp(bn) == 0
		}
	}
	return reflect.DeepEqual(a, b)
}

// NotInEqual reports whether a notIn pin blocking a also blocks b.
func NotInEqual(a, b any) bool {
	return denyEqual(denyValue(a), denyValue(b))
}

// denyEqual compares values already in denyValue form.
func denyEqual(a, b any) bool {
	return pinEqual(a, b) || numericEqual(a, b)
}

// denyValue is the form notIn compares values in. Strings become their
// denyKeys, so a denylist also catches case, compatibility and
// invisible-character variants of a blocked string, and a number written in
// any script's decimal digits matches the number.
func denyValue(v any) any {
	if s, ok := v.(string); ok {
		return denyKey(s)
	}
	return v
}

// denyKey approximates Unicode NFKC_Casefold: NFKC normalisation, full case
// folding and removal of default-ignorable code points. It also rewrites
// every decimal digit as its ASCII digit, since Python's int and float
// accept digits from any script: int("١٢٣") is 123.
func denyKey(s string) string {
	s = strings.Map(func(r rune) rune {
		if unicode.In(r, unicode.Cf, unicode.Variation_Selector, unicode.Other_Default_Ignorable_Code_Point) {
			return -1
		}
		if d, ok := digitValue(r); ok {
			return '0' + d
		}
		return r
	}, norm.NFKC.String(s))
	return norm.NFKC.String(cases.Fold().String(s))
}

// digitValue returns the value of a Unicode decimal digit (category Nd).
// Unicode encodes every Nd digit in a contiguous run from 0 to 9, and Go's
// table stores each range as whole runs, so the offset into a range gives
// the value.
func digitValue(r rune) (rune, bool) {
	if r < 0x80 || !unicode.Is(unicode.Nd, r) {
		return 0, false
	}
	for _, rg := range unicode.Nd.R16 {
		if rune(rg.Lo) <= r && r <= rune(rg.Hi) {
			return (r - rune(rg.Lo)) % 10, true
		}
	}
	for _, rg := range unicode.Nd.R32 {
		if rune(rg.Lo) <= r && r <= rune(rg.Hi) {
			return (r - rune(rg.Lo)) % 10, true
		}
	}
	return 0, false
}

// numericEqual compares numbers whether they are written as JSON numbers or
// decimal strings, since connectors commonly accept either.
func numericEqual(a, b any) bool {
	an, aok := parampolicy.Number(a)
	bn, bok := parampolicy.Number(b)
	return aok && bok && an.Cmp(bn) == 0
}
