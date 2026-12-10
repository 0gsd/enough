package main

// The option reader, written by hand to the original's surface
// (C:reliance/argparse-*): its usage lines, its messages, exit status 2,
// shortened long options, negative numbers taken as values, an optional value
// matched in the first run of plain words, and sub-commands that take every
// word after their name.

import (
	"math/big"
	"os"
	"regexp"
	"strings"
	"unicode"
)

type optAction struct {
	flags []string // e.g. "-h", "--help"
	kind  string   // "help", "version", "all", "json"
}

func (a *optAction) name() string { return strings.Join(a.flags, "/") }

type posAction struct {
	dest  string
	nargs string // "" exactly one, "?" zero or one, "P" a sub-command and every word after it
}

type argParser struct {
	prog     string
	usage    string
	help     string
	opts     []*optAction
	poss     []*posAction
	subs     map[string]*argParser
	subOrder []string
}

type namespace struct {
	command string
	name    string
	n       *big.Int
	all     bool
	json    bool
}

type optMatch struct {
	act       *optAction // nil: no such option in this parser
	optString string
	sep       string
	explicit  *string
}

const topHelp = "usage: tally [-h] [--version] {add,show,undo} ...\n" +
	"\n" +
	"Count things from the command line.\n" +
	"\n" +
	"positional arguments:\n" +
	"  {add,show,undo}\n" +
	"    add            add to a count\n" +
	"    show           show every total\n" +
	"    undo           cancel the latest add\n" +
	"\n" +
	"options:\n" +
	"  -h, --help       show this help message and exit\n" +
	"  --version        show program's version number and exit\n"

const addHelp = "usage: tally add [-h] name [n]\n" +
	"\n" +
	"positional arguments:\n" +
	"  name\n" +
	"  n\n" +
	"\n" +
	"options:\n" +
	"  -h, --help  show this help message and exit\n"

const showHelp = "usage: tally show [-h] [--all] [--json]\n" +
	"\n" +
	"options:\n" +
	"  -h, --help  show this help message and exit\n" +
	"  --all       include totals of 0\n" +
	"  --json      print the totals as one JSON object\n"

const undoHelp = "usage: tally undo [-h]\n" +
	"\n" +
	"options:\n" +
	"  -h, --help  show this help message and exit\n"

// newTallyParser is the program's command line: tally [-h] [--version]
// {add,show,undo} ..., a sub-command required.
func newTallyParser() *argParser {
	helpOpt := func() *optAction { return &optAction{flags: []string{"-h", "--help"}, kind: "help"} }
	add := &argParser{
		prog:  "tally add",
		usage: "usage: tally add [-h] name [n]",
		help:  addHelp,
		opts:  []*optAction{helpOpt()},
		poss:  []*posAction{{dest: "name"}, {dest: "n", nargs: "?"}},
	}
	show := &argParser{
		prog:  "tally show",
		usage: "usage: tally show [-h] [--all] [--json]",
		help:  showHelp,
		opts: []*optAction{
			helpOpt(),
			{flags: []string{"--all"}, kind: "all"},
			{flags: []string{"--json"}, kind: "json"},
		},
	}
	undo := &argParser{
		prog:  "tally undo",
		usage: "usage: tally undo [-h]",
		help:  undoHelp,
		opts:  []*optAction{helpOpt()},
	}
	return &argParser{
		prog:  "tally",
		usage: "usage: tally [-h] [--version] {add,show,undo} ...",
		help:  topHelp,
		opts: []*optAction{
			helpOpt(),
			{flags: []string{"--version"}, kind: "version"},
		},
		poss:     []*posAction{{dest: "command", nargs: "P"}},
		subs:     map[string]*argParser{"add": add, "show": show, "undo": undo},
		subOrder: []string{"add", "show", "undo"},
	}
}

// parseCommandLine reads the words after the program's name, or ends the
// program with the option reader's own output and status.
func parseCommandLine(argv []string) *namespace {
	top := newTallyParser()
	ns := &namespace{n: big.NewInt(1)}
	extras := top.parseKnown(argv, ns)
	if len(extras) > 0 {
		top.fail("unrecognized arguments: " + strings.Join(extras, " "))
	}
	return ns
}

func (p *argParser) fail(msg string) {
	writeErr(p.usage + "\n" + p.prog + ": error: " + msg + "\n")
	os.Exit(2)
}

