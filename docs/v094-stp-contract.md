# stp/1: the contract (lane SF, 0.9.4)

The page a spec writer works from. The manifest is `defaults/cosm/manifests/stp.manifest.cosm`; the reader and the own
checks are `enough/stp.py` (`python -m enough.stp lint FILE`). Where this page and the reader disagree, the reader wins
and this page is corrected. Words new to the suite are marked **(R6)** and wait for the owner's ruling.

## The file

One problem, one file, `<slug>.stp.cosm`, in the COSM YAML subset, declared `oes: stp/1`. Beside it: the map
`<slug>.girraph` (unchanged by this format) and the library `<slug>.SIPmath` (SIPmath 3.0 shape, derived from the
estimates: the file is the source, the library is not). Items are listed under `nodes:`, as in every other format.
A file read and written back with nothing changed is the same bytes; an item that changed is written again whole,
and every other item, comment and blank line stays as it was.

The pipeline's stages, in order, and where each lives:

| Stage | Held by |
|---|---|
| `map` | the header's `map` (the `.girraph` beside the file) |
| `options` | module O |
| `estimates` | module E: quantities, estimates, links, passmarks |
| `run` | module R |
| `decision` | module S: a decision not yet settled |
| `solved` | the header's `solution`: the option a settled decision chose |

## The header (the catalog)

| Key | Required | Holds |
|---|---|---|
| `oes` | yes | `stp/1` |
| `macrocosm` | no | the grammar version (`0.9.3`) |
| `id` | yes | `stp/<slug>` |
| `name` | yes | the problem in a line |
| `summary` | no | a sentence or two |
| `sample` | no | `true` on a published sample |
| `company` | no | Comprise only: `{atom: atom/<slug>, holotype: holotype/<slug>}` |
| `map` | yes | `{path, issue, confirmed: {at, by, sha256}}`: the map beside the file, its root issue (`q1`), and when the person confirmed it with its sha256 then |
| `library` | from the first estimate | `{path, entity, trials}`; `trials` is 1,000 when absent; `entity` is the SIPmath entity every stream draws under |
| `horizon` | no | `{from: YYYY-MM, months}` |
| `stage` | yes | `map`, `options`, `estimates`, `run`, `decision` or `solved` |
| `solution` | when solved | the `O:option` id the settled decision chose |
| `next-var` | from the first estimate | the stream high-water mark: above every stream an estimate has ever held |

## Modules and kinds

Letters: **O** options, **E** estimates (quantities, estimates, links, passmarks), **R** runs, **S** solution (the
decision), **D** inherited from the core (question, session). Ids are `<letter>:<kind>/<slug>`.

Why **S** for the decision: the trial's `C` was for "choice", a word now gone. `S` names the stage the module ends in
(solution) and keeps the file's letters spelling the pipeline (map, O, E, R, S). The alternative is `N`, the fabula's
module of the same kind (`N:decision`): one id form in both formats, at the price of a letter that means "Intent" in
the fabula and nothing in an STP. The owner decides at checkpoint B.

Every item may carry the envelope's `name`, `summary`, `status`, `visibility`, `provenance`, `pending`, `links`,
`stance` and `says` (a plain sentence or two shown beside it). `stance` is closed: `observed` (read from a company or a
published source, and cited), `given` (the person gave it) **(R6: a new sense)**, `assumed` (proposed and not yet
accepted; a run says how many it used), `derived` (worked out by a formula, the formula shown).

### O:option

| Field | Required | Holds |
|---|---|---|
| `name`, `summary` | yes | |
| `baseline` | on one | `true` on the option that changes nothing; every file with options has exactly one |
| `takes` | no | positions of the map, `map#p2`; one at most per issue |
| `leaves` | no | issues it does not answer or objections it leaves standing, `map#q3`, `map#a4` |
| `sets` | no | a formula setting declared quantities under this option (`cost = fee * 12`) |

### E:quantity

