# Notes: what the fabulac left unsaid, and what was chosen

Written apart, from `tally.fabulac.cosm` alone; never built or run by its writer.

## Choices (each a guess the fabulac did not settle)

- **What a ledger line is read with.** The fabulac says a line is "a JSON object with at, name and delta" and
  that the line is read through the runtime's JSON reader and conversions (C:reliance/json-read,
  C:reliance/conversions, C:reliance/error-kinds). Chosen: the line, unstripped, is read as JSON; then
  `at` = the runtime's float() of the value, `name` = its str(), `delta` = its int(), in that order. So `"3"` reads
  as 3 (E3a), `2.7` as 2 (E3b), `true` as 1 (E3c), a name `5` as "5" (E3d), extra keys are ignored (E3e), a
  missing key, a null, a list or any value these conversions refuse makes "line N is not a tally entry" (E3f,
  E3g, E3i). A name that is a list or an object is written in the runtime's printed form.
- **Conversion failures the original does not catch.** A whole number too large for a float in `at`, and an
  infinite `delta`, raise errors of a kind the original's handler (value, key and type errors) does not name, so
  they end the program with exit status 1 and a report, as an uncaught error does.
- **`undoes` as read.** Kept as the raw value (`d.get("undoes")`), a JSON null counting as absent. An entry
  "has no undoes" when the key is absent or null. A place is "named" when an undo's value equals it as the
  runtime compares (2, 2.0 and, for 1, true all name it; text never does). An `undoes` that is a list or an
  object makes the runtime refuse to put it in a set: exit status 1 with a report. None of this beyond whole
  numbers is in a recorded case.
- **The uncaught-error report.** Only its exit status (1) is judged; the report written is a short
  "Traceback (most recent call last):" block ending with the original's error kind and a message close to the
  original's (for example `IsADirectoryError: [Errno 21] Is a directory: '<path>'`), not the original's frames.
- **When the ledger path is found.** After the command line is read (so a usage error never looks at HOME or
  TALLY_FILE).
- **The name is checked before the number.** `tally add "two words" 0` says the name error.
- **`tally show --json` filters as the rows do.** Totals of 0 are left out unless `--all`; keys in code-point
  order.
- **Help screens.** Written as fixed text, the three recorded screens byte for byte; the `tally undo -h` screen,
  never recorded, is guessed by the same layout (usage, blank line, "options:", the `-h, --help` line). They are
  not re-wrapped to COLUMNS (B7 is ruled free).
- **The option reader follows Python 3.13's reading** as the reliances describe it: options matched by unique
  prefix; a value given to an option that takes none with `=` is "ignored explicit argument"; `-h` joined to more
  letters (`-hx`) still shows help; a first `--` before the sub-command is dropped (the reliance notes this
  changed between releases); after a sub-command's name every word is the sub-command's; words the sub-command
  does not take are reported by the top level, the top level's own extras first. The "ambiguous option" message
  is written but cannot happen with tally's options.
- **Negative numbers.** A word that is a minus then digits (digits of any script, with one point allowed) is a
  value; no option of tally's looks like one, so it is always a value.
- **The 4300-digit limit.** The original's runtime refuses to read a whole number of more than 4300 digits;
  kept for the count on the command line (an invalid int value) and for a JSON whole number in the ledger (not a
  tally entry). Untested.
- **Words that are not UTF-8.** A byte of the command line that is not UTF-8 is held as U+DC00 plus the byte
  (as the original's runtime does) and written into the ledger as `\udcXX`; printing such a name to standard
  output stops the program with exit status 1 after the line is appended, as the original's strict UTF-8 output
  would. Standard error writes such characters as `\uXXXX`. TALLY_FILE is used as its bytes. Untested.
- **The time.** `at` is the clock's nanoseconds over 1e9, written in the runtime's shortest form (masked by the
  judge).
- **Appending.** One `write` of the whole line to a file opened with `O_APPEND` (0666 less the mask; folders
  0777 less the mask, made with their parents), as the fabulac's assumption says the original does. No lock is
  taken; the original takes none either.
- **"Exists".** A ledger is missing (and so empty) when looking at it fails with ENOENT, ENOTDIR, EBADF or ELOOP;
  any other failure (a refused permission) ends the program with exit status 1.
- **`~` and the home folder.** `~` is HOME when set, else the account's entry; `~name` the named account's home
  (looked up with `os/user`); an unknown account stops the program ("Could not determine home directory.", exit
  1). A trailing slash of the home is dropped; an empty home is `/`.
- **Paths are written the POSIX way** before use and in messages: `.` parts and repeated slashes dropped, a
  leading `//` kept, no trailing slash.
- **Unicode tables.** White space is the list the fabulac gives, written out. Printable characters (for the
  quoted form in messages) and decimal digits of other scripts come from Go's `unicode` tables, whose Unicode
  version may differ slightly from the original runtime's.
- **Bars.** `total * 30 / largest` is computed exactly as a fraction of whole numbers and rounded once to the
  nearest double (as the original's true division is), then halves go to the even neighbour; at least one mark
  for any positive total.
- **A name the totals do not hold after a write** (cannot happen in practice) ends the program as the original's
  missing-key error would.

## Cases least sure to match, and why

- **B7 (help)**: ruled free; the `undo` help screen is a guess and none of the screens wraps to the terminal.
- **E7, E8 (bad UTF-8, a folder for a ledger)**: the original crashed with a traceback; only the exit status (1)
  can match, the report's text cannot.
- **F1 (forty adds at once)**: depends on one `O_APPEND` write landing whole and on the judge's timing; any add
  that reads the ledger while another's line is half written would fail, as the original's could.
- **E9 (a line separator in a name)**: depends on the case's file holding U+2028 inside the name; the line splits
  there and line 1 is not an entry either way, whatever the YAML indentation after it becomes.
- **D3, D4 (order and white space)**: right by construction for the characters recorded, but they rest on code
  point order and the written-out white-space list; Go's Unicode tables play no part in them.
- **C2 (the Arabic-Indic digit)**: rests on `unicode.IsDigit` and runs of ten digits from zero.
- **A10 (a tilde in TALLY_FILE)**: rests on HOME being set, as the judge sets it.

## What seemed contradictory in the fabulac

- `C:reliance/argparse-surface` says the choices in "invalid choice" are unquoted "as 3.13.11 was recorded"
  while its citations are to 3.13.18; the recorded case B2 (unquoted) was followed.
- `P:case/undo-walks-back` says the first undo "names line 2", while `C:interface/format.ledger-line` (fixed on
  the owner's word) says `undoes` is the entry's place among the entries, blank lines not counted; E1 settles it
  for the place, which was followed.
- `C:interface/command.add` says a name is "one word, no spaces", yet D4 shows a zero-width space and U+FEFF
  accepted; the white-space list of `C:reliance/what-is-a-space` was followed, which agrees with D4.
