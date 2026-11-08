package scrub

import (
	"reflect"
	"testing"
)

func TestDropRemovesNamedKeys(t *testing.T) {
	in := map[string]any{"id": 1, "api_token": "abc", "name": "x"}
	got := Drop(in, "api_token")
	want := map[string]any{"id": 1, "name": "x"}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("Drop = %v, want %v", got, want)
	}
}

func TestDropDoesNotMutateInput(t *testing.T) {
	in := map[string]any{"id": 1, "api_token": "abc"}
	Drop(in, "api_token")
	if _, ok := in["api_token"]; !ok {
		t.Fatal("Drop mutated input")
	}
}

func TestDropNilPassthrough(t *testing.T) {
	if got := Drop(nil, "x"); got != nil {
		t.Fatalf("Drop(nil) = %v, want nil", got)
	}
}

func TestMaskShowsSuffix(t *testing.T) {
	got := Mask(map[string]any{"k": "sk_live_AbCdEf12345"}, "k", 4)
	if got["k"] != "***2345" {
		t.Fatalf("Mask k = %v", got["k"])
	}
}

func TestMaskShortValueFullyHidden(t *testing.T) {
	got := Mask(map[string]any{"k": "abc"}, "k", 4)
	if got["k"] != "***" {
		t.Fatalf("Mask short k = %v", got["k"])
	}
}

func TestMaskMissingKeyNoop(t *testing.T) {
	got := Mask(map[string]any{"a": 1}, "secret", 4)
	if _, ok := got["secret"]; ok {
		t.Fatal("Mask invented a missing key")
	}
}

func TestMaskNonStringStars(t *testing.T) {
	got := Mask(map[string]any{"secret": 12345}, "secret", 4)
	if got["secret"] != "***" {
		t.Fatalf("Mask non-string = %v", got["secret"])
	}
}
