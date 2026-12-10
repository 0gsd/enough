// Command tally counts named things from the command line in an append-only
// ledger. A cshort of tally.fabulac.cosm, written apart.
package main

import (
	"errors"
	"fmt"
	"math/big"
	"os"
	"strings"
	"syscall"
)

// Version is tally's version, printed by --version.
const Version = "0.2.0"

func main() {
	os.Exit(Main(os.Args[1:]))
}

// Main runs the command line on argv (the words after the program's name)
// and returns the exit status: 0, or 1 after a LedgerError; the option reader
// ends the program itself with 2 on a usage error. The ledger is the one
// LedgerPath names.
func Main(argv []string) int {
	defer func() {
		if r := recover(); r != nil {
			crash("SystemError", fmt.Sprint(r))
		}
	}()
	args := make([]string, len(argv))
	for i, a := range argv {
		args[i] = fromOS(a)
	}
	ns := parseCommandLine(args)
	path := LedgerPath()
	var err error
	switch ns.command {
	case "add":
		err = runAdd(path, ns)
	case "show":
		err = runShow(path, ns)
	case "undo":
		err = runUndo(path)
	}
	if err != nil {
		var le *LedgerError
		if errors.As(err, &le) {
			writeErr("tally: " + le.Msg + "\n")
			return 1
		}
		crash("Exception", err.Error())
	}
	return 0
}

// runAdd is tally add NAME [N]: it appends, reads the ledger back and prints
// NAME: TOTAL.
func runAdd(path string, ns *namespace) error {
	e, err := Add(path, ns.name, ns.n, nil)
	if err != nil {
		return err
	}
	entries, err := Read(path)
	if err != nil {
		return err
	}
	writeOut(e.Name + ": " + lookupTotal(Totals(entries), e.Name) + "\n")
	return nil
}

// runShow is tally show [--all] [--json]: the rows, or the empty message, or
// one JSON object with sorted keys.
func runShow(path string, ns *namespace) error {
	entries, err := Read(path)
	if err != nil {
		return err
	}
	totals := Totals(entries)
	if ns.json {
		var parts []string
		for _, t := range totals {
			if t.Sum.Sign() != 0 || ns.all {
				parts = append(parts, jsonStr(t.Name)+": "+t.Sum.String())
			}
		}
		writeOut("{" + strings.Join(parts, ", ") + "}\n")
		return nil
	}
	lines := Rows(totals, ns.all)
	if len(lines) == 0 {
		writeOut(EmptyMessage(ns.all) + "\n")
		return nil
	}
	writeOut(strings.Join(lines, "\n") + "\n")
	return nil
}

// runUndo is tally undo: "undid D on NAME; NAME: TOTAL", D the cancelled
// entry's delta with its sign, or "nothing to undo".
func runUndo(path string) error {
	e, err := Undo(path, nil)
	if err != nil {
		return err
	}
	if e == nil {
		writeOut("nothing to undo\n")
		return nil
	}
	entries, err := Read(path)
	if err != nil {
		return err
	}
	total := lookupTotal(Totals(entries), e.Name)
	cancelled := new(big.Int).Neg(e.Delta)
	signed := cancelled.String()
	if cancelled.Sign() >= 0 {
		signed = "+" + signed
	}
	writeOut("undid " + signed + " on " + e.Name + "; " + e.Name + ": " + total + "\n")
	return nil
}

func lookupTotal(totals []Total, name string) string {
	for _, t := range totals {
		if t.Name == name {
			return t.Sum.String()
		}
	}
	crash("KeyError", pyReprStr(name))
	return ""
}

// writeOut prints to standard output as UTF-8; text the original could not
// encode (a lone surrogate) stops the program as the original's does.
func writeOut(s string) {
	if hasSurrogate(s) {
		crash("UnicodeEncodeError", "'utf-8' codec can't encode character: surrogates not allowed")
	}
	os.Stdout.WriteString(s)
}

// writeErr prints to standard error, a lone surrogate written \uXXXX.
func writeErr(s string) {
	var b strings.Builder
	for i := 0; i < len(s); {
		r, n := decodeRune(s, i)
		if r >= 0xD800 && r <= 0xDFFF {
			fmt.Fprintf(&b, "\\u%04x", r)
		} else {
			b.WriteString(s[i : i+n])
		}
		i += n
	}
	os.Stderr.WriteString(b.String())
}

// crash ends the program as an error nobody catches ends the original's:
// a report on standard error, exit status 1.
func crash(kind, msg string) {
	writeErr("Traceback (most recent call last):\n  File \"tally\", line 1, in <module>\n" + kind + ": " + msg + "\n")
	os.Exit(1)
}

// crashOS reports an operating-system error by the original's kinds.
func crashOS(err error) {
	kind := "OSError"
	msg := err.Error()
	var errno syscall.Errno
	if errors.As(err, &errno) {
		switch errno {
		case syscall.ENOENT:
			kind = "FileNotFoundError"
		case syscall.EISDIR:
			kind = "IsADirectoryError"
		case syscall.ENOTDIR:
			kind = "NotADirectoryError"
		case syscall.EEXIST:
			kind = "FileExistsError"
		case syscall.EACCES, syscall.EPERM:
			kind = "PermissionError"
		}
		text := errno.Error()
		if text != "" {
			text = strings.ToUpper(text[:1]) + text[1:]
		}
		msg = fmt.Sprintf("[Errno %d] %s", int(errno), text)
		var pe *os.PathError
		if errors.As(err, &pe) {
			msg += ": " + pyReprStr(pe.Path)
		}
	}
	crash(kind, msg)
}
