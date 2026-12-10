package main

// Text as the original's runtime sees it: code points, its own set of white
// space, its line breaks, its quoted form of text, and its ways of reading
// and writing numbers.
//
// Text is held as Go strings. A code point the runtime can hold but UTF-8
// cannot (a lone surrogate) is held in the three-byte form WTF-8 gives it, so
// that it sorts, measures and escapes as the original's would. A byte that is
// not UTF-8 reads as U+DC00 plus the byte, as the original's runtime reads the
// words it is started with.

import (
	"errors"
	"fmt"
	"math"
	"math/big"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"
)

// decodeRune reads one code point of s at byte i and its length in bytes.
func decodeRune(s string, i int) (rune, int) {
	c := s[i]
	if c < utf8.RuneSelf {
		return rune(c), 1
	}
	if c == 0xED && i+2 < len(s) && s[i+1] >= 0xA0 && s[i+1] <= 0xBF && s[i+2] >= 0x80 && s[i+2] <= 0xBF {
		return 0xD000 | rune(s[i+1]&0x3F)<<6 | rune(s[i+2]&0x3F), 3
	}
	r, n := utf8.DecodeRuneInString(s[i:])
	if r == utf8.RuneError && n <= 1 {
		return 0xDC00 + rune(c), 1
	}
	return r, n
}

// appendRune writes one code point, a lone surrogate included.
func appendRune(b []byte, r rune) []byte {
	if r >= 0xD800 && r <= 0xDFFF {
		return append(b, byte(0xE0|(r>>12)), byte(0x80|((r>>6)&0x3F)), byte(0x80|(r&0x3F)))
	}
	return utf8.AppendRune(b, r)
}

// fromOS turns a word the program was started with into text: a byte that is
// not UTF-8 becomes U+DC00 plus the byte, held as a lone surrogate.
func fromOS(s string) string {
	if utf8.ValidString(s) {
		return s
	}
	var b []byte
	for i := 0; i < len(s); {
		r, n := utf8.DecodeRuneInString(s[i:])
		if r == utf8.RuneError && n <= 1 {
			b = appendRune(b, 0xDC00+rune(s[i]))
			i++
			continue
		}
		b = utf8.AppendRune(b, r)
		i += n
	}
	return string(b)
}

// runeLen is the length of s in code points.
func runeLen(s string) int {
	count := 0
	for i := 0; i < len(s); {
		_, n := decodeRune(s, i)
		i += n
		count++
	}
	return count
}

func hasSurrogate(s string) bool {
	for i := 0; i < len(s); {
		r, n := decodeRune(s, i)
		i += n
		if r >= 0xD800 && r <= 0xDFFF {
			return true
		}
	}
	return false
}

// isPySpace is the original's white space (C:reliance/what-is-a-space).
func isPySpace(r rune) bool {
	switch {
	case r >= 0x09 && r <= 0x0D, r >= 0x1C && r <= 0x20:
		return true
	case r < 0x80:
		return false
	}
	switch r {
	case 0x85, 0xA0, 0x1680, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000:
		return true
	}
	return r >= 0x2000 && r <= 0x200A
}

func hasPySpace(s string) bool {
	for i := 0; i < len(s); {
		r, n := decodeRune(s, i)
		i += n
		if isPySpace(r) {
			return true
		}
	}
	return false
}

func pyLstrip(s string) string {
	i := 0
	for i < len(s) {
		r, n := decodeRune(s, i)
		if !isPySpace(r) {
			break
		}
		i += n
	}
	return s[i:]
}

func pyRstrip(s string) string {
	end := 0
	for i := 0; i < len(s); {
		r, n := decodeRune(s, i)
		i += n
		if !isPySpace(r) {
			end = i
		}
	}
	return s[:end]
}

func pyStrip(s string) string {
	return pyRstrip(pyLstrip(s))
}

