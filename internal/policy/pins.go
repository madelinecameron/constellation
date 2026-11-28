package policy

import (
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"math"
	"math/big"
	"reflect"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"

	"golang.org/x/text/cases"
	"golang.org/x/text/unicode/norm"

	"github.com/madelinecameron/constellation/internal/parampolicy"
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
// present: required, or present: anyOf and no other argument at its level
// with present: anyOf was supplied either; nested pins on a missing object
// are still checked so their presence leaves fire.
func (p *Policy) check(params map[string]any, pins map[string]any) []finding {
	return p.checkAt(params, pins, "")
}

func (p *Policy) checkAt(params map[string]any, pins map[string]any, prefix string) []finding {
	var found []finding
	if f, ok := missingAnyOf(params, pins, prefix); ok {
		found = append(found, f)
	}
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

// missingAnyOf is the violation of the present: anyOf leaves in pins when
// params supplies none of their arguments.
func missingAnyOf(params map[string]any, pins map[string]any, prefix string) (finding, bool) {
	var group []string
	for _, name := range slices.Sorted(maps.Keys(pins)) {
		node, _ := pins[name].(map[string]any)
		if node["present"] != "anyOf" || !parampolicy.IsLeaf(node) {
			continue
		}
		if _, supplied := params[name]; supplied {
			return finding{}, false
		}
		if prefix != "" {
			name = prefix + "." + name
		}
		group = append(group, name)
	}
	if len(group) == 0 {
		return finding{}, false
	}
	return finding{
		Violation: Violation{Param: strings.Join(group, ","), Rule: "present"},
		reason:    fmt.Sprintf("parameters %s: one is required by policy", strings.Join(group, ", ")),
	}, true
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
			case "required", "anyOf":
				if list, ok := value.([]any); value == nil || ok && len(list) == 0 {
					fail("must not be null or empty")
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

		case "inFold":
			list, _ := operand.([]any)
			for _, v := range elements(value) {
				s, ok := v.(string)
				if !ok {
					fail("must be a string")
					break
				}
				if !slices.ContainsFunc(list, func(allowed any) bool {
					a, ok := allowed.(string)
					return ok && FoldEqual(a, s)
				}) {
					fail("value not in allowed list")
					break
				}
			}

		case "notIn":
			list, _ := operand.([]any)
			blocked := newDenySet(list)
			for _, v := range leaves(value) {
				if blocked.contains(v) {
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

// FoldEqual reports whether a and b are equal once ASCII letters are lower
// cased. Other characters must match exactly: the Kelvin sign does not
// equal k, nor long s equal s, as Unicode case folding would have it.
func FoldEqual(a, b string) bool {
	if len(a) != len(b) {
		return false
	}
	for i := range len(a) {
		if lowerASCII(a[i]) != lowerASCII(b[i]) {
			return false
		}
	}
	return true
}

func lowerASCII(c byte) byte {
	if 'A' <= c && c <= 'Z' {
		return c + 'a' - 'A'
	}
	return c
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
func denyEqual(a, b denyForm) bool {
	return pinEqual(a.value, b.value) || a.isNumber && b.isNumber && a.number.equal(b.number)
}

// denySet holds notIn entries keyed the way denyEqual compares them, so
// each value costs one lookup however long the list is. Arrays and objects
// are left out, since leaves never yields one for them to equal.
type denySet struct {
	keys   map[string]bool
	exact  map[string]bool
	floats map[float64]floatReach
	null   bool
}

func newDenySet(list []any) denySet {
	set := denySet{keys: map[string]bool{}, exact: map[string]bool{}, floats: map[float64]floatReach{}}
	for _, b := range list {
		d := denyValue(b)
		if d.isNumber {
			if d.number.exact != "" {
				set.exact[d.number.exact] = true
			}
			set.floats[d.number.float] = max(set.floats[d.number.float], d.number.reach())
		}
		switch v := d.value.(type) {
		case string:
			set.keys[v] = true
		case nil:
			set.null = true
		}
	}
	return set
}

func (s denySet) contains(v any) bool {
	d := denyValue(v)
	if d.isNumber && (s.exact[d.number.exact] || d.number.floatComparable(s.floats[d.number.float])) {
		return true
	}
	switch v := d.value.(type) {
	case string:
		return s.keys[v]
	case nil:
		return s.null
	}
	return false
}

// denyForm is the form notIn compares values in. Strings become their
// denyKeys, so a denylist also catches case, compatibility and
// invisible-character variants of a blocked string, and a number written in
// any script's decimal digits matches the number. Anything a connector
// could read as a number also carries that number.
type denyForm struct {
	value    any
	number   number
	isNumber bool
}

func denyValue(v any) denyForm {
	if s, ok := v.(string); ok {
		v = denyKey(s)
	}
	n, ok := pythonNumber(v)
	return denyForm{value: v, number: n, isNumber: ok}
}

// denyKey approximates Unicode NFKC_Casefold: NFKC normalisation, full case
// folding and removal of default-ignorable code points. It also rewrites
// every decimal digit as its ASCII digit, since Python's int and float
// accept digits from any script: int("١٢٣") is 123, and strips whitespace
// from both ends as Python's str.strip does.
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
	return strings.TrimFunc(norm.NFKC.String(cases.Fold().String(s)), isPythonSpace)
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

// number is a value as Python reads it. exact is its sign, significant
// digits and exponent, so equal decimals have equal exact forms; it is
// empty for infinities and exponents too large to hold. inexact marks a
// JSON number or a numeral with a fraction, exponent or infinity, which a
// connector may only ever hold as a float. long marks more than 15
// significant digits, more than float64 keeps distinct.
type number struct {
	exact   string
	float   float64
	inexact bool
	long    bool
}

// equal reports whether a connector could read n and o as the same number:
// they are equal decimals, or float rounds them to the same value and one
// of them may be read as a float. Two long digit strings that only round
// to the same float, such as Snowflake IDs, are different numbers.
func (n number) equal(o number) bool {
	return n.exact != "" && n.exact == o.exact || n.float == o.float && n.floatComparable(o.reach())
}

// floatReach says which numbers may match a number through its float64
// alone.
type floatReach int

const (
	reachInexact floatReach = iota + 1
	reachShort
	reachAll
)

func (n number) reach() floatReach {
	switch {
	case n.inexact:
		return reachAll
	case n.long:
		return reachInexact
	}
	return reachShort
}

// floatComparable reports whether n may match, through its float64, a
// number with the given reach. A zero reach matches nothing.
func (n number) floatComparable(reach floatReach) bool {
	return reach != 0 && (n.inexact || reach == reachAll || reach == reachShort && !n.long)
}

// pythonNumeral is the syntax Python's float and Decimal accept once
// surrounding whitespace is gone, which covers everything int accepts.
// Strings have been through denyKey, so their digits are ASCII, their
// letters lower case and their ends free of whitespace.
var (
	pythonNumeral  = regexp.MustCompile(`^([+-]?)(?:(\d(?:_?\d)*)(?:\.(\d(?:_?\d)*)?)?|\.(\d(?:_?\d)*))(?:e([+-]?\d(?:_?\d)*))?$`)
	pythonInfinity = regexp.MustCompile(`^[+-]?inf(?:inity)?$`)
)

// pythonNumber parses v in every form Python's int, float or Decimal
// accepts. Booleans are numbers too, since True == 1 in Python.
func pythonNumber(v any) (number, bool) {
	var s string
	inexact := true
	switch v := v.(type) {
	case bool:
		inexact = false
		s = "0"
		if v {
			s = "1"
		}
	case string:
		s = v
		inexact = strings.ContainsAny(s, ".eE")
	case json.Number:
		s = string(v)
	case float64:
		s = strconv.FormatFloat(v, 'g', -1, 64)
	case int:
		s = strconv.Itoa(v)
	case int64:
		s = strconv.FormatInt(v, 10)
	default:
		return number{}, false
	}
	if s == "" || !strings.ContainsRune("+-.0123456789iI", rune(s[0])) {
		return number{}, false
	}
	s = strings.ToLower(s)
	if pythonInfinity.MatchString(s) {
		f, _ := strconv.ParseFloat(s, 64)
		return number{float: f, inexact: true}, true
	}
	m := pythonNumeral.FindStringSubmatch(s)
	if m == nil {
		return number{}, false
	}
	sign, whole, fraction, exponent := m[1], m[2], m[3]+m[4], m[5]
	whole = strings.ReplaceAll(whole, "_", "")
	fraction = strings.ReplaceAll(fraction, "_", "")
	exponent = strings.ReplaceAll(exponent, "_", "")
	if exponent == "" {
		exponent = "0"
	}
	f, err := strconv.ParseFloat(sign+"0"+whole+"."+fraction+"0e"+exponent, 64)
	if err != nil && !errors.Is(err, strconv.ErrRange) {
		return number{}, false
	}
	return number{
		exact:   exactDecimal(sign, whole+fraction, len(fraction), exponent),
		float:   f,
		inexact: inexact,
		long:    len(strings.Trim(whole+fraction, "0")) > 15,
	}, true
}

// exactDecimal writes digits × 10^(exponent-scale) as its sign, digits
// without leading or trailing zeros, and exponent, or returns "" if the
// exponent does not fit in an int64.
func exactDecimal(sign, digits string, scale int, exponent string) string {
	e, err := strconv.ParseInt(exponent, 10, 64)
	if err != nil || e > math.MaxInt64/2 || e < math.MinInt64/2 {
		return ""
	}
	digits = strings.TrimLeft(digits, "0")
	trimmed := strings.TrimRight(digits, "0")
	if trimmed == "" {
		return "0"
	}
	e += int64(len(digits)-len(trimmed)) - int64(scale)
	if sign == "+" {
		sign = ""
	}
	return sign + trimmed + "e" + strconv.FormatInt(e, 10)
}

// isPythonSpace reports whether Python's str.isspace holds for r, which is
// what str.strip removes. Decimal also strips all of these from both ends
// of a numeral, int and float all but U+001C to U+001F.
func isPythonSpace(r rune) bool {
	return unicode.IsSpace(r) || 0x1c <= r && r <= 0x1f
}
