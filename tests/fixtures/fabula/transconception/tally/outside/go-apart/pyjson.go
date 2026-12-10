package main

// JSON as the original reads it (C:reliance/json-read) and writes it
// (C:reliance/json-written): NaN and the infinities read, whole numbers of any
// size, a raw control character in a string refused, the last of a repeated
// key kept; written with ", " and ": ", every character outside ASCII as
// \uXXXX (a pair for one past U+FFFF).

import (
	"errors"
	"fmt"
	"math"
	"math/big"
	"strconv"
	"strings"
)

type jkind int

const (
	jNull jkind = iota
	jBool
	jInt
	jFloat
	jStr
	jArr
	jObj
)

// jval is one JSON value.
type jval struct {
	kind jkind
	b    bool
	i    *big.Int
	f    float64
	s    string
	arr  []*jval
	keys []string // an object's keys, in the order first put in
	obj  map[string]*jval
}

var errJSON = errors.New("not JSON")

type jsonReader struct {
	s   string
	pos int
}

// pyJSONLoads reads one JSON value that fills the whole of s.
func pyJSONLoads(s string) (*jval, error) {
	if strings.HasPrefix(s, "﻿") {
		return nil, errJSON // the original refuses a byte-order mark
	}
	d := &jsonReader{s: s}
	d.skipWS()
	v, err := d.value()
	if err != nil {
		return nil, err
	}
	d.skipWS()
	if d.pos != len(d.s) {
		return nil, errJSON
	}
	return v, nil
}

func (d *jsonReader) skipWS() {
	for d.pos < len(d.s) {
		switch d.s[d.pos] {
		case ' ', '\t', '\n', '\r':
			d.pos++
		default:
			return
		}
	}
}

func (d *jsonReader) peek() byte {
	if d.pos < len(d.s) {
		return d.s[d.pos]
	}
	return 0
}

func (d *jsonReader) has(lit string) bool {
	return strings.HasPrefix(d.s[d.pos:], lit)
}

func (d *jsonReader) value() (*jval, error) {
	if d.pos >= len(d.s) {
		return nil, errJSON
	}
	c := d.s[d.pos]
	switch {
	case c == '"':
		d.pos++
		s, err := d.str()
		if err != nil {
			return nil, err
		}
		return &jval{kind: jStr, s: s}, nil
	case c == '{':
		d.pos++
		return d.object()
	case c == '[':
		d.pos++
		return d.array()
	case d.has("null"):
		d.pos += 4
		return &jval{kind: jNull}, nil
	case d.has("true"):
		d.pos += 4
		return &jval{kind: jBool, b: true}, nil
	case d.has("false"):
		d.pos += 5
		return &jval{kind: jBool}, nil
	case d.has("NaN"):
		d.pos += 3
		return &jval{kind: jFloat, f: math.NaN()}, nil
	case d.has("Infinity"):
		d.pos += 8
		return &jval{kind: jFloat, f: math.Inf(1)}, nil
	case d.has("-Infinity"):
		d.pos += 9
		return &jval{kind: jFloat, f: math.Inf(-1)}, nil
	case c == '-' || isASCIIDigit(c):
		return d.number()
	}
	return nil, errJSON
}

