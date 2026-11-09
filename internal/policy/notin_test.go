package policy

import (
	"encoding/json"
	"fmt"
	"math/rand/v2"
	"slices"
	"strings"
	"testing"
)

// numericNotIn compiles a policy whose notIn holds n numeric entries and
// returns it with a 1 MiB argument that is an array of numbers none of
// them block.
func numericNotIn(t testing.TB, n int) (*Policy, json.RawMessage) {
	t.Helper()
	entries := make([]string, n)
	for i := range entries {
		entries[i] = fmt.Sprint(1000000 + i)
	}
	p := compile(t, `
name: demo
version: 1.0.0
connector: {svc: svc-a, name: connector-a, provider: a, image: i}
capabilities:
  - name: a.call
    effect: write
    pins:
      ids: {notIn: [`+strings.Join(entries, ", ")+`]}
`)
	var b strings.Builder
	b.WriteString(`{"ids": [0`)
	for b.Len() < 1<<20-2 {
		b.WriteString(",1")
	}
	b.WriteString("]}")
	return p, json.RawMessage(b.String())
}

func BenchmarkNotInNumbers(b *testing.B) {
	p, args := numericNotIn(b, 100)
	b.ResetTimer()
	for range b.N {
		if d, err := p.Evaluate("a.call", args); err != nil || !d.Allowed {
			b.Fatalf("Evaluate = %+v, %v", d, err)
		}
	}
}

func TestNotInLooksUpEachNumberOnce(t *testing.T) {
	const values, entries = 1000, 100
	blocked := make([]any, entries)
	for i := range blocked {
		blocked[i] = json.Number(fmt.Sprint(1000000 + i))
	}
	value := make([]any, values)
	for i := range value {
		value[i] = json.Number(fmt.Sprint(i))
	}
	p := &Policy{}
	ops := map[string]any{"notIn": blocked}
	allocs := testing.AllocsPerRun(1, func() { p.checkLeaf("ids", value, ops) })
	if allocs > 20*(values+entries) {
		t.Errorf("notIn of %d numbers against %d entries made %v allocations, want O(values + entries)", values, entries, allocs)
	}
}

// TestNotInSetMatchesPairwise checks the set notIn looks leaves up in
// against NotInEqual applied to every entry in turn.
func TestNotInSetMatchesPairwise(t *testing.T) {
	r := rand.New(rand.NewPCG(1, 2))
	pool := []any{
		nil, true, false, "", "TRASH", "trash", "ＴＲＡＳＨ", " Trash ", "inf", "-INF", "+infinity", "nan",
		"5", "05", "5.", ".5", "5.0", "5e0", "５", "1_000", "1__000", "_1", "1e400", "1e-400", "-0", "0.0",
		"0.1", "1234567890123456789", "1234567890123456800", "5.0000000000000001", "9007199254740993",
		json.Number("5"), json.Number("1e2"), json.Number("-0"), json.Number("0.1"), json.Number("1234567890123456789"),
		5.0, 0.1, 100.0, 1e300, 1, int64(-7), []any{"x"}, map[string]any{"x": 1.0},
	}
	numeral := func() string {
		var b strings.Builder
		if r.IntN(4) == 0 {
			b.WriteString([]string{"-", "+"}[r.IntN(2)])
		}
		for range 1 + r.IntN(20) {
			b.WriteByte(byte('0' + r.IntN(10)))
		}
		if r.IntN(3) == 0 {
			b.WriteByte('.')
			for range r.IntN(5) {
				b.WriteByte([]byte("0059")[r.IntN(4)])
			}
		}
		if r.IntN(4) == 0 {
			fmt.Fprintf(&b, "e%d", r.IntN(40)-20)
		}
		return b.String()
	}
	pick := func() any {
		switch r.IntN(3) {
		case 0:
			return pool[r.IntN(len(pool))]
		case 1:
			return numeral()
		}
		return json.Number(strings.TrimPrefix(numeral(), "+"))
	}
	for range 20000 {
		list := make([]any, r.IntN(6))
		for i := range list {
			list[i] = pick()
		}
		v := leaves(pick())[0]
		want := slices.ContainsFunc(list, func(b any) bool { return NotInEqual(b, v) })
		if got := newDenySet(list).contains(v); got != want {
			t.Fatalf("notIn %#v contains %#v = %v, pairwise says %v", list, v, got, want)
		}
	}
}

func TestNotInKeepsLongDigitStringsApart(t *testing.T) {
	p := compile(t, `
name: demo
version: 1.0.0
connector: {svc: svc-a, name: connector-a, provider: a, image: i}
capabilities:
  - name: a.call
    effect: write
    pins:
      id: {notIn: ['1234567890123456789', 5, '7']}
`)
	for _, tc := range []struct {
		name, id string
		allowed  bool
	}{
		{"same snowflake", `"1234567890123456789"`, false},
		{"snowflake with leading zero", `"01234567890123456789"`, false},
		{"snowflake rounding to the same float", `"1234567890123456800"`, true},
		{"neighbouring snowflake", `"1234567890123456788"`, true},
		{"snowflake as a JSON number", `1234567890123456800`, false},
		{"snowflake with a fraction", `"1234567890123456800.0"`, false},
		{"snowflake with an exponent", `"12345678901234568e2"`, false},
		{"long fraction rounding to 5", `"5.0000000000000001"`, false},
		{"long fraction rounding to 5 as a JSON number", `5.0000000000000001`, false},
		{"long fraction rounding to 7", `"7.0000000000000001"`, false},
		{"long digit string near 5", `"5000000000000000100e-18"`, false},
		{"long integer", `"50000000000000001"`, true},
	} {
		d, err := p.Evaluate("a.call", json.RawMessage(`{"id": `+tc.id+`}`))
		if err != nil {
			t.Fatal(err)
		}
		if d.Allowed != tc.allowed {
			t.Errorf("%s: Evaluate(%s) allowed = %v, want %v", tc.name, tc.id, d.Allowed, tc.allowed)
		}
	}
}