| Field | Required | Holds |
|---|---|---|
| `name` | yes | |
| `symbol` | yes | the plain name formulas use (`feed_churn`); unique; not a word or function of the grammar |
| `unit` | no | `count`, `share`, `USD`, `USD/month`, ...; `count` is kept as computed and rounded on screen only |
| `value` | one of | a fixed figure |
| `formula` | one of | a formula setting this symbol and only it; or the id of the item that gives it; or `{prose: ...}` (cannot be run) |
| `from` | one of | a cited figure: `{ref: 'ref:atom/<slug>//<id>', field}` (a company's, with `read`) or `{source, where}` (a published one, with `value`) |
| `read` | with a company `from` | `{value, etag, at}` as Comprise's lookup returned it |
| `outcome` | no | `true`: a run gives its range |
| `answers` | no | the open issue of the map the quantity's estimate answers, `map#q2` |

Under each option a quantity takes its value from exactly one place: `value`, `formula`, `from`, the option's estimate
of it (`under` that option), the estimate under no option, or the option's `sets`. An estimate `under` an option
replaces the estimate under none, for that option only.

### E:estimate

| Field | Required | Holds |
|---|---|---|
| `of` | yes | the quantity |
| `under` | no | the option it holds for; absent: every option without its own |
| `var` | yes | its stream: a whole number from 1, never reused, below the header's `next-var` |
| `stance` | yes | `given` or `assumed` (or `observed` when fitted from cited data) |
| `low`, `mid`, `high` | three-figure form | rising, at `percentiles` |
| `percentiles` | no | `[p, 50, 100 - p]`; `[10, 50, 90]` when absent |
| `floor`, `ceiling` | no | natural bounds, outside the three figures |
| `data`, `terms` | data form | the observations, and the metalog's terms (5 when absent) |
| `given` | no | `{by, on}`: who gave or proposed the figures, and when |
| `question` | no | the `D:question` it answers, when it was asked |

A draw is always an estimate of a quantity, never a function in a formula. The library's SIP for an estimate is named
by its slug with hyphens made underscores (`E:estimate/cut-second` -> `cut_second`) and draws as
`HDR_2_0(entity = library.entity, varId = var)`.

### E:link

| Field | Required | Holds |
|---|---|---|
| `between` | yes | two different estimates |
| `strength` | yes | `weak`, `medium`, `strong` (0.3, 0.5, 0.8), or a figure between 0 and 1 |
| `moves` | no | `together` (absent) or `apart` (the figure is negated) |

### E:passmark **(R6, ruled 2026-12-17)**

| Field | Required | Holds |
|---|---|---|
| `name` | yes | what passing means, in a line |
| `of` | yes | the quantity it measures |
| `test` | yes | one condition over declared symbols that reads `of`'s symbol (`leavers <= 30`) |

A passmark is **not scored for the baseline** when its measure is fixed there: under the baseline, the measure comes
out the same with every estimate at its low figure as at its high figure (a gain over changing nothing is always zero
for changing nothing). A run then writes no chance for it on the baseline's result.

### R:run

| Field | Required | Holds |
|---|---|---|
| `at` | yes | when, from the clock (`YYYY-MM-DDTHH:MM:SSZ`) |
| `trials` | yes | a whole number (the library's `trials`, 1,000 by default) |
| `same-trials` | yes | `true`: every option was run on the same trials, so trial 37 is the same future for each |
| `engine` | no | what made it (`enough.stp 1`) |
| `read` | yes | what it pinned: `model` (the sha256 of the file's O and E items), `map` `{path, sha256}`, `library` `{path, sha256}`, `company` `{<quantity>: {value, etag, at}}`, `streams` `{<estimate>: var}` |
| `assumed` | no | the assumed estimates it used |
| `results` | yes | one per option: `{option, chances: {<passmark>: share}, ranges: {<quantity>: {p10, p50, p90, mean}}, moved-by: {<quantity>: [{quantity, pull}]}}` |

Figures: a chance is the share of trials that pass, to 4 decimals; a range figure is kept to 6 significant digits,
as computed (a count is not rounded in the file); `ranges` holds every `outcome: true` quantity and every passmark's
measure; `p10`, `p50`, `p90` interpolate between sorted trials, `mean` is the plain mean. `moved-by` lists, for each
measure, the three estimated quantities whose draws have the strongest rank correlation with it (`pull`, to 2
decimals), none below 0.1, strongest first.

### S:decision

The fabula's `N:decision` (`chose`, `over`, `because`) with `run`, `would-change` and `review`.

| Field | Required | Holds |
|---|---|---|
| `chose` | yes | the option chosen |
| `over` | yes | the other options it was chosen over |
| `because` | yes | why, in the person's words; any figure written in digits (`71%`, `7 in 10`, `17,890`, `0.71`) must be one its run shows |
| `run` | yes | the run it rests on |
| `would-change` | no | `[{quantity, says}]`: a quantity that, coming out otherwise, would change the decision |
| `review` | no | when to look again (a date or a span) |
| `by`, `on` | yes | who decided and when |
| `settled` | no | `{by, at, proposal}`: who settled it and when. In enough the person settles it by confirming; in Comprise a steward settles it by accepting the decision proposal, named in `proposal` (Comprise's id; not resolved by enough) |

**The solution.** When a decision is settled, the header's `solution` is written as its `chose` and `stage` reads
`solved`. Before that a problem has a decision and no solution. When more than one decision is settled, the latest
(`settled.at`) gives the solution.

## The checks

The generic envelope checks run as in every format (duplicate-id, id-grammar, id-module, type, type-prefix,
identity-min, status, visibility, ref-grammar, ref-unresolved, closed-list, pending-shape, catalog-key). The own checks,
each with the sentence it says (`<...>` is filled in). Every one is an error unless marked warning. Checks that need the
map or the library say "not run: ..." when they are not at hand. A file whose shape no check foresaw never
crashes the lint: the phase that met it reports `load` with what it met.

| Check | Refuses with |
|---|---|
| `header-shape` | `The header needs <key>: <what it holds>.` / `map.confirmed needs at, by and sha256 (64 hex characters).` / `next-var must be a whole number from 1.` / `library.entity must be a whole number from 0.` / `library.trials must be a whole number from 1.` / `The header needs horizon: {from: YYYY-MM, months}.` / `The header needs company: {atom: atom/<slug>, holotype: holotype/<slug>}.` |
| `stage-agrees` | `stage says <said>, but the file holds a <held> stage: write stage: <held>.` |
| `symbol-unique` | `The symbol <s> is held by <other> too: give each quantity a symbol of its own.` / `<s> is not a plain name for a formula: use letters, digits and underscores, starting with a letter.` / `<s> is a word or function of the formula grammar: choose another symbol.` |
| `formula-names` | the grammar's own sentence (`formula.check`), or `The formula of <q> must set <symbol> and nothing else.` |
| `sets-declared` | `<option> sets <name>, which is not a declared quantity: declare it as an E:quantity with that symbol.` |
| `one-source` | `Under <option>, <q> has a value from both <a> and <b>: keep one.` / `Under <option>, nothing gives <q> a value: give it a value, a formula in arithmetic, a cited figure or an estimate.` (the second from stage `run` on, and only for a quantity the run reads under that option: a measure, what a passmark reads, and what those read in turn) |
| `no-cycle` | `Under <option>, <q> depends on itself: <a> reads <b> reads ... <a>.` |
| `derived-shown` | `<q> is derived: show how, in a formula.` |
| `count-unrounded` (warning) | `<q> counts, and its formula rounds: keep the fraction in the file; counts are rounded on screen only.` |
| `figure-cited` | `A cited figure is {ref, field} with read, or {source, where} with value; <q>'s from is neither.` / `<q> cites a published figure and needs its value.` |
| `company-ref` | `<ref> is not a company reference: write ref:atom/<slug>//<id>.` / `<q> cites the company, but the header names none.` / `<ref> cites atom/<x>, but the header's company is atom/<y>.` / `<q> cites the company and needs read: {value, etag, at}.` |
| `option-baseline` | `The options need one that changes nothing, marked baseline: true.` / `Only one option may be the baseline; <a> and <b> both say so.` |
| `option-takes` | `The map cannot be read: <the girraph reader's sentence>` / `<option> takes <ref>, which is not a position of the map.` / `<option> takes two positions on <issue>: <a> and <b>. Two positions on one issue are two options.` / `<ref> is not written map#<node id>.` / `<option> leaves <ref>, which is not an issue or an objection of the map.` / `<q> answers <ref>, which is not an issue of the map.` |
| `map-confirmed` | `The file has options, but the map is not confirmed: confirm it (map.confirmed) first.` |
| `map-moved` (warning) | `The map has changed since it was confirmed (sha256 <a>, now <b>): confirm it again, or say why it moved.` |
| `estimate-of` | `<e> is of <x>, which is not a quantity.` / `<e> is under <x>, which is not an option.` / `<q> has two estimates under <option or "no option">: <a> and <b>.` |
| `estimate-range` | `<e>: data is a list of at least three numbers.` / `<e>: terms is a whole number from 2 to 16.` / `<e>: floor must be a number.` / `<e>: the low, middle and high figures must rise: <l>, <m>, <h>.` / `<e>: the low figure <l> must be above the floor <f>.` / `<e>: the high figure <h> must be below the ceiling <c>.` / `<e>: percentiles are [p, 50, 100 - p], p between 0 and 50.` / `<e> needs low, mid and high, or data.` |
| `estimate-fits` | `<e>: ` + the SIPmath module's sentence (for a lopsided range: `The middle figure sits too close to the low one for this range: it must lie between 9% and 91% of the way from low to high, and it is at 5%. Give a floor, or move a figure.`) |
| `stream-unique` | `<e>: var must be a whole number from 1.` / `<e> and <f> both draw from stream <n>: give the newer one the header's next-var.` / `<e> draws from stream <n>, but next-var is <m>: raise next-var above every stream.` / `<e> draws from stream <n>, which <run> pinned for <f>: a stream is never reused; take next-var.` |
| `link-shape` | `<l> links two different estimates; <between> is not that.` / `<l>: strength is weak, medium, strong, or a figure between 0 and 1.` / `The links cannot all hold together; the weakest is <l>: weaken or drop it.` |
| `passmark-of` | `<p> is of <x>, which is not a quantity.` / `<p>'s test must be one condition: <sentence>.` / `<p>'s test does not read <symbol>, the quantity it is of.` |
| `passmark-baseline` | `<run> scores <p> for the baseline, but the baseline fixes <q>: leave it out there.` / `<run> does not score <p> for <option>.` |
| `run-pinned` | `<run> must pin the model's sha256: read.model.` / `<run> must pin the <map or library>'s path and sha256: read.<map or library>.` / `<run> must pin each estimate's stream: read.streams.` / `<run> must pin <q>'s value and etag: read.company.<q>.` |
| `run-same-trials` | `<run> must say same-trials: true; every option is run on the same trials.` / `<run>: trials must be a whole number from 1.` / `<run> has two results for <option>.` / `<run> has no result for <option>.` (only when the run is current) |
| `run-current` (warning) | `<run> is out of date: <what changed> since it was made. Run it again.` |
| `run-recomputes` | `<run>'s figure <option> <chances, ranges or moved-by> <key> is <said>; recomputed it is <got>.` (at most five per run) / `<run> cannot be recomputed: <why>` |
| `library-derived` | `The library has no SIP for <e> (<name>).` / `The library's SIP for <e> does not match its figures: make the library again.` / `The library's link for <l> does not match it: make the library again.` / the SIPmath module's sentence when the library does not read or a calibration trial does not recompute |
| `decision-shape` | `<d> chose <x>, which is not an option.` / `<d> is chosen over <x>, which is not another option.` / `<d> needs a because in words.` / `<d> rests on <x>, which is not a run.` / `settled needs by and at.` |
| `because-from-run` | `<d>'s because says <figure>, which its run does not show.` |
| `would-change-quantity` | `<d>'s would-change names <x>, which is not a quantity.` |
| `would-change-moved` (warning) | `<d>'s would-change names <q>, which the run does not show moving any result.` |
| `decision-current` (warning) | `<d> rests on <run>, which is out of date.` |
| `solution-settled` | `solution is <x>, but no settled decision chose it.` / `<d> is settled, so the header needs solution: <chose>.` / `solution is <x>, but the latest settled decision, <d>, chose <y>.` |

## Decisions taken where the findings left room

1. Items are listed under `nodes:` (as in every format), not the trial's `items:`.
2. The decision's letter is `S` (above). Settling is `settled: {by, at, proposal}` on the decision.
3. `stance` gains `given` and `derived` beside `observed` and `assumed` for STP only; the fabula's list is unchanged.
4. The stream high-water mark is the header key `next-var`.
5. A run also pins `model`, the sha256 of the file's O and E items in a canonical form (sorted JSON), so "the run is
   out of date" is one comparison for any change to an option, quantity, estimate, link or passmark; and `streams`,
   so a stream reused after its estimate was deleted is caught.
6. `ranges` use `p10`, `p50`, `p90`, `mean` (the ruled names); `moved-by` is kept per measure.
7. Passmark "fixed under the baseline" is decided without trials: the measure at every estimate's low figure equals
   it at every estimate's high figure.
8. A figure in `because` is checked when written in digits (percent, `n in d`, a decimal or a number with a thousands
   comma); figures in words and bare small whole numbers or years are prose and are not checked.
9. Linking is between estimates (the SIPs), not quantities.
10. Estimates from data use `data` and `terms`; a yes-or-no event and a short table (named in `stp-estimates`) are
    left for a later minor: neither is a metalog, and SIPmath 3.0 has no shape for them that we write.
11. A quantity's company figure is `from: {ref: 'ref:atom/<slug>//<id>', field}`; a published figure is
    `from: {source, where}` with `value`.
12. The map must be confirmed (`map.confirmed`) before options exist (`stp-options`' rule), and a map that moved since
    is a warning, not a refusal.
13. A quantity needs a value under an option only where that option's run reads it, so a quantity used by one option
    alone (a second baker's wages) is estimated `under` that option and nothing else.
14. The reader of the COSM YAML subset is enough/stp.py's own (standard library only), not PyYAML: it reads the
    subset as PyYAML does (checked on 408 of the repository's COSM files; it differs only on U+2028, U+2029 and U+0085,
    which PyYAML takes as line breaks and the writer always escapes), keeps dates as text, and writes floats with a
    point so YAML 1.1 readers read them as numbers.

## Helpers the next lanes stand on (`enough/stp.py`)

`load`, `loads`, `dumps`, `lint`, `options`, `baseline`, `quantities`, `order` (quantities in dependency order, under
an option), `estimates_for` (each quantity's estimate under an option), `streams`, `next_stream`, `pinned`,
`model_digest`, `stage_held`, `fixed_under_baseline`, `sip_name`, `library_sips` (the SIP specs the library must
hold), `recompute` (a run's results from the file and the library), `shown` (a figure as the screen shows it).