func (d *jsonReader) number() (*jval, error) {
	s := d.s
	start := d.pos
	p := d.pos
	if s[p] == '-' {
		p++
	}
	switch {
	case p < len(s) && s[p] >= '1' && s[p] <= '9':
		for p < len(s) && isASCIIDigit(s[p]) {
			p++
		}
	case p < len(s) && s[p] == '0':
		p++
	default:
		return nil, errJSON
	}
	isFloat := false
	if p+1 < len(s) && s[p] == '.' && isASCIIDigit(s[p+1]) {
		isFloat = true
		p += 2
		for p < len(s) && isASCIIDigit(s[p]) {
			p++
		}
	}
	if p < len(s) && (s[p] == 'e' || s[p] == 'E') {
		q := p + 1
		if q < len(s) && (s[q] == '+' || s[q] == '-') {
			q++
		}
		if q < len(s) && isASCIIDigit(s[q]) {
			for q < len(s) && isASCIIDigit(s[q]) {
				q++
			}
			isFloat = true
			p = q
		}
	}
	text := s[start:p]
	d.pos = p
	if isFloat {
		f, err := strconv.ParseFloat(text, 64)
		if err != nil {
			var ne *strconv.NumError
			if !errors.As(err, &ne) || ne.Err != strconv.ErrRange {
				return nil, errJSON
			}
		}
		return &jval{kind: jFloat, f: f}, nil
	}
	if len(strings.TrimPrefix(text, "-")) > maxIntDigits {
		return nil, errJSON
	}
	i, ok := new(big.Int).SetString(text, 10)
	if !ok {
		return nil, errJSON
	}
	return &jval{kind: jInt, i: i}, nil
}

func hex4(s string, i int) (rune, bool) {
	if i+4 > len(s) {
		return 0, false
	}
	var r rune
	for k := i; k < i+4; k++ {
		c := s[k]
		r <<= 4
		switch {
		case c >= '0' && c <= '9':
			r |= rune(c - '0')
		case c >= 'a' && c <= 'f':
			r |= rune(c-'a') + 10
		case c >= 'A' && c <= 'F':
			r |= rune(c-'A') + 10
		default:
			return 0, false
		}
	}
	return r, true
}

// str reads a string's body, the opening quote already read.
func (d *jsonReader) str() (string, error) {
	s := d.s
	var b []byte
	for {
		if d.pos >= len(s) {
			return "", errJSON
		}
		c := s[d.pos]
		switch {
		case c == '"':
			d.pos++
			return string(b), nil
		case c < 0x20:
			return "", errJSON
		case c != '\\':
			b = append(b, c)
			d.pos++
			continue
		}
		d.pos++
		if d.pos >= len(s) {
			return "", errJSON
		}
		e := s[d.pos]
		d.pos++
		switch e {
		case '"', '\\', '/':
			b = append(b, e)
		case 'b':
			b = append(b, '\b')
		case 'f':
			b = append(b, '\f')
		case 'n':
			b = append(b, '\n')
		case 'r':
			b = append(b, '\r')
		case 't':
			b = append(b, '\t')
		case 'u':
			r, ok := hex4(s, d.pos)
			if !ok {
				return "", errJSON
			}
			d.pos += 4
			if r >= 0xD800 && r <= 0xDBFF && d.pos+5 < len(s) && s[d.pos] == '\\' && s[d.pos+1] == 'u' {
				r2, ok2 := hex4(s, d.pos+2)
				if !ok2 {
					return "", errJSON
				}
				if r2 >= 0xDC00 && r2 <= 0xDFFF {
					r = 0x10000 + (r-0xD800)<<10 + (r2 - 0xDC00)
					d.pos += 6
				}
			}
			b = appendRune(b, r)
		default:
			return "", errJSON
		}
	}
}

func (d *jsonReader) object() (*jval, error) {
	v := &jval{kind: jObj, obj: map[string]*jval{}}
	d.skipWS()
	if d.peek() == '}' {
		d.pos++
		return v, nil
	}
	for {
		if d.peek() != '"' {
			return nil, errJSON
		}
		d.pos++
		k, err := d.str()
		if err != nil {
			return nil, err
		}
		d.skipWS()
		if d.peek() != ':' {
			return nil, errJSON
		}
		d.pos++
		d.skipWS()
		item, err := d.value()
		if err != nil {
			return nil, err
		}
		if _, dup := v.obj[k]; !dup {
			v.keys = append(v.keys, k)
		}
		v.obj[k] = item
		d.skipWS()
		switch d.peek() {
		case '}':
			d.pos++
			return v, nil
		case ',':
			d.pos++
			d.skipWS()
		default:
			return nil, errJSON
		}
	}
}

