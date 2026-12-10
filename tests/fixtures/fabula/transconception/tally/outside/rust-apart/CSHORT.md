*a cshort of tally.fabulac.cosm, in Rust, written apart (from the fabulac alone) on 2026-12-10 by a fresh agent; never built or run by its writer*

tally counts named things from the command line in an append-only ledger (`tally add NAME [N]`, `tally show [--all] [--json]`, `tally undo`). This rebuild keeps every interface the fabulac rules `kept`, and fills the two gaps the weighing of Rust names by hand, with the standard library only: whole numbers without limit (`src/bigint.rs`) and the option reader with Python 3.13 argparse's usage lines, messages and exit statuses (`src/args.rs`). JSON reading and writing, Python's text rules (white space, line breaks, number spellings, the quoted form, float repr, POSIX paths) and the bar arithmetic (a correctly rounded double, then round half to even) are written out too. An error the original does not catch ends the program with exit status 1 and a short report on standard error, never a panic.

| file | holds |
| --- | --- |
| `Cargo.toml` | the package: binary `tally`, edition 2021, no dependencies |
| `src/main.rs` | the program's entry, `cli_main`, the three commands, the uncaught-error report (`crash`) |
| `src/args.rs` | the option reader: tally's three parsers, sub-commands, shortened options, negative numbers, `--`, usage and error lines, help and version |
| `src/ledger.rs` | the ledger: its path, reading, the ledger line, appending, adding, undoing, totals, `LedgerError`, `Entry` |
| `src/render.rs` | the rows with bars, the bar length, the empty message, `BAR_WIDTH` and `BAR` |
| `src/json.rs` | JSON read and written as Python's json module does, and Python's float(), int(), str() and repr() of what it reads |
| `src/bigint.rs` | whole numbers without limit, with Python's 4300-digit limit on decimal text |
| `src/pytext.rs` | Python's white space, splitlines, numbers read from text (any script's digits), the quoted form, float repr, POSIX path form |
| `CSHORT.md` | this page |
| `NOTES.md` | every choice the fabulac left unsaid, and the cases least sure to match |
| `NOTICE` | the transconception notice and the source's licence |

## Every kept interface, mapped

| interface | file | name |
| --- | --- | --- |
| C:interface/command.tally | src/args.rs | parse_tally |
| C:interface/command.add | src/main.rs | command_add |
| C:interface/command.show | src/main.rs | command_show |
| C:interface/command.undo | src/main.rs | command_undo |
| C:interface/tally.cli.main | src/main.rs | cli_main |
| C:interface/tally.ledger.ledger_path | src/ledger.rs | ledger_path |
| C:interface/tally.ledger.read | src/ledger.rs | read |
| C:interface/tally.ledger.add | src/ledger.rs | add |
| C:interface/tally.ledger.undo | src/ledger.rs | undo |
| C:interface/tally.ledger.totals | src/ledger.rs | totals |
| C:interface/tally.ledger.LedgerError | src/ledger.rs | LedgerError |
| C:interface/tally.render.rows | src/render.rs | rows |
| C:interface/tally.render.empty_message | src/render.rs | empty_message |
| C:interface/format.ledger-line | src/ledger.rs | ledger_line |

Licence of the source: MIT
