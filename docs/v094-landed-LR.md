# 0.9.4 lane LR landed: the fabulaw in enough (design W2 + W3)

Branch `v094-lr`, cut from `v094-wave0` at 3b3d3bc. The commits are listed at the end. Nothing is merged. `index.html` is untouched.

## What landed

- **The manifest.** LS's prepared patch (`docs/v094-LS-fabula-manifest.md`) applied cleanly, then corrected to the rulings: `counts`
  becomes `counts-agree` (the fabulaw's list of checks is now fifteen plus counts-agree); P:case gains `procedure` (refs, checked);
  T:event gains `applies` (refs, checked, "the C:law ids the step applies, in order (18.4.12)"). `act-governed` is a note.
- **`enough/fabulaw.py`** (stdlib only, with no eval or exec; formulas go through `enough/formula.py`, 18.8). It holds the reader's part (`Law`: kinds, ranks,
  kin through `is`, reaches through `within`, residual law, finding items by id or slug, following a formula given by reference).
  It holds the sixteen checks under the spec's names: closure-whole, law-ranked, breach-said, quantity-moved, act-governed (a note),
  power-held, discretion-held, procedure-whole, conflict-settled, counts-agree, exception-points, case-bears, supplied-said,
  ruling-said, formula-names and case-recomputed. Each refusal is a sentence that says what to write. `counts_of` and
  `closure_of` compute the catalog's two whole-file fields. `measure` counts formulas that parse and cases that recompute.
  `bearing` is a function (see below). The rulebook is compiled by rule, whole or for one party, with `entail_rulebook`. The CLI
  is `python -m enough.fabulaw counts|bearing|rulebook|measure`.
