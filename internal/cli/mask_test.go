package cli

import (
	"errors"
	"io"
	"strings"
	"testing"
	"testing/iotest"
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

func TestReadMaskedRevealsOnlyTheFinalTail(t *testing.T) {
	secret := "ghp_" + strings.Repeat("SECRETmiddle", 3) + "zz44a4"
	for _, tc := range []struct {
		name  string
		input io.Reader
		draws int
	}{
		{"paste", strings.NewReader("\x1b[200~" + secret + "\x1b[201~\r"), 2},
		{"typed", iotest.OneByteReader(strings.NewReader(secret + "")), len(secret) + 2},
	} {
		t.Run(tc.name, func(t *testing.T) {
			var out strings.Builder
			got, err := readMasked(tc.input, &out, "value: ", 80)
			if err != nil {
				t.Fatal(err)
			}
			if got != secret {
				t.Fatalf("got %q, want the secret", got)
			}
			body, ok := strings.CutSuffix(out.String(), "\r\n")
			if !ok {
				t.Fatalf("output does not end the line: %q", out.String())
			}
			frames := strings.Split(body, "\r\x1b[K")[1:]
			if len(frames) != tc.draws {
				t.Fatalf("drew %d frames, want %d: %q", len(frames), tc.draws, out.String())
			}
			for i, frame := range frames {
				shown, ok := strings.CutPrefix(frame, "value: ")
				if !ok {
					t.Fatalf("frame %d does not start with the prompt: %q", i, frame)
				}
				if i == len(frames)-1 {
					want := strings.Repeat("*", len(secret)-4) + secret[len(secret)-4:]
					if shown != want {
						t.Fatalf("final frame = %q, want %q", shown, want)
					}
					continue
				}
				if strings.Trim(shown, "*") != "" {
					t.Fatalf("frame %d shows more than stars: %q", i, shown)
				}
			}
		})
	}
}