// splitLines breaks text where the original does (C:reliance/lines-end-at);
// a final break makes no empty last line.
func splitLines(s string) []string {
	var out []string
	start := 0
	for i := 0; i < len(s); {
		r, n := decodeRune(s, i)
		switch r {
		case '\n', '\r', 0x0B, 0x0C, 0x1C, 0x1D, 0x1E, 0x85, 0x2028, 0x2029:
			out = append(out, s[start:i])
			j := i + n
			if r == '\r' && j < len(s) && s[j] == '\n' {
				j++
			}
			start = j
			i = j
			continue
		}
		i += n
	}
	if start < len(s) {
		out = append(out, s[start:])
	}
	return out
}

// padRight and padLeft pad to a width counted in code points.
func padRight(s string, width int) string {
	if k := width - runeLen(s); k > 0 {
		return s + strings.Repeat(" ", k)
	}
	return s
}

func padLeft(s string, width int) string {
	if k := width - runeLen(s); k > 0 {
		return strings.Repeat(" ", k) + s
	}
	return s
}

// pyReprStr is the quoted form of text (C:reliance/printed-form).
func pyReprStr(s string) string {
	quote := '\''
	if strings.ContainsRune(s, '\'') && !strings.ContainsRune(s, '"') {
		quote = '"'
	}
	var b strings.Builder
	b.WriteRune(quote)
	for i := 0; i < len(s); {
		r, n := decodeRune(s, i)
		i += n
		switch {
		case r == quote || r == '\\':
			b.WriteByte('\\')
			b.WriteRune(r)
		case r == '\t':
			b.WriteString(`\t`)
		case r == '\n':
			b.WriteString(`\n`)
		case r == '\r':
			b.WriteString(`\r`)
		case r < 0x20 || r == 0x7F:
			fmt.Fprintf(&b, `\x%02x`, r)
		case r < 0x7F:
			b.WriteRune(r)
		case (r >= 0xD800 && r <= 0xDFFF) || !unicode.IsPrint(r):
			switch {
			case r <= 0xFF:
				fmt.Fprintf(&b, `\x%02x`, r)
			case r <= 0xFFFF:
				fmt.Fprintf(&b, `\u%04x`, r)
			default:
				fmt.Fprintf(&b, `\U%08x`, r)
			}
		default:
			b.WriteString(s[i-n : i])
		}
	}
	b.WriteRune(quote)
	return b.String()
}

func isASCIIDigit(c byte) bool {
	return c >= '0' && c <= '9'
}

// digitValue is the value of a decimal digit of any script: decimal digits
// come in runs of ten, from zero up.
func digitValue(r rune) int {
	start := r
	for unicode.IsDigit(start - 1) {
		start--
	}
	return int((r - start) % 10)
}

// toASCIINumber turns white space into ' ' and every decimal digit into its
// ASCII digit, as the original does before it reads a number; any other
// character outside ASCII refuses the text.
func toASCIINumber(s string) (string, bool) {
	b := make([]byte, 0, len(s))
	for i := 0; i < len(s); {
		r, n := decodeRune(s, i)
		i += n
		switch {
		case isPySpace(r):
			b = append(b, ' ')
		case r < utf8.RuneSelf:
			b = append(b, byte(r))
		case unicode.IsDigit(r):
			b = append(b, byte('0'+digitValue(r)))
		default:
			return "", false
		}
	}
	return string(b), true
}

// maxIntDigits is the original's limit on the digits of a whole number read
// from text.
const maxIntDigits = 4300

// pyParseInt reads a whole number as the original does
// (C:reliance/number-from-text): spaces around, a sign, single underscores
// between digits, leading zeros, the decimal digits of any script.
func pyParseInt(s string) (*big.Int, bool) {
	t, ok := toASCIINumber(s)
	if !ok {
		return nil, false
	}
	t = strings.Trim(t, " ")
	neg := false
	if t != "" && (t[0] == '+' || t[0] == '-') {
		neg = t[0] == '-'
		t = t[1:]
	}
	if t == "" {
		return nil, false
	}
	digits := make([]byte, 0, len(t))
	afterUnderscore := true
	for k := 0; k < len(t); k++ {
		c := t[k]
		if c == '_' {
			if afterUnderscore {
				return nil, false
			}
			afterUnderscore = true
			continue
		}
		if !isASCIIDigit(c) {
			return nil, false
		}
		digits = append(digits, c)
		afterUnderscore = false
	}
	if afterUnderscore || len(digits) > maxIntDigits {
		return nil, false
	}
	v, ok := new(big.Int).SetString(string(digits), 10)
	if !ok {
		return nil, false
	}
	if neg {
		v.Neg(v)
	}
	return v, true
}