- **Order (18.4.12, plus the coordinator's addition).** When a case names `procedure:`, its steps run in number order, and each step
  runs the laws it `applies` with `formula.run`. A law the case bears that no step applies runs once every name it reads has its
  final value. A name counts as final once the last step that writes it has run. Such a law never runs before it has to, and
  it is never an error. If an unapplied law reads only given names, it runs before the step that needs what it sets. A case
  with no procedure is settled with `formula.settle` in any order. If two of its laws change one quantity, the case gets a
  sentence telling the author to name the procedure and each step's `applies`. Tests cover all four paths.
- **`counts-agree`** is one name in `OWN_CHECKS`, and two checks stand behind it: the fabulam's and the fabulaw's, each run in its own
  flavour (`fabula._Own.fabula`).
- **The names and lint.** `fabula_names`: fabulaw is a flavour, not a text flavour, and it has no twin. The module adds
  `FABULAW_SUFFIX`, `fabulaw_name` and `rulebook_name(name, at, party=None)`. `python -m enough.fabula lint` reads a fabulaw.
- **Bearing (the owner's direction).** A law holds when its reach is given, or when a reach that is given lies within its reach.
  So a city law holds in an alley, but asking about the city alone does not pull in the alley's laws. Bearing collects the
  party and its kin (through `is`). It returns the laws ranked and then in file order. The residual law comes last and apart.
  Each law comes with its breach, exceptions, gaps, conflicts and cases.
- **The rulebook.** It opens with the owner's exact line. It carries every law's id, marks SUPPLIED and RULED, and gives
  "Session" lines. It is narrowed by bearing for a party (party stays a field in the shorts entry). It is written beside the
  fabulaw as `<stem>.rulebook[-<party>]-<YYYY-MM-DD-HHMM>.md` and recorded in `shorts` (`by: rules, mode: rules, entailed: apart`).
- **The route** `enough/routes/fabulaw.py`: GET `/api/fabulaw/check`, GET `/api/fabulaw/bearing`, GET `/api/fabulaw/rulebook`,
  and POST `/api/fabulaw/rulebook` (the origin gate guards it, and a test confirms it).
- **The tool** `fabulaw` in `enough/fabula_tools.py` (`<do>` is check, bearing or rulebook, and it is gated by the macrocosm-oes skill). It is named in the prompt and given a
  "## Fabulaws" section in `defaults/skills/macrocosm-oes/SKILL.md`.

### Lines in files other lanes may touch

- `enough/server.py`: three lines after `app.include_router(_fabulam_router)` (about line 2063).
- `enough/fabula_tools.py`: `TOOL_NAMES`, `_RUNNERS`, `__all__`, one docstring paragraph, and the new `run_fabulaw`.
- `enough/prompt.py`: the `FABULA_LEAN_INSTRUCTIONS` lines about `fabulap`/`fabulam` now name `fabulaw`, at the same size, so
  "`thym_moves` lists moves" and "What each tool does" lost "Thym's" and "MacroCOSM". `FABULA_ABSENT_INSTRUCTIONS` names
  `fabulaw`. `FABULA_TOOL_INSTRUCTIONS` is unchanged, because it sits at 986 of its 1,000-character cap.
- `enough/fabula.py`, `enough/fabula_names.py`, and `defaults/cosm/manifests/fabula.manifest.cosm` (lane LS's patch).
- Existing tests updated for a fifth flavour and nine more kinds: `tests/test_fabula.py`, `test_fabulam_schema.py`
  (closure now sits between audit and counts), `test_fabulac_author.py` (source kind `canon`), `test_docoes.py` (fabula kinds 54 to 63)
  and `test_canon_tools.py` (checks run 62 to 77).

## Tests

- `tests/test_fabulaw.py`: **51 passed**. Fixture `tests/fixtures/fabulaw/lending.fabulaw.cosm` (49 items) is an invented library's lending rules,
  with its canon `lending.txt`. Each of the sixteen checks passes on the good fixture, and each fails on a copy broken in exactly
  that way (asserted to be the only error). The file also tests order, bearing, the rulebook, entailing, names, routes, the tool and the prompt.
- Related suites, 1,229 tests in one run (1,228 passed; the one failure, `test_canon_tools` pinning "(62 checks run)", now 77
  with the fabulaw's fifteen new names, was fixed and its file rerun: 55 passed): `tests/test_fabula*.py`, `test_formula.py`,
  `test_prompt_weight.py`, `test_api_promise.py`, `test_route_guards.py`, `test_macrocosm.py`, `test_docoes.py`,
  `test_transconception.py`, `test_thym_tools.py`, `test_canon_tools.py`.
- `ty check` on the lane's files: all checks passed.

## The trials (read in place; nothing copied, nothing changed)

| | 2p6c.fabulaw.cosm | aaaa.fabulaw.cosm |
|---|---|---|
| items | 205 | 589 |
| errors | 8, all formula-names | 256: 252 formula-names, 4 case-recomputed |
| warnings | 0 | 0 |
| notes | 8 (1 act-governed, 7 case-recomputed unreached) | 36 (case-recomputed unreached) |
| the other 14 checks | no error | no error |
| formulas: parse / references / not parsing | 1 / 0 / 4 (of 5) | 35 / 10 / 37 (of 82) |
| cases: numeric / recompute whole / part / none / mismatched | 11 cases: 3 / 0 / 1 / 2 / 0 | 33 cases: 25 / 5 / 8 / 11 / 1 |

**What they would need to lint clean** (for the owner; I changed none of it):

1. Every C:quantity that a formula names needs a `symbol` (2p6c: 2 quantities; aaaa: 26 quantities, 74 findings).
2. Formulas that do not parse need rewording into the grammar (18.8), or `{prose: …}` (2p6c: 4; aaaa: 37). The kinds are FG's
   list: lookups such as `base()`/`delta()`, aggregates, draws, and events, which belong in `on`.
3. A law's `reads`/`writes` must name exactly what its formula reads and writes (aaaa: 48 findings that a name is no quantity, and
   87 that a name is not known, mostly following from 1).
4. aaaa's cases a-conversation-pays (juice), a-bonfire (heat) and the-cap (juice) bear two laws that change one quantity, so each
   needs `procedure:` and its steps need `applies:`. six-days-at-the-top expects rivalProb 0.47, but the laws give 0.39575:
   mend the case or the law.
5. Expect/given keys written with spaces (not names) stay notes ("unreached"), not errors.

**Rulebooks against the prototype's** (written to the scratchpad only):

- aaaa whole: 1,963 lines against 1,961. 2p6c whole: 632 against 630. Each has the same law ids (173 and 45). The differences
  are the owner's opening line, ids in the rank table, "What the canon leaves unsaid" (the prototype says "texts"), a reaches count,
  "should and should-not", a column "Is also" beside "Moved by", and the rank note ("…unless the higher-numbered law is named as
  its exception" is dropped; exceptions are told under each law).
- aaaa for the player: 589 lines against 282. 38 laws are printed in full against 22. The prototype gives the laws that bind no one
  as a single line; mine prints every law that bears on the party, in full, under its rank. It also adds the party's quantities,
  procedures, acts, things, open questions, rulings and terms.

## For the owner

1. **Laws binding no one in a party's rulebook.** (a) Print them in full under their ranks (as now; the spec says a party's book
   holds every law that bears). (b) Print them as one line, as the prototype does. *Recommend (a), and add (b)'s line only if the book grows long.*
2. **A residual law for a party that names none.** It is now inherited from the nearest kin through `is` (a child falls to the
   patron's residual law). (a) Keep that. (b) Require each party to name its own. *Recommend (a).*
3. **A fabulaw with no `counts`.** This is an error now (counts-agree says to write them). (a) Keep that. (b) Make it a warning while the trials are mended. *Recommend (a).*
4. **"Whole" in measure** counts a case as whole when every expected name is reached and agrees. Names with spaces leave a case
   at "part". FG counted differently (8 whole against my 5). (a) Keep. (b) Ignore keys that are not names. *Recommend (a).*
5. **New words on a screen or in a tool's description (R6):** "bearing", "rulebook", "residual law", "When no other law speaks",
   "Session", the rulebook's headings ("What the canon leaves unsaid", "Where laws or passages collide", "Worked cases",
   "Laws with no rank"), SUPPLIED/RULED, the tool's line "A rulebook is a reading of the law, not legal advice.", the SKILL.md
   section, and the lean prompt's shortened line. All are drafts for your ruling. The opening line is yours verbatim.

## What is left, and why

- The viewer (index.html) is not this lane's. It can stand on GET `/api/fabulaw/check` (lint, counts, closure, measure), `/bearing`
  (`party`, repeated `reach`; JSON laws with rank, force, breach, unless, gaps, conflicts and cases, plus a residual entry) and `/rulebook`
  (`{text}`), and on POST `/rulebook` to write one.
- A derive lane can stand on `fabulaw.counts_of` and `closure_of` to fill the catalog, on `run_checks` through `fabula.lint`, on
  `recompute(law, case)` to test a case it writes, and on `Law.find` to resolve a party or reach by slug.
- Tracker entries are left for the coordinator. The trials are unchanged.

## Commits

See `git log v094-wave0..v094-lr`.