func (d *jsonReader) array() (*jval, error) {
	v := &jval{kind: jArr}
	d.skipWS()
	if d.peek() == ']' {
		d.pos++
		return v, nil
	}
	for {
		item, err := d.value()
		if err != nil {
			return nil, err
		}
		v.arr = append(v.arr, item)
		d.skipWS()
		switch d.peek() {
		case ']':
			d.pos++
			return v, nil
		case ',':
			d.pos++
			d.skipWS()
		default:
			return nil, errJSON
		}
	}
}

// jsonStr writes text as a JSON string, ASCII only.
func jsonStr(s string) string {
	b := []byte{'"'}
	for i := 0; i < len(s); {
		r, n := decodeRune(s, i)
		i += n
		switch r {
		case '"':
			b = append(b, '\\', '"')
		case '\\':
			b = append(b, '\\', '\\')
		case '\n':
			b = append(b, '\\', 'n')
		case '\r':
			b = append(b, '\\', 'r')
		case '\t':
			b = append(b, '\\', 't')
		case '\b':
			b = append(b, '\\', 'b')
		case '\f':
			b = append(b, '\\', 'f')
		default:
			switch {
			case r >= 0x20 && r < 0x7F:
				b = append(b, byte(r))
			case r >= 0x10000:
				r -= 0x10000
				b = append(b, fmt.Sprintf("\\u%04x\\u%04x", 0xD800+(r>>10), 0xDC00+(r&0x3FF))...)
			default:
				b = append(b, fmt.Sprintf("\\u%04x", r)...)
			}
		}
	}
	return string(append(b, '"'))
}

// jsonFloat writes a fractional number as JSON.
func jsonFloat(f float64) string {
	switch {
	case math.IsNaN(f):
		return "NaN"
	case math.IsInf(f, 1):
		return "Infinity"
	case math.IsInf(f, -1):
		return "-Infinity"
	}
	return pyFloatRepr(f)
}

// jsonValue writes any value, keys sorted.
func jsonValue(v *jval) string {
	switch v.kind {
	case jNull:
		return "null"
	case jBool:
		if v.b {
			return "true"
		}
		return "false"
	case jInt:
		return v.i.String()
	case jFloat:
		return jsonFloat(v.f)
	case jStr:
		return jsonStr(v.s)
	case jArr:
		parts := make([]string, len(v.arr))
		for k, item := range v.arr {
			parts[k] = jsonValue(item)
		}
		return "[" + strings.Join(parts, ", ") + "]"
	}
	keys := append([]string(nil), v.keys...)
	sortStrings(keys)
	parts := make([]string, len(keys))
	for k, key := range keys {
		parts[k] = jsonStr(key) + ": " + jsonValue(v.obj[key])
	}
	return "{" + strings.Join(parts, ", ") + "}"
}

func sortStrings(a []string) {
	for i := 1; i < len(a); i++ {
		for j := i; j > 0 && a[j] < a[j-1]; j-- {
			a[j], a[j-1] = a[j-1], a[j]
		}
	}
}

// pyReprOf is a value's quoted (repr) form in the original.
func pyReprOf(v *jval) string {
	switch v.kind {
	case jNull:
		return "None"
	case jBool:
		if v.b {
			return "True"
		}
		return "False"
	case jInt:
		return v.i.String()
	case jFloat:
		return pyFloatRepr(v.f)
	case jStr:
		return pyReprStr(v.s)
	case jArr:
		parts := make([]string, len(v.arr))
		for k, item := range v.arr {
			parts[k] = pyReprOf(item)
		}
		return "[" + strings.Join(parts, ", ") + "]"
	}
	parts := make([]string, len(v.keys))
	for k, key := range v.keys {
		parts[k] = pyReprStr(key) + ": " + pyReprOf(v.obj[key])
	}
	return "{" + strings.Join(parts, ", ") + "}"
}

// pyStrOf is a value converted to text in the original: text is itself,
// anything else its printed form.
func pyStrOf(v *jval) string {
	if v.kind == jStr {
		return v.s
	}
	return pyReprOf(v)
}
