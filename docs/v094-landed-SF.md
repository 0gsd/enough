# Landed: lane SF, stp/1 in enough (0.9.4)

Branch `v094-sf` (from `v094-wave0`, worktree `.claude/worktrees/v094-sf`), no PR (enough-dev lanes land through the
orchestrator). Commits, oldest first:

| Commit | What |
|---|---|
| `d4c5fa6` | **The manifest and the contract page**: `defaults/cosm/manifests/stp.manifest.cosm`, `docs/v094-stp-contract.md`; the registry's format lists in four shared tests gain `stp` |
| `836b232` | `enough/stp.py`, `tests/test_stp.py`, `tests/fixtures/stp/` (bakery: map, file, library) |
| `0b18a3b` | the lint never crashes on an unforeseen shape; the contract page carries every sentence the code says |
| (the next commit) | this note |

## What landed

- **The manifest** `stp/1`: `core: true`, file `<slug>.stp.cosm`, items under `nodes:`, header keys `oes, macrocosm,
  id, name, summary, sample, company, map, library, horizon, stage, solution, next-var`, modules O, E, R, S and the
  core's D, closed list `stance: [observed, given, assumed, derived]`, 33 own checks (5 of them warnings). The
  registry loads it with no problem and the generic reader (`enough/macrocosm.py`) reads and lints the fixture clean,
  listing the own checks as not run.
- **`enough/stp.py`** (standard library only; imports `formula` and `sipmath`, and `girraph` for the map's half of
  one check; no eval, no exec; works on Python 3.11 and 3.13):
  - its own reader and writer of the COSM YAML subset. `dumps(loads(t)) == t` for every file it reads: checked on
    647 COSM files of the repository (all byte-identical) and against PyYAML on 408 (the same values; it differs only
    on U+2028/U+2029/U+0085, which PyYAML takes as line breaks and the writer always escapes). A changed header key or
    item is written again whole in a canonical form; every other byte stays.
  - `lint(st, map_text=, library_text=, beside=True)`: the 13 envelope checks and the 33 own checks, each finding a
    plain sentence; the map and the library are read from beside the file unless given; checks that need them say
    "not run" without them.
  - helpers: `options`, `baseline`, `quantities`, `order` (dependency order under an option), `estimates_for`,
    `streams`, `next_stream`, `pinned`, `model_digest`, `stage_held`, `fixed_under_baseline`, `sip_name`,
    `library_sips` (the SIPs and links for `sipmath.write_library`), `recompute` (a run's results from the file and
    the library), `run_stale`, `shown` (a count rounded on screen only), `python -m enough.stp lint FILE`.
- **The fixture**: a village bakery that sells out of bread by ten (no company): a map of 14 nodes, three options, 12
  quantities, 6 estimates (one assumed), a link, 2 passmarks, a run of 1,000 trials, a settled decision, `stage:
  solved`. Its library is made by `sipmath.write_library` from `library_sips`, and its run equals `recompute`.

## Tests