func (p *argParser) lookup(s string) *optAction {
	for _, a := range p.opts {
		for _, f := range a.flags {
			if f == s {
				return a
			}
		}
	}
	return nil
}

// isNegativeNumber: a minus, then digits, with a point allowed (digits of
// any script, as the original's pattern reads them).
func isNegativeNumber(s string) bool {
	if !strings.HasPrefix(s, "-") {
		return false
	}
	body := strings.TrimSuffix(s[1:], "\n")
	before, after, dots := 0, 0, 0
	for i := 0; i < len(body); {
		r, n := decodeRune(body, i)
		i += n
		switch {
		case r == '.':
			dots++
			if dots > 1 {
				return false
			}
		case unicode.IsDigit(r):
			if dots == 0 {
				before++
			} else {
				after++
			}
		default:
			return false
		}
	}
	if dots == 0 {
		return before > 0
	}
	return after > 0
}

// parseOptional tells an option from a plain word: nil for a plain word.
func (p *argParser) parseOptional(arg string) []optMatch {
	if arg == "" || arg[0] != '-' {
		return nil
	}
	if a := p.lookup(arg); a != nil {
		return []optMatch{{act: a, optString: arg}}
	}
	if arg == "-" {
		return nil
	}
	if i := strings.IndexByte(arg, '='); i >= 0 {
		flag, value := arg[:i], arg[i+1:]
		if a := p.lookup(flag); a != nil {
			return []optMatch{{act: a, optString: flag, sep: "=", explicit: &value}}
		}
	}
	if m := p.optionTuples(arg); len(m) > 0 {
		return m
	}
	if isNegativeNumber(arg) {
		return nil // no option of tally's looks like a negative number
	}
	if strings.Contains(arg, " ") {
		return nil
	}
	return []optMatch{{optString: arg}}
}

// optionTuples finds the options a word may name: a long option by any
// prefix, a short one with its value or more short options joined to it.
func (p *argParser) optionTuples(arg string) []optMatch {
	var out []optMatch
	if arg[1] == '-' {
		prefix := arg
		sep := ""
		var explicit *string
		if i := strings.IndexByte(arg, '='); i >= 0 {
			prefix = arg[:i]
			value := arg[i+1:]
			explicit = &value
			sep = "="
		}
		for _, a := range p.opts {
			for _, f := range a.flags {
				if strings.HasPrefix(f, prefix) {
					out = append(out, optMatch{act: a, optString: f, sep: sep, explicit: explicit})
				}
			}
		}
		return out
	}
	_, n := decodeRune(arg, 1)
	short, tail := arg[:1+n], arg[1+n:]
	for _, a := range p.opts {
		for _, f := range a.flags {
			if f == short {
				value := tail
				out = append(out, optMatch{act: a, optString: f, sep: "", explicit: &value})
			} else if strings.HasPrefix(f, arg) {
				out = append(out, optMatch{act: a, optString: f})
			}
		}
	}
	return out
}

// matchPartial matches as many positionals as it can against the pattern of
// the words left (A a plain word, O an option, - the "--").
func matchPartial(acts []*posAction, pat string) []int {
	for i := len(acts); i > 0; i-- {
		expr := "^"
		for _, a := range acts[:i] {
			switch a.nargs {
			case "?":
				expr += "(-*A?-*)"
			case "P":
				expr += "(-*A[-AO]*)"
			default:
				expr += "(-*A-*)"
			}
		}
		if m := regexp.MustCompile(expr).FindStringSubmatchIndex(pat); m != nil {
			counts := make([]int, i)
			for k := range counts {
				counts[k] = m[2*k+3] - m[2*k+2]
			}
			return counts
		}
	}
	return nil
}

func removeFirst(vals []string, s string) []string {
	for k, v := range vals {
		if v == s {
			return append(vals[:k:k], vals[k+1:]...)
		}
	}
	return vals
}

