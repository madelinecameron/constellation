package parampolicy

import (
	"encoding/json"
	"fmt"
	"math/big"
	"regexp"
	"strconv"
)

var operators = map[string]bool{"in": true, "inFold": true, "notIn": true, "eq": true, "lte": true, "gte": true, "minLength": true, "maxLength": true, "matches": true, "present": true}
var decimal = regexp.MustCompile(`^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?$`)

// Number accepts decimal strings without rounding monetary values to binary floats.
func Number(value interface{}) (*big.Rat, bool) {
	var s string
	switch v := value.(type) {
	case string:
		s = v
	case json.Number:
		s = string(v)
	case float64:
		s = strconv.FormatFloat(v, 'g', -1, 64)
	case int:
		s = strconv.Itoa(v)
	case int64:
		s = strconv.FormatInt(v, 10)
	default:
		return nil, false
	}
	// Bound parsing work for untrusted decimal exponents and mantissas.
	if len(s) > 1024 || !decimal.MatchString(s) {
		return nil, false
	}
	for i, c := range s {
		if c == 'e' || c == 'E' {
			exponent, err := strconv.Atoi(s[i+1:])
			if err != nil || exponent < -1024 || exponent > 1024 {
				return nil, false
			}
		}
	}
	return new(big.Rat).SetString(s)
}

func IsLeaf(node map[string]interface{}) bool {
	for op := range node {
		if operators[op] {
			return true
		}
	}
	return len(node) == 0
}

func Validate(raw interface{}) error {
	policy, ok := raw.(map[string]interface{})
	if !ok {
		return fmt.Errorf("parameter policy must be an object")
	}
	return validate(policy, "", 0)
}

func validate(policy map[string]interface{}, prefix string, depth int) error {
	if depth > 32 {
		return fmt.Errorf("parameter policy is too deeply nested")
	}
	for field, raw := range policy {
		path := field
		if prefix != "" {
			path = prefix + "." + field
		}
		node, ok := raw.(map[string]interface{})
		if !ok {
			return fmt.Errorf("policy %s must contain an operator or nested object", path)
		}
		if !IsLeaf(node) {
			if err := validate(node, path, depth+1); err != nil {
				return err
			}
			continue
		}
		for op, value := range node {
			valid := true
			switch op {
			case "in", "notIn":
				_, valid = value.([]interface{})
			case "inFold":
				var list []interface{}
				list, valid = value.([]interface{})
				for _, v := range list {
					if _, ok := v.(string); !ok {
						valid = false
					}
				}
			case "eq":
				_, err := json.Marshal(value)
				valid = err == nil
			case "lte", "gte":
				_, valid = Number(value)
			case "minLength", "maxLength":
				n, ok := Number(value)
				valid = ok && n.IsInt() && n.Sign() >= 0
			case "matches":
				s, ok := value.(string)
				if !ok {
					valid = false
				} else if _, err := regexp.Compile(s); err != nil {
					return fmt.Errorf("policy %s has invalid regex pattern", path)
				}
			case "present":
				valid = value == "required" || value == "anyOf" || value == "optional" || value == "forbidden"
			default:
				return fmt.Errorf("policy %s contains unknown or mixed operator %q", path, op)
			}
			if !valid {
				return fmt.Errorf("policy %s has invalid %s operand", path, op)
			}
		}
	}
	return nil
}
