package parampolicy

import (
	"encoding/json"
	"math"
	"testing"
)

func TestRejectInvalidPolicies(t *testing.T) {
	for _, raw := range []string{
		`[]`, `{"amount":{"lte":10,"note":"limit"}}`, `{"channel":"public"}`,
		`{"amount":{"lt":10}}`, `{"amount":{"lte":"NaN"}}`, `{"amount":{"in":"one"}}`,
		`{"amount":{"present":true}}`, `{"amount":{"present":"sometimes"}}`,
		`{"amount":{"maxLength":-1}}`, `{"amount":{"minLength":1.5}}`, `{"amount":{"matches":"["}}`,
		`{"owner":{"inFold":"acme"}}`, `{"owner":{"inFold":["acme",1]}}`, `{"owner":{"inFold":[null]}}`,
	} {
		t.Run(raw, func(t *testing.T) {
			var policy interface{}
			if err := json.Unmarshal([]byte(raw), &policy); err != nil {
				t.Fatal(err)
			}
			if err := Validate(policy); err == nil {
				t.Fatal("accepted invalid policy")
			}
		})
	}
}

func TestAcceptInFold(t *testing.T) {
	for _, raw := range []string{
		`{"owner":{"inFold":["acme","Example"]}}`,
		`{"owner":{"inFold":["acme"],"present":"required"}}`,
		`{"owner":{"inFold":[]}}`,
		`{"org":{"inFold":["acme"],"present":"anyOf"},"username":{"inFold":["acme"],"present":"anyOf"}}`,
	} {
		var policy interface{}
		if err := json.Unmarshal([]byte(raw), &policy); err != nil {
			t.Fatal(err)
		}
		if err := Validate(policy); err != nil {
			t.Errorf("Validate(%s) = %v", raw, err)
		}
	}
}

func TestNumberIsExactAndBounded(t *testing.T) {
	a, ok := Number("9007199254740993.01")
	if !ok {
		t.Fatal("decimal rejected")
	}
	b, _ := Number("9007199254740993.00")
	if a.Cmp(b) <= 0 {
		t.Fatal("lost precision")
	}
	for _, value := range []interface{}{"NaN", "Inf", "1/2", "0x10", "1e99999999", math.Inf(1), math.NaN(), true} {
		if _, ok := Number(value); ok {
			t.Fatalf("accepted %v", value)
		}
	}
}