// parseKnown reads args for this parser and returns the words it did not
// take.
func (p *argParser) parseKnown(args []string, ns *namespace) []string {
	pattern := make([]byte, len(args))
	optIdx := map[int][]optMatch{}
	maxOpt := -1
	afterDashes := false
	for i, a := range args {
		switch {
		case afterDashes:
			pattern[i] = 'A'
		case a == "--":
			pattern[i] = '-'
			afterDashes = true
		default:
			if m := p.parseOptional(a); m != nil {
				optIdx[i] = m
				pattern[i] = 'O'
				maxOpt = i
			} else {
				pattern[i] = 'A'
			}
		}
	}

	var extras []string
	seen := map[*posAction]bool{}
	positionals := append([]*posAction(nil), p.poss...)

	consumePositionals := func(start int) int {
		counts := matchPartial(positionals, string(pattern[start:]))
		for k, cnt := range counts {
			act := positionals[k]
			vals := append([]string(nil), args[start:start+cnt]...)
			if act.nargs == "P" {
				if pattern[start] == '-' {
					vals = vals[1:]
				}
			} else if strings.IndexByte(string(pattern[start:start+cnt]), '-') >= 0 {
				vals = removeFirst(vals, "--")
			}
			start += cnt
			seen[act] = true
			p.takePositional(act, vals, ns, &extras)
		}
		positionals = positionals[len(counts):]
		return start
	}

	consumeOptional := func(start int) int {
		ms := optIdx[start]
		if len(ms) > 1 {
			names := make([]string, len(ms))
			for k, m := range ms {
				names[k] = m.optString
			}
			p.fail("ambiguous option: " + args[start] + " could match " + strings.Join(names, ", "))
		}
		act, optString, sep, explicit := ms[0].act, ms[0].optString, ms[0].sep, ms[0].explicit
		if act == nil {
			extras = append(extras, args[start])
			return start + 1
		}
		var taken []*optAction
		for explicit != nil {
			// every option of tally's takes no value
			if optString[1] == '-' || *explicit == "" || sep != "" || (*explicit)[0] == '-' {
				p.fail("argument " + act.name() + ": ignored explicit argument " + pyReprStr(*explicit))
			}
			taken = append(taken, act)
			_, n := decodeRune(*explicit, 0)
			next := "-" + (*explicit)[:n]
			rest := (*explicit)[n:]
			a := p.lookup(next)
			if a == nil {
				extras = append(extras, "-"+*explicit)
				act = nil
				break
			}
			act, optString = a, next
			switch {
			case rest == "":
				sep, explicit = "", nil
			case rest[0] == '=':
				value := rest[1:]
				sep, explicit = "=", &value
			default:
				value := rest
				sep, explicit = "", &value
			}
		}
		if act != nil {
			taken = append(taken, act)
		}
		for _, a := range taken {
			p.takeOption(a, ns)
		}
		return start + 1
	}

	start := 0
	for start <= maxOpt {
		next := start
		for next <= maxOpt {
			if _, ok := optIdx[next]; ok {
				break
			}
			next++
		}
		if start != next {
			end := consumePositionals(start)
			if end > start {
				start = end
				continue
			}
			start = end
		}
		if _, ok := optIdx[start]; !ok {
			extras = append(extras, args[start:next]...)
			start = next
		}
		start = consumeOptional(start)
	}
	stop := consumePositionals(start)
	extras = append(extras, args[stop:]...)

	var missing []string
	for _, a := range p.poss {
		if a.nargs != "?" && !seen[a] {
			missing = append(missing, a.dest)
		}
	}
	if len(missing) > 0 {
		p.fail("the following arguments are required: " + strings.Join(missing, ", "))
	}
	return extras
}

func (p *argParser) takePositional(act *posAction, vals []string, ns *namespace, extras *[]string) {
	switch act.dest {
	case "name":
		ns.name = vals[0]
	case "n":
		if len(vals) == 0 {
			ns.n = big.NewInt(1)
			return
		}
		v, ok := pyParseInt(vals[0])
		if !ok {
			p.fail("argument n: invalid int value: " + pyReprStr(vals[0]))
		}
		ns.n = v
	case "command":
		sub, ok := p.subs[vals[0]]
		if !ok {
			p.fail("argument command: invalid choice: " + pyReprStr(vals[0]) +
				" (choose from " + strings.Join(p.subOrder, ", ") + ")")
		}
		ns.command = vals[0]
		*extras = append(*extras, sub.parseKnown(vals[1:], ns)...)
	}
}

func (p *argParser) takeOption(a *optAction, ns *namespace) {
	switch a.kind {
	case "help":
		os.Stdout.WriteString(p.help)
		os.Exit(0)
	case "version":
		os.Stdout.WriteString("tally " + Version + "\n")
		os.Exit(0)
	case "all":
		ns.all = true
	case "json":
		ns.json = true
	}
}
