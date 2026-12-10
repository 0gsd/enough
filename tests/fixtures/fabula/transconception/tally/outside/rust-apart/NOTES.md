# Notes: what the fabulac left unsaid, and what was chosen

## Choices

- **Whole numbers.** The weighing offers num-bigint or i128; the brief forbids dependencies, so a sign-and-magnitude big integer (base 2^32) is written by hand. Python 3.13's default 4300-digit limit on int/str conversion is kept: an `n` of more than 4300 digits is "invalid int value", a JSON whole number of more than 4300 digits is "not a tally entry", and printing a total past 4300 digits ends the program as an uncaught ValueError (exit 1).
- **The bar's rounding.** `round(total * 30 / largest)` is computed as Python does it: the true quotient correctly rounded to a double (60 fraction bits plus a sticky bit, then 53-bit round half even), then `round_ties_even`, then at least 1. For totals that fit in 53 bits this equals plain f64 arithmetic.
- **When the ledger path is read.** After the command line is parsed, so `--help`, `--version` and usage errors never touch the environment's ledger path.
- **The undo entry's `undoes`, as read.** Kept as the raw JSON value (as `obj.get("undoes")` would); null and a missing key both mean "not an undo". An undo entry names a place when its value is a whole number, a fraction or a truth value equal to it (Python's set membership); a text never matches; a list or object ends the program as an uncaught TypeError (unhashable), exit 1. "Has no undoes" is read as `is None`, so `"undoes": 0` counts as an undo that names nothing.
- **Converting a ledger line.** `at` by float(), `name` by str(), `delta` by int(), in that order; value, key and type errors are "line N is not a tally entry"; an OverflowError (a whole-number `at` too large for a double, an infinite `delta`) is uncaught, exit 1. A `delta` of NaN is a value error.
- **Lone surrogates in JSON strings** (`"\ud800"` alone) cannot be held in a Rust `String`; they are read as U+FFFD. Python would keep the surrogate (and then fail to print it).
- **Arguments and environment not valid UTF-8** are read lossily (U+FFFD); Python keeps them as surrogate escapes. No case needs it.
- **The uncaught-error report.** A two-line stand-in for Python's traceback, then the error's kind and message, on standard error, exit 1. Only the exit status is compared for those steps.
- **Negative numbers in the option reader.** A word is a value, not an option, when it begins with a minus, an optional point and a digit of any script (`-\.?\d`, the newer argparse rule); the older rule (`^-\d+$|^-\d*\.\d+$`) differs only for words such as `-1x`, which no case uses.
- **An optional positional before an option.** Followed as the fabulac's reliance states it: `n` is matched in the first run of plain words even to nothing, so `tally add tea --x 3` reports `unrecognized arguments: --x 3`.
- **A single-dash cluster** (`-hx`): argparse 3.13's loop is followed: `-h` is taken and `-x` goes to the unrecognised words; the help is printed first, so the result is the help screen, exit 0.
- **`--` before the sub-command** (`tally -- add tea`) is dropped, as 3.13 does; inside `add`, the first `--` is dropped from the words a positional takes.
- **Help screens** (case B7, ruled free) are written out as recorded for an 80-column terminal; they are not re-wrapped for other COLUMNS values. `tally undo -h`, never recorded, is laid out like the others: usage, a blank line, `options:` and the `-h, --help` line.
- **The quoted form of a text** (in "invalid int value" and "invalid choice") follows repr(): single quotes unless the text holds a single quote and no double one; `\\`, `\n`, `\r`, `\t` and the quote escaped; characters that are not printable as `\xNN`, `\uNNNN` or `\UNNNNNNNN`. "Printable" is an approximation of str.isprintable (controls, format characters, separators other than the space, private use, a few non-characters); unassigned code points are shown as they are.
- **Digits of any script** are those of Unicode 15.1's Nd blocks (Python 3.13's database), listed by their zeros.
- **`~user` in TALLY_FILE** is looked up in /etc/passwd only (no system call is available without libc); an account found nowhere ends the program as Python's RuntimeError "Could not determine home directory.", exit 1. HOME unset falls back to `std::env::home_dir`.
- **Whether the ledger exists.** A missing path, a path under a file and any other stat failure except a refused permission count as "no ledger" (Python's exists()); a refused permission ends the program, exit 1.
- **Appending.** The line is written with one `write_all` to a file opened with O_APPEND (created 0666 less the umask, parents made first). The original does not lock; this rebuild also takes an advisory `File::lock` around the one write and ignores a failure to lock. It changes nothing a reader sees and makes F1 safer on filesystems where large appends could split.
- **The time of a new entry** is `SystemTime::now()` in seconds as a double, written in Python's float repr (masked by the judge). `now` given as 0.0 means "now", as `now or time.time()` would.
- **The order of add's refusals.** The name is checked before the number (`tally add "" 0` says the name is wrong).
- **JSON nesting.** A line nested deeper than 990 levels ends the program as an uncaught RecursionError, exit 1, rather than overflowing the stack.
- **UnicodeDecodeError's wording** always says "invalid start byte"; only the exit status of that step is compared.
- **The copyright line** in NOTICE is the fabulac's own words, "copyright 2026 Meadow Software"; the LICENSE file's exact line is not in the fabulac.

## Cases least sure to match, and why

- **F1** (forty adds at once): depends on the host's filesystem keeping each O_APPEND write whole and on how the judge starts the forty processes; the code writes each line in one call, under a lock.
- **B7** (help): ruled free; laid out by hand for 80 columns.
- **B10, B11** (`-5`, `-- -x`, `-x`, `--json show`): rest on the hand-written argparse emulation (classification of words, the order of "required" before "unrecognized", top-level extras before the sub-command's).
- **D2, D3, D4** (combining marks, astral characters, U+001C, U+2003, U+200B, U+FEFF): rest on the written-out white-space set, code-point lengths and code-point order; checked by hand against the recorded bytes.
- **C3, C4, C5** (bars landing on a half): rest on round half to even of a correctly rounded quotient; checked by hand (2.5 to 2, 12.5 to 12, 4.5 to 4, 7.5 to 8).
- **E7, E8** (bad UTF-8, a folder as the ledger): only the exit status (1) is compared, and it is matched; the report text is not Python's traceback.
- **E5** (no newline at the end): the add appends straight after the last byte and the read-back then refuses line 1, exit 1, with the appended line left in the file, as recorded.

## What in the fabulac seemed contradictory or loose

- P:case/undo-walks-back still says the undos "name line 2, then 1", while the fixed signature of C:interface/format.ledger-line and C:structure/tally.ledger.Entry say "place among the entries, blank lines not counted"; case E1 settles it for the place, which this rebuild follows.
- C:reliance/argparse-optional-positional (the optional `n` matched to nothing before an option) is marked as stated "nowhere"; no recorded case exercises it, and later argparse releases are said to defer such a match. Followed as written.
- C:reliance/json-written's example ("café" written as "café") is garbled; cases D1, D3 and E10 show it escaped as `café`, which this rebuild writes.
- N:target/rust leaves the whole-number gap to "num-bigint, or i128 with a refusal past it, ruled by the transconceiver"; no ruling is recorded and C1 needs more than 64 bits, so neither: written by hand, unbounded.