// decimalFloatSyntax: digits, a point, digits (one digit at least), then an
// optional exponent.
func decimalFloatSyntax(s string) bool {
	k, nd := 0, 0
	for k < len(s) && isASCIIDigit(s[k]) {
		k++
		nd++
	}
	if k < len(s) && s[k] == '.' {
		k++
		for k < len(s) && isASCIIDigit(s[k]) {
			k++
			nd++
		}
	}
	if nd == 0 {
		return false
	}
	if k < len(s) && (s[k] == 'e' || s[k] == 'E') {
		k++
		if k < len(s) && (s[k] == '+' || s[k] == '-') {
			k++
		}
		ne := 0
		for k < len(s) && isASCIIDigit(s[k]) {
			k++
			ne++
		}
		if ne == 0 {
			return false
		}
	}
	return k == len(s)
}

// pyParseFloat reads a fractional number as the original does
// (C:reliance/fraction-from-text).
func pyParseFloat(s string) (float64, bool) {
	t, ok := toASCIINumber(s)
	if !ok {
		return 0, false
	}
	t = strings.Trim(t, " ")
	sign := ""
	body := t
	if body != "" && (body[0] == '+' || body[0] == '-') {
		sign = body[:1]
		body = body[1:]
	}
	switch strings.ToLower(body) {
	case "inf", "infinity":
		if sign == "-" {
			return math.Inf(-1), true
		}
		return math.Inf(1), true
	case "nan":
		return math.NaN(), true
	}
	for k := 0; k < len(body); k++ {
		if body[k] == '_' {
			if k == 0 || k == len(body)-1 || !isASCIIDigit(body[k-1]) || !isASCIIDigit(body[k+1]) {
				return 0, false
			}
		}
	}
	clean := strings.ReplaceAll(body, "_", "")
	if !decimalFloatSyntax(clean) {
		return 0, false
	}
	f, err := strconv.ParseFloat(sign+clean, 64)
	if err != nil {
		var ne *strconv.NumError
		if errors.As(err, &ne) && ne.Err == strconv.ErrRange {
			return f, true
		}
		return 0, false
	}
	return f, true
}

// pyFloatRepr writes a fractional number as the original does
// (C:reliance/number-as-text): the fewest digits that read back, always a
// point or an exponent, the exponent form from 1e16 up and below 1e-4.
func pyFloatRepr(f float64) string {
	switch {
	case math.IsNaN(f):
		return "nan"
	case math.IsInf(f, 1):
		return "inf"
	case math.IsInf(f, -1):
		return "-inf"
	}
	s := strconv.FormatFloat(f, 'e', -1, 64)
	neg := false
	if s[0] == '-' {
		neg = true
		s = s[1:]
	}
	ePos := strings.IndexByte(s, 'e')
	digits := strings.Replace(s[:ePos], ".", "", 1)
	exp, _ := strconv.Atoi(s[ePos+1:])
	var out string
	if exp < -4 || exp >= 16 {
		out = digits[:1]
		if len(digits) > 1 {
			out += "." + digits[1:]
		}
		expSign := "+"
		if exp < 0 {
			expSign = "-"
			exp = -exp
		}
		expDigits := strconv.Itoa(exp)
		if len(expDigits) < 2 {
			expDigits = "0" + expDigits
		}
		out += "e" + expSign + expDigits
	} else {
		point := exp + 1
		switch {
		case point <= 0:
			out = "0." + strings.Repeat("0", -point) + digits
		case point >= len(digits):
			out = digits + strings.Repeat("0", point-len(digits)) + ".0"
		default:
			out = digits[:point] + "." + digits[point:]
		}
	}
	if neg {
		out = "-" + out
	}
	return out
}
