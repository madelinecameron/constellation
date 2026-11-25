package cli

import (
	"errors"
	"io"
	"strings"
	"testing"
)

func TestMaskSecret(t *testing.T) {
	long := strings.Repeat("x", 26) + "44a4"
	for _, tc := range []struct {
		in    string
		width int
		want  string
	}{
		{"", 0, ""},
		{"short", 0, "*****"},
		{"elevenchars", 0, "***********"},
		{long, 0, strings.Repeat("*", 26) + "44a4"},
		{long, 14, strings.Repeat("*", 10) + "44a4"},
		{"twelve-chars", 0, "********hars"},
	} {
		if got := maskSecret(tc.in, tc.width); got != tc.want {
			t.Errorf("maskSecret(%q, %d) = %q, want %q", tc.in, tc.width, got, tc.want)
		}
	}
}

func TestReadMasked(t *testing.T) {
	for _, tc := range []struct {
		name  string
		input string
		want  string
		err   error
	}{
		{"enter", "abc\r", "abc", nil},
		{"newline", "abc\n", "abc", nil},
		{"backspace", "abx\x7fc\r", "abc", nil},
		{"clear line", "wrong\x15right\r", "right", nil},
		{"bracketed paste", "\x1b[200~value\x1b[201~\r", "value", nil},
		{"arrow key", "ab\x1b[Dc\r", "abc", nil},
		{"control ignored", "a\x01b\r", "ab", nil},
		{"eof after input", "abc", "abc", nil},
		{"ctrl-c", "abc\x03", "", errInterrupted},
		{"ctrl-d empty", "\x04", "", io.EOF},
	} {
		t.Run(tc.name, func(t *testing.T) {
			var out strings.Builder
			got, err := readMasked(strings.NewReader(tc.input), &out, "value: ", 0)
			if !errors.Is(err, tc.err) {
				t.Fatalf("err = %v, want %v", err, tc.err)
			}
			if got != tc.want {
				t.Fatalf("got %q, want %q", got, tc.want)
			}
		})
	}
}

func TestReadMaskedShowsOnlyTheTail(t *testing.T) {
	typed := "abc" + strings.Repeat("MIDDLE", 4) + "zz44a4"
	var out strings.Builder
	if _, err := readMasked(strings.NewReader(typed+"\r"), &out, "value: ", 80); err != nil {
		t.Fatal(err)
	}
	if strings.Contains(out.String(), "MIDDLE") {
		t.Fatalf("output shows more than the tail: %q", out.String())
	}
	if !strings.HasSuffix(out.String(), "*44a4\r\n") {
		t.Fatalf("final line should end with the masked tail: %q", out.String())
	}
}