`tests/test_stp.py`: **126 passed**. Every own check and every envelope check has a test that passes on the good file
and fails on a file broken in exactly that way (42 broken files plus map-moved, library-derived, status and
visibility). With `test_formula.py`, `test_sipmath.py`, the four girraph test files, `test_macrocosm.py`,
`test_ascribe.py`, `test_fabula.py`, `test_docoes.py`, `test_thym_spec.py`: **883 passed**. Also run after the
manifest landed: `test_cosm_api`, `test_macrocosm_spec`, `test_allograph_api`, `test_ascribe_module`,
`test_canon_package`, `test_dialectic_api`, `test_thym_versions`, `test_thym_moves`, `test_thym_host` (all passed).
`ty check enough/stp.py tests/test_stp.py`: all checks passed. The 45-minute suite was not run (the orchestrator's).

Shared files touched (one list each, `stp` added): `tests/test_macrocosm.py`, `tests/test_ascribe.py`,
`tests/test_fabula.py`, `tests/test_docoes.py`. No line in `enough/macrocosm.py` was needed: the registry finds every
`*.manifest.cosm`.

## The kinds and the checks

| Module | Kind | Required | Main fields |
|---|---|---|---|
| O Options | option | id, type, name, summary | baseline, takes, leaves, sets |
| E Estimates | quantity | id, type, name, symbol | unit, value, formula, from, read, outcome, answers |
| | estimate | id, type, of, var, stance | under, low/mid/high, percentiles, floor, ceiling, data, terms, given, question |
| | link | id, type, between, strength | moves |
| | passmark | id, type, name, of, test | |
| R Runs | run | id, type, at, trials, same-trials, read, results | engine, assumed |
| S Solution | decision | id, type, chose, over, because, run, by, on | would-change, review, settled {by, at, proposal} |
| D (core) | question, session | as the core | |

| Group | Checks |
|---|---|
| header and stage | header-shape, stage-agrees |
| formulas | symbol-unique, formula-names, sets-declared, one-source, no-cycle, derived-shown, count-unrounded (w) |
| cited figures | figure-cited, company-ref |
| options and map | option-baseline, option-takes, map-confirmed, map-moved (w) |
| estimates | estimate-of, estimate-range, estimate-fits, stream-unique, link-shape |
| passmarks | passmark-of, passmark-baseline |
| runs | run-pinned, run-same-trials, run-current (w), run-recomputes, library-derived |
| decision and solution | decision-shape, because-from-run, would-change-quantity, would-change-moved (w), decision-current (w), solution-settled |

The sentence each says is in `docs/v094-stp-contract.md`.

## The Meadow trial, converted (scratch only, not committed)

The trial's file with today's names (`nodes`, `S:decision`, `E:passmark` with `of`, `same-trials`, the company
reference written `ref:atom/meadow//M:pricebook/ledger`) lints with 5 errors and 3 warnings, each one a finding the
trial named: `next-var` missing (finding 5); `subscriptions-q3` cites a grant's file, which is neither a company
reference nor a published source (finding 7); the map was never confirmed; the run pins no model digest and no
streams (finding 6); `customers = round(...)` rounds a count (finding 14, warning); the run and so the decision are
out of date. Repaired (the figure given by the person, the map confirmed, `next-var: 10`), it adds the one finding
the trial's run hides: **it scores "pays for itself" for changing nothing**, which the baseline fixes (finding 9).
The trial's library agrees with its estimates (library-derived is clean). Its `because` writes figures in words
("seven chances in ten"), which the check does not read.

## Left, and why

- Yes-or-no events and short tables as estimates (named in `stp-estimates`): neither is a metalog; left for a later
  minor with the owner's word.
- `worth-asking` in a run (`stp-run` step 6): the ST lane's, with the run operation; the manifest keeps unknown fields.
- `enough/canon.py` does not yet know `.stp.cosm` or `.SIPmath` as file kinds : it changes
  listings and icons, so it is the ST or PN lane's.
- `enough/docoes.py` builds its reference's check vocabulary from the fabula's own checks only, so stp/1's 33 own
  checks do not become `R:check` items yet (the format and its kinds do). DocOES's owner's call; not looked into further.
- The figure check in `because` reads digits only (percent, `n in 10`, decimals, thousands commas).

## For the owner

1. **The decision's module letter.** S, "Solution" (recommended: the letters spell the pipeline map, O, E, R, S and
   the module ends in the solution); or N, the fabula's module of the same kind (one id form `N:decision/...` in both
   formats, but N means "Intent" there).
2. **The stance list.** `observed, given, assumed, derived` (recommended: plain, and `given` pairs with the estimate's
   `given: {by, on}`); or reuse the fabula's closed list (`axiom, observed, deduced, opinion, assumed, hearsay`), which has no word for a figure a person gives as an estimate.
3. **Figures in `because`.** Check digits only (recommended); or require a structured `cites:` list on the decision
   that names each run figure it uses.
4. **Yes-or-no events and short tables.** A later minor (recommended); or in 0.9.4, with a SIPmath shape we would
   have to choose.

New words for a ruling (R6), beyond the kinds already ruled: the module names **Options, Estimates, Runs, Solution**;
the stance **given** (a new sense) and **derived**; the fields **next-var, same-trials, moved-by, pull, settled,
proposal, streams, outcome, baseline, takes, leaves, sets, answers, under, var, floor, ceiling, percentiles,
would-change, review, engine**; the header key **sample**.

## What the next lanes stand on

- **ST (operations and tools)**: write through `Stp` and `dumps` (byte-stable; append items to `st.nodes`, set
  `st.header`); take a stream with `next_stream` and raise `next-var`; build the library with `library_sips` and
  `sipmath.write_library`; write a run as `{at, trials, same-trials: true, engine: stp.ENGINE, read: {model:
  model_digest, map, library, company, streams: streams(st)}, assumed, results: recompute(st, lib)}`; settle a
  decision with `settled: {by, at}` and set `solution` and `stage` (the bakery fixture shows each step); call `lint`
  after every write. `stage_held` says which step a file has reached.
- **PM (the readvisor)**: `estimate-fits` and `estimate-range` give the sentence to say back to the person for a
  lopsided or out-of-order range; `answers: map#q2` ties a quantity to the open issue it answers; assumed estimates
  are `stance: assumed` with `given.by: probability-manager`; `shown` gives the screen's figure.
- **Comprise (CV, CT, CX)**: carry `stp.py` beside `formula.py`, `sipmath.py` and `girraph.py` in one package
  (it imports them relatively); the manifest goes through the refresh script. Company figures are `from: {ref:
  'ref:atom/<slug>//<id>', field}` with `read: {value, etag, at}`; enough checks only the form, Comprise resolves it.
  A steward's acceptance is `settled: {by, at, proposal: <the decision proposal's id>}`.
