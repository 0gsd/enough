package main

// The ledger: where it is, its entries, reading, appending, undoing and
// folding totals. The only code that reads or writes the ledger file.

import (
	"errors"
	"fmt"
	"math"
	"math/big"
	"os"
	"os/user"
	"path/filepath"
	"sort"
	"strings"
	"syscall"
	"time"
	"unicode/utf8"
)

// DefaultName is the ledger's name in the home folder.
const DefaultName = ".tally.jsonl"

// LedgerError is the one error tally raises on purpose; its message is shown
// to the user as it is.
type LedgerError struct {
	Msg string
}

func (e *LedgerError) Error() string { return e.Msg }

// Entry is one line of the ledger.
type Entry struct {
	At     float64
	Name   string
	Delta  *big.Int
	Undoes *jval // nil when the line has no "undoes" (or it is null)
}

// Total is one name's total.
type Total struct {
	Name string
	Sum  *big.Int
}

// LedgerPath is the ledger's path: TALLY_FILE stripped and with ~ expanded
// when it is set and not blank, else the home folder's .tally.jsonl.
func LedgerPath() string {
	raw, _ := os.LookupEnv("TALLY_FILE")
	raw = pyStrip(raw)
	if raw != "" {
		return expandUser(pyPath(raw))
	}
	return joinPath(homeFolder(), DefaultName)
}

// pyExpandUser expands "~" or "~name", a path's first part, as the original's
// runtime does; it comes back unchanged when the home cannot be found.
func pyExpandUser(first string) string {
	var home string
	if first == "~" {
		if h, ok := os.LookupEnv("HOME"); ok {
			home = h
		} else {
			u, err := user.Current()
			if err != nil {
				return first
			}
			home = u.HomeDir
		}
	} else {
		u, err := user.Lookup(first[1:])
		if err != nil {
			return first
		}
		home = u.HomeDir
	}
	home = strings.TrimRight(home, "/")
	if home == "" {
		return "/"
	}
	return home
}

func homeFolder() string {
	home := pyExpandUser("~")
	if strings.HasPrefix(home, "~") {
		crash("RuntimeError", "Could not determine home directory.")
	}
	return home
}

// expandUser replaces a leading ~ or ~name part with that home folder.
func expandUser(p string) string {
	if !strings.HasPrefix(p, "~") {
		return p
	}
	first, rest := p, ""
	if i := strings.IndexByte(p, '/'); i >= 0 {
		first, rest = p[:i], p[i+1:]
	}
	home := pyExpandUser(first)
	if strings.HasPrefix(home, "~") {
		crash("RuntimeError", "Could not determine home directory.")
	}
	if rest == "" {
		return pyPath(home)
	}
	return joinPath(home, rest)
}

func joinPath(base, rest string) string {
	base = pyPath(base)
	if strings.HasSuffix(base, "/") {
		return pyPath(base + rest)
	}
	return pyPath(base + "/" + rest)
}

// pyPath writes a path the POSIX way, as the original does
// (C:reliance/path-written).
func pyPath(s string) string {
	if s == "" {
		return "."
	}
	root := ""
	if strings.HasPrefix(s, "//") && !strings.HasPrefix(s, "///") {
		root = "//"
	} else if strings.HasPrefix(s, "/") {
		root = "/"
	}
	var parts []string
	for _, part := range strings.Split(s, "/") {
		if part == "" || part == "." {
			continue
		}
		parts = append(parts, part)
	}
	out := root + strings.Join(parts, "/")
	if out == "" {
		return "."
	}
	return out
}

// Read gives every entry of the ledger, in the order written; a ledger that
// does not exist is empty.
func Read(path string) ([]Entry, error) {
	if _, err := os.Stat(path); err != nil {
		var errno syscall.Errno
		if errors.As(err, &errno) && (errno == syscall.ENOENT || errno == syscall.ENOTDIR ||
			errno == syscall.EBADF || errno == syscall.ELOOP) {
			return nil, nil
		}
		crashOS(err)
	}
	data, err := os.ReadFile(path)
	if err != nil {
		crashOS(err)
	}
	if !utf8.Valid(data) {
		pos := 0
		for pos < len(data) {
			r, n := utf8.DecodeRune(data[pos:])
			if r == utf8.RuneError && n <= 1 {
				break
			}
			pos += n
		}
		crash("UnicodeDecodeError", fmt.Sprintf(
			"'utf-8' codec can't decode byte 0x%02x in position %d: invalid start byte", data[pos], pos))
	}
	var entries []Entry
	for n, line := range splitLines(string(data)) {
		if pyStrip(line) == "" {
			continue
		}
		e, ok := parseEntry(line)
		if !ok {
			return nil, &LedgerError{fmt.Sprintf("%s: line %d is not a tally entry", path, n+1)}
		}
		entries = append(entries, e)
	}
	return entries, nil
}

// parseEntry builds one Entry from a line: a JSON object whose at reads as a
// fractional number, name as text and delta as a whole number.
func parseEntry(line string) (Entry, bool) {
	v, err := pyJSONLoads(line)
	if err != nil || v.kind != jObj {
		return Entry{}, false
	}
	atV, ok := v.obj["at"]
	if !ok {
		return Entry{}, false
	}
	at, ok := pyFloatOf(atV)
	if !ok {
		return Entry{}, false
	}
	nameV, ok := v.obj["name"]
	if !ok {
		return Entry{}, false
	}
	name := pyStrOf(nameV)
	deltaV, ok := v.obj["delta"]
	if !ok {
		return Entry{}, false
	}
	delta, ok := pyIntOf(deltaV)
	if !ok {
		return Entry{}, false
	}
	e := Entry{At: at, Name: name, Delta: delta}
	if u, ok := v.obj["undoes"]; ok && u.kind != jNull {
		e.Undoes = u
	}
	return e, true
}

