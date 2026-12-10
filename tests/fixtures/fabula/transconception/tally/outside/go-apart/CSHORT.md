*a cshort of tally.fabulac.cosm, in Go, written apart (from the fabulac alone) on 2026-12-10 by a fresh agent; never built or run by its writer*

tally counts named things from the command line in an append-only ledger (one JSON object per line), so
concurrent adds are never lost and any add can be undone by appending its opposite. This Go program was written
from the fabulac's interfaces, behaviours, reliances, `N:target/go` and its 53 recorded outside cases, and
nothing else. It uses the standard library only. What the original took from its runtime is written out here:
the option reader with the original's usage lines, messages and exit status 2; whole numbers without limit
(`math/big`); the original's white space, line breaks, quoted form of text, number spellings and JSON reading
and writing; and the ledger read as found (blank lines, CRLF, a byte-order mark, bad UTF-8, a folder in place of
the ledger). An error the original never catches ends this program with exit status 1 and a short report on
standard error.

| file | holds |
|---|---|
| `go.mod` | the module, `tally`, for Go 1.22 and later |
| `main.go` | `main`, `Main` (the command line run once), the three commands, printing, and the uncaught-error report |
| `args.go` | the option reader, written by hand: parsers for `tally`, `tally add`, `tally show`, `tally undo`, their usage lines and help screens |
| `ledger.go` | `LedgerError`, `Entry`, `LedgerPath`, `Read`, `Add`, `Undo`, `Totals`, `FormatLedgerLine`, appending to the ledger |
| `render.go` | `Rows` and `EmptyMessage`, the bars and columns of `tally show` |
| `pyjson.go` | JSON read and written as the original's runtime does |
| `pytext.go` | text as the original's runtime sees it: code points, white space, line breaks, quoted form, numbers read and written |
| `CSHORT.md` | this file |
| `NOTES.md` | every choice the fabulac left unsaid, and the cases least sure to match |
| `NOTICE` | what this is, and the source's licence |

## Every kept interface, mapped

| interface | file | name |
|---|---|---|
| `C:interface/command.tally` | `args.go` | `newTallyParser` |
| `C:interface/command.add` | `main.go` | `runAdd` |
| `C:interface/command.show` | `main.go` | `runShow` |
| `C:interface/command.undo` | `main.go` | `runUndo` |
| `C:interface/tally.cli.main` | `main.go` | `Main` |
| `C:interface/tally.ledger.ledger_path` | `ledger.go` | `LedgerPath` |
| `C:interface/tally.ledger.read` | `ledger.go` | `Read` |
| `C:interface/tally.ledger.add` | `ledger.go` | `Add` |
| `C:interface/tally.ledger.undo` | `ledger.go` | `Undo` |
| `C:interface/tally.ledger.totals` | `ledger.go` | `Totals` |
| `C:interface/tally.ledger.LedgerError` | `ledger.go` | `LedgerError` |
| `C:interface/tally.render.rows` | `render.go` | `Rows` |
| `C:interface/tally.render.empty_message` | `render.go` | `EmptyMessage` |
| `C:interface/format.ledger-line` | `ledger.go` | `FormatLedgerLine` |

Licence of the source: MIT
