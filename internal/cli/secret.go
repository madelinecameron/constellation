package cli

import (
	"bufio"
	"errors"
	"fmt"
	"io"
	"strings"
	"unicode/utf8"
)

// revealedTail is how many trailing characters of a secret stay visible
// while it is typed, so the user can tell the paste landed.
const revealedTail = 4

// minRevealLength is the shortest secret whose tail is shown; shorter ones
// are masked entirely, since four characters would give away too much.
const minRevealLength = 12

var errInterrupted = errors.New("interrupted")

// maskSecret is s with every character but the last revealedTail replaced
// by '*', fitting in width columns by dropping leading stars.
func maskSecret(s string, width int) string {
	n := utf8.RuneCountInString(s)
	if n < minRevealLength {
		return clampStars(n, width)
	}
	runes := []rune(s)
	tail := string(runes[n-revealedTail:])
	return clampStars(n-revealedTail, width-revealedTail) + tail
}

func clampStars(n, width int) string {
	if width > 0 && n > width {
		n = width
	}
	return strings.Repeat("*", max(n, 0))
}

// readMasked reads one line from a terminal in raw mode, redrawing prompt
// and the masked value after every keystroke. width is the terminal's
// width in columns, or 0 when unknown.
func readMasked(r io.Reader, w io.Writer, prompt string, width int) (string, error) {
	in := bufio.NewReader(r)
	var value []byte
	room := 0
	if width > 0 {
		room = max(width-utf8.RuneCountInString(prompt)-1, revealedTail+1)
	}
	redraw := func() {
		_, _ = fmt.Fprintf(w, "\r\x1b[K%s%s", prompt, maskSecret(string(value), room))
	}
	redraw()
	for {
		b, err := in.ReadByte()
		if err != nil {
			if errors.Is(err, io.EOF) && len(value) > 0 {
				break
			}
			return "", err
		}
		switch b {
		case '\r', '\n':
			_, _ = fmt.Fprint(w, "\r\n")
			return string(value), nil
		case 3:
			_, _ = fmt.Fprint(w, "\r\n")
			return "", errInterrupted
		case 4:
			if len(value) == 0 {
				_, _ = fmt.Fprint(w, "\r\n")
				return "", io.EOF
			}
		case 127, 8:
			if len(value) > 0 {
				_, size := utf8.DecodeLastRune(value)
				value = value[:len(value)-size]
			}
		case 21:
			value = value[:0]
		case 0x1b:
			skipEscape(in)
		default:
			if b >= 0x20 || b >= utf8.RuneSelf {
				value = append(value, b)
			}
		}
		redraw()
	}
	_, _ = fmt.Fprint(w, "\r\n")
	return string(value), nil
}

// skipEscape drops the rest of a CSI or SS3 sequence such as an arrow key
// or the bracketed paste markers.
func skipEscape(in *bufio.Reader) {
	b, err := in.ReadByte()
	if err != nil || (b != '[' && b != 'O') {
		return
	}
	for {
		c, err := in.ReadByte()
		if err != nil || (c >= 0x40 && c <= 0x7e) {
			return
		}
	}
}