// pyFloatOf converts a value to a fractional number as the original does.
func pyFloatOf(v *jval) (float64, bool) {
	switch v.kind {
	case jInt:
		f, _ := new(big.Float).SetInt(v.i).Float64()
		if math.IsInf(f, 0) {
			crash("OverflowError", "int too large to convert to float")
		}
		return f, true
	case jFloat:
		return v.f, true
	case jBool:
		if v.b {
			return 1, true
		}
		return 0, true
	case jStr:
		return pyParseFloat(v.s)
	}
	return 0, false
}

// pyIntOf converts a value to a whole number as the original does: a
// fraction drops toward zero, yes is 1, text is read as a number.
func pyIntOf(v *jval) (*big.Int, bool) {
	switch v.kind {
	case jInt:
		return v.i, true
	case jFloat:
		if math.IsNaN(v.f) {
			return nil, false
		}
		if math.IsInf(v.f, 0) {
			crash("OverflowError", "cannot convert float infinity to integer")
		}
		z, _ := new(big.Float).SetFloat64(math.Trunc(v.f)).Int(nil)
		return z, true
	case jBool:
		if v.b {
			return big.NewInt(1), true
		}
		return big.NewInt(0), true
	case jStr:
		return pyParseInt(v.s)
	}
	return nil, false
}

func nowSeconds() float64 {
	return float64(time.Now().UnixNano()) / 1e9
}

func stamp(now *float64) float64 {
	if now != nil {
		return *now
	}
	return nowSeconds()
}

// Add appends one count to the ledger and returns the entry written.
func Add(path, name string, delta *big.Int, now *float64) (Entry, error) {
	name = pyStrip(name)
	if name == "" || hasPySpace(name) {
		return Entry{}, &LedgerError{"a name is one word, with no spaces"}
	}
	if delta.Sign() == 0 {
		return Entry{}, &LedgerError{"adding 0 changes nothing"}
	}
	e := Entry{At: stamp(now), Name: name, Delta: delta}
	appendEntry(path, e)
	return e, nil
}

// Undo cancels the latest entry that can be cancelled, by appending its
// opposite; it returns that new entry, or nil when nothing is left to undo.
func Undo(path string, now *float64) (*Entry, error) {
	entries, err := Read(path)
	if err != nil {
		return nil, err
	}
	named := map[int64]bool{}
	for _, e := range entries {
		if e.Undoes == nil {
			continue
		}
		u := e.Undoes
		switch u.kind {
		case jArr:
			crash("TypeError", "unhashable type: 'list'")
		case jObj:
			crash("TypeError", "unhashable type: 'dict'")
		case jInt:
			if u.i.IsInt64() {
				named[u.i.Int64()] = true
			}
		case jFloat:
			if u.f == math.Trunc(u.f) && math.Abs(u.f) < 1e18 {
				named[int64(u.f)] = true
			}
		case jBool:
			if u.b {
				named[1] = true
			} else {
				named[0] = true
			}
		}
	}
	for i := len(entries); i >= 1; i-- {
		e := entries[i-1]
		if e.Undoes != nil || named[int64(i)] {
			continue
		}
		ne := Entry{
			At:     stamp(now),
			Name:   e.Name,
			Delta:  new(big.Int).Neg(e.Delta),
			Undoes: &jval{kind: jInt, i: big.NewInt(int64(i))},
		}
		appendEntry(path, ne)
		return &ne, nil
	}
	return nil, nil
}

// Totals gives each name's total, names in code-point order, totals of 0
// included.
func Totals(entries []Entry) []Total {
	index := map[string]int{}
	var out []Total
	for _, e := range entries {
		if k, ok := index[e.Name]; ok {
			out[k].Sum.Add(out[k].Sum, e.Delta)
			continue
		}
		index[e.Name] = len(out)
		out = append(out, Total{Name: e.Name, Sum: new(big.Int).Set(e.Delta)})
	}
	sort.SliceStable(out, func(a, b int) bool { return out[a].Name < out[b].Name })
	return out
}

// FormatLedgerLine is a ledger line: one JSON object, keys sorted, ASCII
// only, ending with a line feed.
func FormatLedgerLine(e Entry) string {
	var b strings.Builder
	b.WriteString(`{"at": `)
	b.WriteString(jsonFloat(e.At))
	b.WriteString(`, "delta": `)
	b.WriteString(e.Delta.String())
	b.WriteString(`, "name": `)
	b.WriteString(jsonStr(e.Name))
	if e.Undoes != nil {
		b.WriteString(`, "undoes": `)
		b.WriteString(jsonValue(e.Undoes))
	}
	b.WriteString("}\n")
	return b.String()
}

// appendEntry makes the ledger's folder if needed and appends one line in a
// single write to a file opened for appending, so that lines written at once
// by several processes land whole (P:assumption/append-is-whole).
func appendEntry(path string, e Entry) {
	line := FormatLedgerLine(e)
	if err := os.MkdirAll(filepath.Dir(path), 0o777); err != nil {
		crashOS(err)
	}
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_APPEND, 0o666)
	if err != nil {
		crashOS(err)
	}
	if _, err := f.Write([]byte(line)); err != nil {
		f.Close()
		crashOS(err)
	}
	if err := f.Close(); err != nil {
		crashOS(err)
	}
}
