"""The fabulaw: the laws of one continuity, read, checked, borne and told by rule (MacroCOSM OES 18.4.11, 18.4.12, and the
formula grammar of 18.8;
the design is docs/v094-fabulaw-design.md).

A fabulaw is a fabula of flavour `fabulaw`: a continuity's canon taken apart into its ranks, parties, reaches,
quantities, acts, procedures (whose steps are `T:event` items), laws, gaps and conflicts, with a residual law for every
party that acts. `enough/fabula.py` calls `run_checks` when the flavour is `fabulaw`, beside the fabula's own checks;
the generic reader (`enough/macrocosm.py`) and the manifest hold the kinds, fields and closed lists.

The checks (18.4.8), each by rule, each refusal a sentence that says what to write:

    closure-whole, law-ranked, breach-said, quantity-moved, act-governed (a note), power-held, discretion-held,
    procedure-whole, conflict-settled, counts-agree, exception-points, case-bears, supplied-said, ruling-said,
    formula-names, case-recomputed

Order, for `case-recomputed` (the owner's ruling, checkpoint A, 2026-12-17; 18.4.12's order rule): a case may name,
in `procedure`, the `C:procedure` it follows, and each step of a procedure (a `T:event` with `of` that procedure) names
in `applies` the `C:law` ids it applies. Those laws run in step order with `formula.run`; a law the case bears that no
step applies runs once every name it reads has its final value (a name a step writes has it once the last step that
writes it has run). A case that names no procedure is settled without an order (`formula.settle`), and one whose laws
change one quantity twice is told to name a procedure. The formula grammar is MacroCOSM OES 18.8.

Bearing (18.4.11): `bearing(volume, party, reaches)` gives every law that binds the party or a party it is, and every
law that binds nobody, narrowed when reaches are given to the laws with no reach or a reach that holds (a reach holds
when it is given or when a given reach lies within it, at any depth: a law of the city holds in the alley, and asking
about the city alone does not pull in a law of the alley); ordered by rank, then by the file; the party's residual law
last.

The rulebook (18.4.11): `rulebook(volume, party=None)` tells the law again by rule, whole or narrowed to one party by
bearing, and `entail_rulebook(path, party=None)` writes it beside the fabulaw and records it in the catalog's
`shorts` (`mode: rules`, `by: rules`, `entailed: apart`, and `party` for one party's). No model writes a word of it.

    python -m enough.fabulaw counts   <file>                 the catalog's counts and closure, recounted by rule
    python -m enough.fabulaw bearing  <file> <party> [reach…] the laws that bear on a party
    python -m enough.fabulaw rulebook <file> [--for <party>] [-o <out>]   print (or write) a rulebook; never records
    python -m enough.fabulaw measure  <file>                 formulas that parse, cases that recompute

Standalone: the standard library, `enough.macrocosm` and `enough.formula`; `entail_rulebook` reaches
`enough.fabulac_job` for its careful writer. No eval, no exec, no model.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable, Iterable

from . import fabula_names as _names
from . import formula as F
from . import macrocosm as mc

FLAVOUR = "fabulaw"
SUFFIX = _names.FABULAW_SUFFIX

CHECKS = ("closure-whole", "law-ranked", "breach-said", "quantity-moved", "act-governed", "power-held",
          "discretion-held", "procedure-whole", "conflict-settled", "counts-agree", "exception-points", "case-bears",
          "supplied-said", "ruling-said", "formula-names", "case-recomputed")
NOTES = ("act-governed",)
SEVERITY = {c: ("note" if c in NOTES else "error") for c in CHECKS}

FORCES = ("must", "must-not", "should", "should-not", "may", "can", "cannot", "counts-as", "holds")
DUTIES = ("must", "must-not")
GAP_STATES = ("open", "supplied", "ruled")
SETTLED_BY = ("rank", "exception", "later", "narrower", "ruling", "nothing")
COUNT_KEYS = ("ranks", "parties", "reaches", "things", "quantities", "acts", "procedures", "steps", "laws", "residual",
              "supplied", "ruled", "cases", "gaps", "open-gaps", "conflicts", "open-conflicts", "questions",
              "open-questions")
#: Field names pinned by the orchestrator (checkpoint A, 2026-12-17): a case's procedure, a step's laws.
CASE_PROCEDURE = "procedure"
STEP_APPLIES = "applies"
#: The rulebook's opening line, the owner's words (checkpoint A, 2026-12-17), exactly.
OPENING = "Compiled by rule from the fabulaw. A reading of the law, not legal advice, and it settles nothing."
OPEN_QUESTION_STATES = ("open",)

_ID_RE = re.compile(r"^[A-Z][A-Za-z0-9]*:[a-z][a-z0-9-]*/\S+$")
_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

Add = Callable[..., None]


# ---------------------------------------------------------------------------
# Small readers
# ---------------------------------------------------------------------------

def _ids(v: Any) -> list[str]:
    """The ids a reference field holds: a string or a list of them (anything else holds none)."""
    if isinstance(v, str):
        return [v] if v.strip() else []
    if isinstance(v, list):
        return [x for x in v if isinstance(x, str) and x.strip()]
    return []


def _given(v: Any) -> bool:
    """A field holds something: a value, or an open question that says what is owed."""
    if mc.is_pending(v):
        return True
    if isinstance(v, str):
        return bool(v.strip())
    return v is not None and v != [] and v != {}


def _kind_of(iid: str) -> str:
    """`C:law/x` -> `C:law`."""
    return iid.split("/", 1)[0] if isinstance(iid, str) else ""


def _slug(iid: str) -> str:
    return iid.split("/", 1)[1] if isinstance(iid, str) and "/" in iid else str(iid)


def _number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def ruled(d: dict) -> bool:
    """Given by ruling: the item's `provenance.mode` is `dialectic` (18.4.11)."""
    prov = d.get("provenance") if isinstance(d, dict) else None
    return isinstance(prov, dict) and prov.get("mode") == "dialectic"


def _sources(d: dict) -> list[str]:
    prov = d.get("provenance")
    srcs = prov.get("sources") if isinstance(prov, dict) else None
    return [s for s in srcs if isinstance(s, str)] if isinstance(srcs, list) else []


class Law:
    """A fabulaw indexed for its checks, its bearing and its rulebook: the catalog and the items' data, by id."""

    def __init__(self, catalog: dict, items: Iterable[dict], name: str = ""):
        self.cat = catalog if isinstance(catalog, dict) else {}
        self.nodes = [d for d in items if isinstance(d, dict) and isinstance(d.get("id"), str)]
        self.by_id: dict[str, dict] = {}
        for d in self.nodes:
            self.by_id.setdefault(d["id"], d)
        self.order = {d["id"]: i for i, d in enumerate(self.nodes)}
        self.name = name
        self.kinds: dict[str, list[dict]] = {}
        for d in self.nodes:
            self.kinds.setdefault(_kind_of(d["id"]), []).append(d)
        self.laws = self.of("C:law")
        self.rank_no: dict[str, Any] = {r["id"]: r.get("number") for r in self.of("C:rank")}
        self.written: dict[str, list[str]] = {}
        self.read: dict[str, list[str]] = {}
        self.governed: dict[str, list[str]] = {}
        for law in self.laws:
            for q in _ids(law.get("writes")):
                self.written.setdefault(q, []).append(law["id"])
            for q in _ids(law.get("reads")):
                self.read.setdefault(q, []).append(law["id"])
            for x in _ids(law.get("of")):
                self.governed.setdefault(x, []).append(law["id"])
        self.symbols: dict[str, str] = {}             # quantity id -> symbol
        for q in self.of("C:quantity"):
            s = q.get("symbol")
            if isinstance(s, str) and s.strip():
                self.symbols[q["id"]] = s.strip()

    @classmethod
    def of_volume(cls, vol: mc.Volume) -> "Law":
        name = Path(vol.catalog_file or vol.path.name).name
        return cls(vol.catalog, [it.data for it in vol.items.values()], name)

    @classmethod
    def of_file(cls, path: Path | str) -> "Law":
        p = Path(path)
        try:
            doc = mc.yaml_load(mc.read_text(p))
        except Exception as e:  # noqa: BLE001 - yaml's errors, said in a sentence
            raise ValueError(f"{p.name} does not read as YAML: {str(e).splitlines()[0]}") from None
        if not isinstance(doc, dict):
            raise ValueError(f"{p.name} does not read as a volume")
        nodes = doc.get("nodes") if isinstance(doc.get("nodes"), list) else []
        return cls({k: v for k, v in doc.items() if k != "nodes"}, nodes, p.name)

    def of(self, kind: str) -> list[dict]:
        return self.kinds.get(kind, [])

    def is_kind(self, iid: Any, kind: str) -> bool:
        return isinstance(iid, str) and iid in self.by_id and _kind_of(iid) == kind

    def rank_number(self, law: dict) -> float:
        n = self.rank_no.get(law.get("rank")) if isinstance(law.get("rank"), str) else None
        return n if _number(n) else float("inf")

    def ranked(self, laws: Iterable[dict]) -> list[dict]:
        """By rank (a lower number first), then in the order of the file."""
        return sorted(laws, key=lambda d: (self.rank_number(d), self.order.get(d["id"], 0)))

    # ----------------------------------------------------------------- parties and reaches
    def kin(self, party: str) -> list[str]:
        """A party and every party it is, at any depth, nearest first."""
        out: list[str] = []
        todo = [party]
        while todo:
            p = todo.pop(0)
            if p in out or not self.is_kind(p, "C:party"):
                continue
            out.append(p)
            todo += _ids(self.by_id[p].get("is"))
        return out

    def within(self, reach: str) -> list[str]:
        """A reach and every reach it lies within, at any depth."""
        out: list[str] = []
        todo = [reach]
        while todo:
            r = todo.pop(0)
            if r in out or not self.is_kind(r, "C:reach"):
                continue
            out.append(r)
            todo += _ids(self.by_id[r].get("within"))
        return out

    def residual_of(self, party: str) -> str | None:
        """The residual law that holds for a party: its own, else the nearest party it is that names one."""
        for p in self.kin(party):
            r = self.by_id[p].get("residual")
            if isinstance(r, str) and self.is_kind(r, "C:law"):
                return r
        return None

    def find(self, word: str, kind: str) -> str:
        """An id from an id or a bare slug of `kind`; a ValueError in a sentence when it names none or several."""
        w = (word or "").strip()
        if w in self.by_id and _kind_of(w) == kind:
            return w
        if w in self.by_id:
            raise ValueError(f"{w} is not {_a(kind)}")
        hits = [d["id"] for d in self.of(kind) if _slug(d["id"]) == w]
        if len(hits) == 1:
            return hits[0]
        if not hits:
            raise ValueError(f"{w!r} names no {kind} of this fabulaw; give one of its ids, {kind}/<slug>")
        raise ValueError(f"{w!r} names several items: {', '.join(hits)}")

    # ----------------------------------------------------------------- formulas
    def formula_of(self, law: dict, seen: tuple = ()) -> tuple[str, Any]:
        """`("formula", Formula)`, `("prose", text)`, `("none", None)` or `("error", sentence)` for a law's formula,
        a reference followed to the law that gives it."""
        if "formula" not in law:
            return ("none", None)
        try:
            how, got = F.formula_field(law["formula"], [d["id"] for d in self.laws])
        except F.FormulaError as e:
            return ("error", str(e))
        if how != "reference":
            return (how, got)
        if got in seen or got == law["id"]:
            return ("error", f"its formula names {got}, which names it back: one of them gives the formula")
        other = self.by_id.get(got)
        if other is None or "formula" not in other:
            return ("error", f"its formula names {got}, which gives no formula: write the formula on one of them")
        return self.formula_of(other, seen + (law["id"],))


def _a(word: str) -> str:
    w = word.split(":")[-1]
    return ("an " if w[:1].lower() in "aeiou" else "a ") + word


# ---------------------------------------------------------------------------
# Counts
# ---------------------------------------------------------------------------

def counts_of(law: Law) -> dict:
    """The catalog's `counts` (18.4.11), recounted by rule: the nineteen keys of COUNT_KEYS, each a whole number."""
    laws = law.laws
    gaps, conflicts, questions = law.of("P:gap"), law.of("P:conflict"), law.of("D:question")
    return {
        "ranks": len(law.of("C:rank")), "parties": len(law.of("C:party")), "reaches": len(law.of("C:reach")),
        "things": len(law.of("C:structure")), "quantities": len(law.of("C:quantity")), "acts": len(law.of("C:act")),
        "procedures": len(law.of("C:procedure")), "steps": len(law.of("T:event")), "laws": len(laws),
        "residual": sum(1 for d in laws if d.get("residual") is True),
        "supplied": sum(1 for d in laws if d.get("stance") == "assumed"),
        "ruled": sum(1 for d in laws if ruled(d)),
        "cases": len(law.of("P:case")), "gaps": len(gaps),
        "open-gaps": sum(1 for g in gaps if g.get("state") == "open"),
        "conflicts": len(conflicts),
        "open-conflicts": sum(1 for c in conflicts if c.get("settled-by") == "nothing"),
        "questions": len(questions),
        "open-questions": sum(1 for q in questions if (q.get("state") or "open") in OPEN_QUESTION_STATES),
    }


def closure_of(law: Law) -> list[str]:
    """The catalog's `closure`: the ids of the residual laws, in the order of the file."""
    return [d["id"] for d in law.laws if d.get("residual") is True]


# ---------------------------------------------------------------------------
# Recomputing a case (check case-recomputed)
# ---------------------------------------------------------------------------

def _places(v: Any) -> int:
    """How many places after the point a number is written to: 69.3 -> 1; 7 -> 0."""
    if isinstance(v, int):
        return 0
    s = repr(v)
    if "e" in s or "E" in s:
        s = format(Decimal(s), "f")
    return len(s.split(".", 1)[1].rstrip("0")) if "." in s else 0


def agrees(expected: Any, got: Any) -> bool:
    """The computed value, rounded half up to the places the expected number is written to, is that number."""
    if not _number(got):
        return False
    places = _places(expected)
    try:
        q = Decimal(1).scaleb(-places)
        return Decimal(repr(got)).quantize(q, rounding=ROUND_HALF_UP) == Decimal(repr(expected)).quantize(q)
    except (InvalidOperation, ValueError):
        return False


def recompute(law: Law, case: dict) -> dict:
    """Recompute one case from the formulas of the laws it bears, over its `given`, in the order of 18.4.12.

    Returns `{env, expected, matched, mismatched, unreached, errors}`: `expected` the numbers the case expects
    (`{name: value}`), `matched`/`unreached` names, `mismatched` `{name: (expected, got)}`, `errors` sentences."""
    out: dict[str, Any] = {"env": {}, "expected": {}, "matched": [], "mismatched": {}, "unreached": [], "errors": []}
    expect = case.get("expect") if isinstance(case.get("expect"), dict) else {}
    out["expected"] = {k: v for k, v in expect.items() if isinstance(k, str) and _number(v)}
    if not out["expected"]:
        return out
    given = case.get("given") if isinstance(case.get("given"), dict) else {}
    env: dict[str, Any] = {k: v for k, v in given.items()
                           if isinstance(k, str) and _NAME_RE.match(k) and (_number(v) or isinstance(v, bool))}
    out["env"] = env
    bears = [b for b in _ids(case.get("bears")) if law.is_kind(b, "C:law")]
    formulas: dict[str, Any] = {}
    for b in bears:
        how, got = law.formula_of(law.by_id[b])
        if how == "formula":
            formulas[b] = got
    ordered: list[str] = []
    proc = case.get(CASE_PROCEDURE)
    if isinstance(proc, str) and law.is_kind(proc, "C:procedure"):
        steps = [law.by_id[s] for s in _ids(law.by_id[proc].get("steps")) if law.is_kind(s, "T:event")]
        steps.sort(key=lambda s: s.get("number") if _number(s.get("number")) else float("inf"))
        for s in steps:
            ordered += [x for x in _ids(s.get(STEP_APPLIES)) if x in formulas]
    rest = [b for b in formulas if b not in ordered]
    where = case.get("id", "the case")
    ran: set[str] = set()                    # the laws whose formulas ran
    failed: set[str] = set()                 # the laws whose run is reported as an error

    def settle(ids: list[str]) -> None:
        if not ids:
            return
        try:
            F.settle([formulas[i] for i in ids], env, skip_unknown=True)
        except F.FormulaError as e:
            failed.update(ids)
            msg = str(e)
            if "is written by two statements" in msg and not ordered:
                writers = _two_writers(law, formulas, ids)
                out["errors"].append(f"{where}: two of the laws it bears change {writers}, and nothing orders "
                                     "them: name the procedure the case follows (procedure: <a C:procedure>), and "
                                     "in each step the laws it applies (applies: [<C:law ids>]). " + msg)
            else:
                out["errors"].append(f"{where}: {msg}")
            return
        # settle leaves out a statement that reads a name nothing gives; what it ran had all it reads
        ran.update(i for i in ids if F.reads(formulas[i]) <= set(env))

    if ordered:
        _by_steps(formulas, ordered, rest, env, ran, failed, out["errors"], where)
    else:
        settle(rest)
    reached = set().union(*(F.writes(formulas[i]) for i in ran)) if ran else set()
    spoiled = set().union(*(F.writes(formulas[i]) for i in failed)) if failed else set()
    for k, v in out["expected"].items():
        if k in spoiled:
            continue                         # its error is reported already
        if k not in reached or k not in env:
            out["unreached"].append(k)
        elif agrees(v, env[k]):
            out["matched"].append(k)
        else:
            out["mismatched"][k] = (v, env[k])
    return out


def _by_steps(formulas: dict, ordered: list[str], rest: list[str], env: dict, ran: set, failed: set,
              errors: list, where: str) -> None:
    """A case that names its procedure (18.4.12, the order rule): the laws the steps apply run in step order with
    `formula.run`; a law the case bears that no step applies runs once every name it reads (and every name it sets)
    has its final value, a name a step writes having it once the last step that writes it has run. A law left with
    nothing to give it what it reads is left out; laws left waiting on one another are an error."""
    last: dict[str, int] = {}
    for at, i in enumerate(ordered):
        for n in F.writes(formulas[i]):
            last[n] = at
    pending = list(rest)

    def ready(i: str, at: int) -> bool:
        f = formulas[i]
        others = set().union(*(F.writes(formulas[j]) for j in pending if j != i)) if len(pending) > 1 else set()
        for n in F.reads(f):
            if n not in env or last.get(n, -1) >= at or n in others:
                return False
        return all(last.get(n, -1) < at for n in F.writes(f))

    def drain(at: int) -> None:
        moved = True
        while moved:
            moved = False
            for i in list(pending):
                if ready(i, at):
                    pending.remove(i)
                    try:
                        F.run(formulas[i], env)
                        ran.add(i)
                    except F.FormulaError as e:
                        failed.add(i)
                        errors.append(f"{where}: {i}: {e}")
                    moved = True

    for at, i in enumerate(ordered):
        drain(at)
        if F.reads(formulas[i]) - set(env):
            continue
        try:
            F.run(formulas[i], env)
            ran.add(i)
        except F.FormulaError as e:
            failed.add(i)
            errors.append(f"{where}: {i}: {e}")
    drain(len(ordered))
    given_by_pending = set().union(*(F.writes(formulas[j]) for j in pending)) if pending else set()
    stuck = [i for i in pending if not (F.reads(formulas[i]) - set(env) - given_by_pending)]
    if stuck:
        failed.update(stuck)
        errors.append(f"{where}: {', '.join(stuck)} wait on one another, so none can run first: let one of them "
                      "read what the others do not set, or name them in the steps' applies in order")


def _two_writers(law: Law, formulas: dict, ids: list[str]) -> str:
    seen: dict[str, list[str]] = {}
    for i in ids:
        for n in F.writes(formulas[i]):
            seen.setdefault(n, []).append(i)
    twice = {n: w for n, w in seen.items() if len(w) > 1}
    return "; ".join(f"{n} ({', '.join(w)})" for n, w in sorted(twice.items())) or "one quantity"


def _fmt(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:.6g}"
    return str(v)


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------

class _Checks:
    def __init__(self, vol: mc.Volume, add: Add):
        self.v, self._add = vol, add
        self.L = Law.of_volume(vol)
        self.item = {it.id: it for it in vol.items.values()}

    def add(self, check: str, iid: str | None, msg: str, fld: str | None = None, *, severity: str | None = None):
        self._add(check, self.item.get(iid) if iid else None, msg, fld, severity=severity)

    def run(self) -> None:
        for check in CHECKS:
            getattr(self, check.replace("-", "_"))()

    # 1
    def closure_whole(self) -> None:
        L = self.L
        actors: dict[str, str] = {}
        for a in L.of("C:act"):
            for p in _ids(a.get("by")):
                actors.setdefault(p, a["id"])
        for p in L.of("C:party"):
            pid, r = p["id"], p.get("residual")
            if pid not in actors and r is None:
                continue
            if r is None and L.residual_of(pid):
                continue        # checkpoint B ruling 16: it falls to the residual law of the nearest kin it `is`
            if not isinstance(r, str) or not r.strip():
                self.add("closure-whole", pid, f"{pid} acts (it is in the by of {actors.get(pid)}) and names no "
                         "residual law: write residual: <the id of a C:law that has residual: true and binds it>",
                         "residual")
            elif not L.is_kind(r, "C:law"):
                self.add("closure-whole", pid, f"its residual, {r}, is not a law of this fabulaw: name a C:law",
                         "residual")
            elif L.by_id[r].get("residual") is not True:
                self.add("closure-whole", pid, f"its residual, {r}, does not say residual: true: write it on {r}",
                         "residual")
            elif pid not in _ids(L.by_id[r].get("binds")):
                self.add("closure-whole", pid, f"its residual, {r}, does not bind it: add {pid} to the binds of {r}",
                         "residual")

    # 2
    def law_ranked(self) -> None:
        L = self.L
        seen: dict[Any, str] = {}
        for r in L.of("C:rank"):
            n = r.get("number")
            if not isinstance(n, int) or isinstance(n, bool):
                self.add("law-ranked", r["id"], "a rank has a whole number: write number: <n>, a lower number "
                         "prevailing", "number")
                continue
            if n in seen:
                self.add("law-ranked", r["id"], f"{r['id']} and {seen[n]} share the number {n}: give each rank a "
                         "number of its own", "number")
            seen.setdefault(n, r["id"])
        for d in L.laws:
            rank = d.get("rank")
            if not L.is_kind(rank, "C:rank"):
                self.add("law-ranked", d["id"], "a law has a rank of this fabulaw: write rank: <a C:rank id>", "rank")
            if d.get("force") not in FORCES:
                self.add("law-ranked", d["id"], f"a law's force is one of {', '.join(FORCES)}"
                         + (f", not {d.get('force')!r}" if "force" in d else ": write force: <one of them>"),
                         "force")
            if not (isinstance(d.get("says"), str) and d["says"].strip()):
                self.add("law-ranked", d["id"], "a law says what it is: write says: <the law in one or two "
                         "sentences>", "says")

    # 3
    def breach_said(self) -> None:
        L = self.L
        for d in L.laws:
            if d.get("force") not in DUTIES:
                continue
            rank = L.by_id.get(d.get("rank")) if isinstance(d.get("rank"), str) else None
            if isinstance(rank, dict) and rank.get("breakable") is False:
                continue
            if "breach" not in d:
                self.add("breach-said", d["id"], "a duty of a breakable rank says what follows a breach: write "
                         "breach: {then: <what follows>, law: <the law that says so>}, or breach: none, or "
                         "breach: {pending: <the question>}", "breach")
            elif not (d["breach"] == "none" or mc.is_pending(d["breach"])
                      or (isinstance(d["breach"], dict) and _given(d["breach"].get("then")))):
                self.add("breach-said", d["id"], "breach is {then, law}, none, or {pending: …}: say what follows "
                         "in then", "breach")

    # 4
    def quantity_moved(self) -> None:
        L = self.L
        for q in L.of("C:quantity"):
            qid = q["id"]
            if "starts" not in q:
                self.add("quantity-moved", qid, "a quantity says where it starts: write starts: <its value when the "
                         "continuity starts>, or {pending: …}", "starts")
            if q.get("fixed") is not True and not L.written.get(qid):
                self.add("quantity-moved", qid, f"no law writes {qid} and it is not fixed: name it in the writes of "
                         "the law that changes it, or write fixed: true")
            for bound in ("floor", "ceiling"):
                if bound in q and not (isinstance(q[bound], dict) and _given(q[bound].get("then"))):
                    self.add("quantity-moved", qid, f"its {bound} says what happens there: write {bound}: "
                             "{at: <the bound>, then: <what happens>}", bound)
            if not L.read.get(qid) and not L.written.get(qid):
                self.add("quantity-moved", qid, "no law reads or writes it", severity="note")

    # 5
    def act_governed(self) -> None:
        for a in self.L.of("C:act"):
            if not self.L.governed.get(a["id"]):
                self.add("act-governed", a["id"], "no law names it in of; it falls to its parties' residual laws")

    # 6
    def power_held(self) -> None:
        for d in self.L.laws:
            if d.get("force") != "can":
                continue
            if not _ids(d.get("binds")):
                self.add("power-held", d["id"], "a power names who holds it: write binds: [<the C:party>]", "binds")
            if not _ids(d.get("of")):
                self.add("power-held", d["id"], "a power names what it can change: write of: [<the act, thing or "
                         "quantity>]", "of")

    # 7
    def discretion_held(self) -> None:
        for d in self.L.laws:
            if "left-to" not in d:
                continue
            lt = d["left-to"]
            if not (isinstance(lt, dict) and _given(lt.get("who"))):
                self.add("discretion-held", d["id"], "left-to names who the choice is left to: write left-to: "
                         "{who: <a C:party>, how: <how they choose>}", "left-to")

    # 8
    def procedure_whole(self) -> None:
        L = self.L
        for p in L.of("C:procedure"):
            pid = p["id"]
            steps = _ids(p.get("steps"))
            if not steps:
                self.add("procedure-whole", pid, "a procedure lists its steps: write steps: [<T:event ids>, in "
                         "order]", "steps")
            numbers = []
            for s in steps:
                if not L.is_kind(s, "T:event"):
                    self.add("procedure-whole", pid, f"{s} is not a step (a T:event) of this fabulaw", "steps")
                    continue
                st = L.by_id[s]
                numbers.append(st.get("number"))
                if st.get("of") != pid:
                    self.add("procedure-whole", s, f"{s} is a step of {pid}: write of: {pid}", "of")
                if not _given(st.get("agent")):
                    self.add("procedure-whole", s, "a step names the party that takes it: write agent: <a C:party>",
                             "agent")
                for x in _ids(st.get(STEP_APPLIES)):
                    if not L.is_kind(x, "C:law"):
                        self.add("procedure-whole", s, f"a step applies laws: {x} is not a C:law of this fabulaw",
                                 STEP_APPLIES)
            if steps and numbers and numbers != list(range(1, len(numbers) + 1)):
                self.add("procedure-whole", pid, "its steps are numbered from 1 with no gap, in the order steps "
                         f"lists them: they say {', '.join(_fmt(n) for n in numbers)}", "steps")
            for f in ("starts", "ends"):
                if not _given(p.get(f)):
                    self.add("procedure-whole", pid, f"a procedure says when it {f[:-1]}s: write {f}: <in words>", f)

    # 9
    def conflict_settled(self) -> None:
        L = self.L
        for c in L.of("P:conflict"):
            cid = c["id"]
            of = _ids(c.get("of"))
            passages = c.get("passages") if isinstance(c.get("passages"), list) else []
            if not of:
                self.add("conflict-settled", cid, "a conflict names the law or laws it is about: write of: [<C:law "
                         "ids>]", "of")
            for x in of:
                if not L.is_kind(x, "C:law"):
                    self.add("conflict-settled", cid, f"{x} is not a law of this fabulaw", "of")
            if len(of) < 2 and len(passages) < 2:
                self.add("conflict-settled", cid, "a conflict has two sides: two laws in of, or one law and two "
                         "places in passages that state it differently")
            how = c.get("settled-by")
            wins = c.get("wins")
            if how == "nothing":
                if not L.is_kind(c.get("asked"), "D:question"):
                    self.add("conflict-settled", cid, "an unsettled conflict names the question that asks: write "
                             "asked: <a D:question>", "asked")
            elif how is not None:
                if not _given(wins):
                    self.add("conflict-settled", cid, "a settled conflict says what prevails: write wins: <a C:law "
                             "id, or a reading in words>", "wins")
                elif isinstance(wins, str) and _ID_RE.match(wins) and wins not in L.by_id:
                    self.add("conflict-settled", cid, f"wins names {wins}, which is not an item of this fabulaw",
                             "wins")

    # 10
    def counts_agree(self) -> None:
        L, cat = self.L, self.L.cat
        want = counts_of(L)
        got = cat.get("counts")
        if not isinstance(got, dict):
            self.add("counts-agree", None, "a fabulaw's catalog holds counts, by rule: write counts: "
                     + _flow(want) + " (python -m enough.fabulaw counts <file> prints it)", "counts")
        else:
            extra = [k for k in got if k not in COUNT_KEYS]
            if extra:
                self.add("counts-agree", None, f"counts holds {', '.join(map(str, extra))}, which a fabulaw does not "
                         f"count: its keys are {', '.join(COUNT_KEYS)}", "counts")
            for k in COUNT_KEYS:
                if got.get(k) != want[k]:
                    self.add("counts-agree", None, f"counts.{k} says {_fmt(got.get(k)) if k in got else 'nothing'}, "
                             f"and a recount gives {want[k]}: write {k}: {want[k]}", f"counts.{k}")
        closure = closure_of(L)
        said = cat.get("closure")
        if not isinstance(said, list) or sorted(map(str, said)) != sorted(closure):
            self.add("counts-agree", None, "closure lists the residual laws, by rule: write closure: ["
                     + ", ".join(closure) + "]", "closure")

    # 11
    def exception_points(self) -> None:
        L = self.L
        for d in L.laws:
            un = d.get("unless")
            if un is None:
                continue
            if not isinstance(un, list):
                self.add("exception-points", d["id"], "unless is a list of {when, then, law}", "unless")
                continue
            for i, u in enumerate(un):
                fld = f"unless[{i}]"
                if not isinstance(u, dict) or not _given(u.get("when")) or not _given(u.get("then")):
                    self.add("exception-points", d["id"], "an exception says when it holds and what holds then: "
                             "write {when: <in words>, then: <what holds instead>, law: <the law that makes it>}",
                             fld)
                    continue
                x = u.get("law")
                if x is None:
                    continue
                if not L.is_kind(x, "C:law"):
                    self.add("exception-points", d["id"], f"{x} is not a law of this fabulaw", f"{fld}.law")
                elif L.rank_number(L.by_id[x]) > L.rank_number(d):
                    self.add("exception-points", d["id"], f"{x} is of a lower rank than the law it excepts: an "
                             "exception is made by a law of the same rank or a higher one", f"{fld}.law")

    # 12
    def case_bears(self) -> None:
        L = self.L
        for c in L.of("P:case"):
            cid = c["id"]
            for f in ("given", "expect"):
                if not _given(c.get(f)):
                    self.add("case-bears", cid, f"a worked case says what is {'given' if f == 'given' else 'expected'}"
                             f": write {f}: {{<name>: <value>, …}}", f)
            bears = _ids(c.get("bears"))
            if not bears:
                self.add("case-bears", cid, "a case names the laws it exercises: write bears: [<C:law ids>]", "bears")
            for b in bears:
                if not L.is_kind(b, "C:law"):
                    self.add("case-bears", cid, f"{b} in bears is not a law of this fabulaw", "bears")
            proc = c.get(CASE_PROCEDURE)
            if proc is not None and not L.is_kind(proc, "C:procedure"):
                self.add("case-bears", cid, f"procedure names {proc}, which is not a C:procedure of this fabulaw",
                         CASE_PROCEDURE)

    # 13
    def supplied_said(self) -> None:
        L = self.L
        closers: dict[str, list[str]] = {}
        for g in L.of("P:gap"):
            closed = _ids(g.get("closed-by"))
            for x in closed:
                closers.setdefault(x, []).append(g["id"])
            state = g.get("state")
            if state == "open" and closed:
                self.add("supplied-said", g["id"], "an open gap has nothing that closes it: empty closed-by, or "
                         "write state: supplied or state: ruled", "state")
            elif state in ("supplied", "ruled") and not closed:
                self.add("supplied-said", g["id"], f"a {state} gap names the laws that close it: write closed-by: "
                         "[<C:law ids>], or state: open", "closed-by")
        for d in L.laws:
            if d.get("stance") != "assumed":
                continue
            gaps = closers.get(d["id"], [])
            if not gaps:
                self.add("supplied-said", d["id"], "a supplied law closes a gap: name it in that gap's closed-by")
            elif not set(gaps) & set(_sources(d)):
                self.add("supplied-said", d["id"], f"a supplied law names the gap it closes in its sources: add "
                         f"{gaps[0]} to provenance.sources", "provenance.sources")

    # 14
    def ruling_said(self) -> None:
        L = self.L
        for d in L.nodes:
            if not ruled(d):
                continue
            sessions = [s for s in _sources(d) if s.startswith("D:session/")]
            if not sessions or any(s not in L.by_id for s in sessions):
                self.add("ruling-said", d["id"], "an item given by ruling names, in provenance.sources, the session "
                         "it was given in, a D:session of this fabulaw", "provenance.sources")
            if d.get("stance") == "assumed":
                self.add("ruling-said", d["id"], "an item given by ruling is not assumed: write stance: axiom",
                         "stance")
        for g in L.of("P:gap"):
            shut = [L.by_id[x] for x in _ids(g.get("closed-by")) if x in L.by_id]
            if g.get("state") == "ruled" and not any(ruled(x) for x in shut):
                self.add("ruling-said", g["id"], "a ruled gap is closed by a law given by ruling (provenance.mode: "
                         "dialectic): name it in closed-by, or write state: supplied or open", "closed-by")
            if g.get("state") == "supplied" and not any(x.get("stance") == "assumed" for x in shut):
                self.add("ruling-said", g["id"], "a supplied gap is closed by a supplied law (stance: assumed): name "
                         "it in closed-by, or write the state the gap is in", "closed-by")
        for c in L.of("P:conflict"):
            if c.get("settled-by") == "ruling":
                w = c.get("wins")
                if not (isinstance(w, str) and w in L.by_id and ruled(L.by_id[w])):
                    self.add("ruling-said", c["id"], "a conflict settled by ruling names, in wins, the law given by "
                             "ruling that prevails", "wins")
        for q in L.of("D:question"):
            if q.get("state") != "answered":
                continue
            answers = q.get("answers") if isinstance(q.get("answers"), list) else []
            last = answers[-1] if answers and isinstance(answers[-1], dict) else {}
            s = last.get("session")
            sid = s if isinstance(s, str) and s.startswith("D:session/") else f"D:session/{s}"
            if not (isinstance(s, str) and sid in L.by_id):
                self.add("ruling-said", q["id"], "an answered question names the session its answer was given in: "
                         "write session: <a D:session> on the answer", "answers")
            settled = q.get("settled") if isinstance(q.get("settled"), dict) else {}
            if not _ids(settled.get("wrote")):
                self.add("ruling-said", q["id"], "an answered question says what its answer was written into: write "
                         "settled: {at, wrote: [<ids>]}", "settled")

    # 15
    def formula_names(self) -> None:
        L = self.L
        by_symbol: dict[str, str] = {}
        for q in L.of("C:quantity"):
            s = q.get("symbol")
            if s is None:
                continue
            if not isinstance(s, str) or not _NAME_RE.match(s.strip()) or s.strip() in F.WORDS:
                self.add("formula-names", q["id"], "a symbol is one name a formula can use: a letter or _, then "
                         "letters, digits or _, and not if, else, and or or", "symbol")
                continue
            if s.strip() in F.FUNCTIONS:
                self.add("formula-names", q["id"], f"{s} is a function of the grammar: choose another symbol",
                         "symbol")
            if s.strip() in by_symbol:
                self.add("formula-names", q["id"], f"{by_symbol[s.strip()]} already has the symbol {s}: give each "
                         "quantity a symbol of its own", "symbol")
            by_symbol.setdefault(s.strip(), q["id"])
        symbols = set(by_symbol)
        prose = 0
        for d in L.laws:
            if "formula" not in d:
                continue
            try:
                how, got = F.formula_field(d["formula"], [x["id"] for x in L.laws])
            except F.FormulaError as e:
                self.add("formula-names", d["id"], str(e), "formula")
                continue
            if how == "prose":
                prose += 1
                continue
            if how == "reference":
                how2, why = L.formula_of(d)
                if how2 == "error":
                    self.add("formula-names", d["id"], why, "formula")
                continue
            text = d["formula"]
            for finding in F.check(text, symbols):
                self.add("formula-names", d["id"], finding, "formula")
            reads, writes = F.reads(got), F.writes(got)
            for n in sorted(writes - symbols):
                self.add("formula-names", d["id"], f"its formula sets {n}, which is no quantity's symbol: write "
                         f"symbol: {n} on the quantity it sets", "formula")
            self._exactly(d, "reads", reads)
            self._exactly(d, "writes", writes)
        if prose:
            self.add("formula-names", None, f"{prose} formula{'s are' if prose != 1 else ' is'} written in words "
                     "({prose: …}); the aim is a number that only goes down", "formula", severity="note")

    def _exactly(self, d: dict, fld: str, names: frozenset) -> None:
        L = self.L
        listed = _ids(d.get(fld))
        said: set[str] = set()
        for q in listed:
            if not L.is_kind(q, "C:quantity"):
                continue
            s = L.symbols.get(q)
            if s is None:
                self.add("formula-names", d["id"], f"{q} is in its {fld} and has no symbol: write symbol: <the name "
                         "its formulas use> on it", fld)
                continue
            said.add(s)
            if s not in names:
                self.add("formula-names", d["id"], f"its {fld} lists {q} ({s}), which its formula does not "
                         f"{'read' if fld == 'reads' else 'set'}: take it out of {fld}", fld)
        by_sym = {s: q for q, s in L.symbols.items()}
        for n in sorted(names - said):
            if n in by_sym:
                self.add("formula-names", d["id"], f"its formula {'reads' if fld == 'reads' else 'sets'} {n}: add "
                         f"{by_sym[n]} to its {fld}", fld)

    # 16
    def case_recomputed(self) -> None:
        L = self.L
        for c in L.of("P:case"):
            got = recompute(L, c)
            for e in got["errors"]:
                self.add("case-recomputed", c["id"], e, "expect")
            for k, (want, have) in got["mismatched"].items():
                self.add("case-recomputed", c["id"], f"it expects {k} = {_fmt(want)}, and the laws it bears give "
                         f"{_fmt(have)}: mend the case or the law", f"expect.{k}")
            for k in got["unreached"]:
                why = "" if _NAME_RE.match(k) else (" (it is not a name a formula can set: one word of letters, "
                                                     "digits and _)")
                self.add("case-recomputed", c["id"], f"no formula of the laws it bears reaches {k}{why}",
                         f"expect.{k}", severity="note")


def _flow(d: dict) -> str:
    return "{" + ", ".join(f"{k}: {v}" for k, v in d.items()) + "}"


def run_checks(volume: mc.Volume, add: Add) -> dict[str, str]:
    """Every fabulaw check over one volume, each problem through `add(check, item, message, field, severity=)`.
    Returns the checks it could not measure, {check: why}: none."""
    _Checks(volume, add).run()
    return {}


def measure(law: Law) -> dict:
    """Formulas and cases, counted: `{formulas, parse, prose, references, errors, cases, numeric, whole, part,
    none, mismatched}`."""
    out = dict.fromkeys(("formulas", "parse", "prose", "references", "errors", "cases", "numeric", "whole", "part",
                         "none", "mismatched"), 0)
    for d in law.laws:
        if "formula" not in d:
            continue
        out["formulas"] += 1
        try:
            how, _ = F.formula_field(d["formula"], [x["id"] for x in law.laws])
        except F.FormulaError:
            out["errors"] += 1
            continue
        out[{"formula": "parse", "prose": "prose", "reference": "references"}[how]] += 1
    for c in law.of("P:case"):
        out["cases"] += 1
        got = recompute(law, c)
        if not got["expected"]:
            continue
        out["numeric"] += 1
        if got["mismatched"]:
            out["mismatched"] += 1
        elif got["matched"] and not got["unreached"]:
            out["whole"] += 1
        elif got["matched"]:
            out["part"] += 1
        else:
            out["none"] += 1
    return out


# ---------------------------------------------------------------------------
# Bearing
# ---------------------------------------------------------------------------

def _entry(L: Law, d: dict, kin: set[str]) -> dict:
    lid = d["id"]
    return {
        "id": lid, "name": d.get("name") or lid, "force": d.get("force"), "rank": d.get("rank"),
        "rank_number": L.rank_no.get(d.get("rank")) if isinstance(d.get("rank"), str) else None,
        "says": d.get("says"), "binds": "party" if kin & set(_ids(d.get("binds"))) else "nobody",
        "reach": _ids(d.get("reach")), "unless": d.get("unless") or [], "breach": d.get("breach"),
        "residual": d.get("residual") is True, "marks": marks(L, d),
        "conflicts": [c["id"] for c in L.of("P:conflict") if lid in _ids(c.get("of"))],
        "gaps": [g["id"] for g in L.of("P:gap") if lid in _ids(g.get("near"))],
        "cases": [c["id"] for c in L.of("P:case") if lid in _ids(c.get("bears"))],
    }


def bearing_laws(L: Law, party: str, reaches: Iterable[str] = ()) -> tuple[list[dict], dict | None]:
    """The laws that bear on a party (18.4.11, with the owner's ruling on reaches), ranked, and its residual law apart:
    `(laws, residual)`; the residual is not among `laws`."""
    kin = set(L.kin(party))
    given = list(reaches)
    held: set[str] = set()
    for r in given:
        held.update(L.within(r))
    out = []
    for d in L.laws:
        binds = set(_ids(d.get("binds")))
        if binds and not (kin & binds):
            continue
        rs = _ids(d.get("reach"))
        if given and rs and not (held & set(rs)):
            continue
        out.append(d)
    rid = L.residual_of(party)
    out = [d for d in L.ranked(out) if d["id"] != rid]
    return out, (L.by_id[rid] if rid else None)


def bearing(volume: mc.Volume | Law | Path | str, party: str, reaches: Iterable[str] = ()) -> dict:
    """`bearing(party, reaches)`, by rule: `{party, kin, reaches, held, laws: [entry…], residual: entry | None}`.
    `party` and each reach are ids or bare slugs; a ValueError in a sentence when one names nothing."""
    L = _law(volume)
    pid = L.find(party, "C:party")
    rids = [L.find(r, "C:reach") for r in reaches]
    laws, res = bearing_laws(L, pid, rids)
    kin = set(L.kin(pid))
    held = sorted({x for r in rids for x in L.within(r)}, key=lambda x: L.order.get(x, 0))
    return {"party": pid, "kin": L.kin(pid), "reaches": rids, "held": held,
            "laws": [_entry(L, d, kin) for d in laws], "residual": _entry(L, res, kin) if res else None}


def _law(x: Any) -> Law:
    if isinstance(x, Law):
        return x
    if isinstance(x, mc.Volume):
        return Law.of_volume(x)
    return Law.of_file(x)


# ---------------------------------------------------------------------------
# The rulebook
# ---------------------------------------------------------------------------

def marks(L: Law, d: dict) -> list[str]:
    out = [str(d.get("force") or "")]
    if d.get("residual") is True:
        out.append("residual")
    if d.get("stance") == "assumed":
        out.append("SUPPLIED")
    elif ruled(d):
        out.append("RULED")
    elif d.get("stance") in ("deduced", "opinion", "axiom", "hearsay"):
        out.append(str(d["stance"]))
    if d.get("fixed") is True:
        out.append("fixed")
    return [m for m in out if m]


def _cell(v: Any) -> str:
    return str(v).replace("|", "/").replace("\n", " ")


class _Teller:
    def __init__(self, L: Law, party: str | None):
        self.L, self.party = L, party
        self.out: list[str] = []

    def w(self, line: str = "") -> None:
        self.out.append(line)

    def name(self, ref: Any) -> str:
        L = self.L
        if isinstance(ref, dict):
            if mc.is_pending(ref):
                return f"*(not said: {ref.get('pending')})*"
            if set(ref) == {"prose"}:
                return str(ref["prose"])
            return "; ".join(f"{k}: {self.name(v)}" for k, v in ref.items())
        if isinstance(ref, list):
            return ", ".join(self.name(x) for x in ref)
        if isinstance(ref, bool):
            return "yes" if ref else "no"
        if isinstance(ref, str):
            base = ref.split("#", 1)[0]
            if base in L.by_id:
                return f"{L.by_id[base].get('name') or base} (`{ref}`)"
        return "" if ref is None else str(ref)

    def kv(self, v: Any) -> str:
        if isinstance(v, dict):
            return ", ".join(f"{a} = {self.kv(b)}" for a, b in v.items())
        if isinstance(v, list):
            return "[" + ", ".join(self.kv(x) for x in v) + "]"
        return _fmt(v)

    def law(self, d: dict) -> None:
        w, L = self.w, self.L
        w(f"**{d.get('name') or d['id']}** · `{d['id']}` · {' · '.join(marks(L, d))}")
        w()
        w(str(d.get("says") or ""))
        w()
        rows = []
        if d.get("binds"):
            rows.append("binds: " + self.name(d["binds"]))
        if d.get("reach"):
            rows.append("where and when: " + self.name(d["reach"]))
        if d.get("when"):
            rows.append("when: " + self.name(d["when"]))
        if "formula" in d:
            f = d["formula"]
            rows.append("formula: " + (f"`{f}`" if isinstance(f, str) and f not in L.by_id else self.name(f)))
        if d.get("on"):
            rows.append("applied on: " + self.name(d["on"]))
        if d.get("reads"):
            rows.append("reads: " + self.name(d["reads"]))
        if d.get("writes"):
            rows.append("writes: " + self.name(d["writes"]))
        for u in d.get("unless") if isinstance(d.get("unless"), list) else []:
            if isinstance(u, dict):
                rows.append(f"unless {self.name(u.get('when'))}: {self.name(u.get('then'))}"
                            + (f" ({self.name(u['law'])})" if u.get("law") else ""))
        if "breach" in d:
            b = d["breach"]
            if isinstance(b, dict) and "then" in b:
                rows.append("if broken: " + self.name(b["then"]) + (f" ({self.name(b['law'])})" if b.get("law")
                                                                   else ""))
            else:
                rows.append("if broken: " + ("nothing follows" if b == "none" else self.name(b)))
        if isinstance(d.get("left-to"), dict):
            lt = d["left-to"]
            rows.append(f"left to: {self.name(lt.get('who'))}" + (f", by {self.name(lt['how'])}" if lt.get("how")
                                                                  else ""))
        if d.get("enforced-by") and d["enforced-by"] != "itself":
            rows.append("enforced by: " + self.name(d["enforced-by"]))
        if d.get("values"):
            rows.append("values: " + "; ".join(self.kv(r) for r in d["values"]) if isinstance(d["values"], list)
                        else "values: " + self.kv(d["values"]))
        srcs = _sources(d)
        rows.append("source: " + (", ".join(srcs) if srcs else "none"))
        for r in rows:
            w("- " + r)
        w()

    def tell(self) -> str:
        L, w, party = self.L, self.w, self.party
        cat = L.cat
        title = cat.get("name") or cat.get("id") or L.name
        title = str(title).strip("'\"")
        if party:
            laws, res = bearing_laws(L, party)
            kin = L.kin(party)
        else:
            laws, res, kin = L.ranked(L.laws), None, []
        shown = [d for d in laws] + ([res] if res else [])
        ids = {d["id"] for d in shown}
        w(OPENING)
        w()
        w(f"# The law of {title}" + (f", for {L.by_id[party].get('name') or party}" if party else ""))
        w()
        w(f"*A rulebook, told by rule from `{L.name}`" + (f", narrowed by bearing to `{party}`" if party else "")
          + ". Every law carries its id; where this page and the fabulaw differ, the fabulaw governs.*")
        w()
        atem = cat.get("atem")
        if isinstance(atem, dict) and isinstance(atem.get("line"), str):
            w(atem["line"])
            w()
        cont = cat.get("continuity") if isinstance(cat.get("continuity"), dict) else {}
        if cont:
            clock = cont.get("clock") if isinstance(cont.get("clock"), dict) else {}
            w(f"**The continuity.** {self.name(cont.get('bounds'))}"
              + (f" **Clock.** {self.name(clock.get('says'))}" if clock.get("says") else ""))
            w()
        c = counts_of(L)
        def n(k: str, one: str, many: str) -> str:
            return f"{c[k]} {one if c[k] == 1 else many}"
        w(f"**By count.** {n('laws', 'law', 'laws')} in {n('ranks', 'rank', 'ranks')}, of which {c['residual']} "
          f"{'is' if c['residual'] == 1 else 'are'} residual, {c['ruled']} given by ruling and {c['supplied']} "
          f"supplied; {n('parties', 'party', 'parties')}; {n('reaches', 'reach', 'reaches')}; "
          f"{n('quantities', 'quantity', 'quantities')}; {n('acts', 'act', 'acts')}; "
          f"{n('procedures', 'procedure', 'procedures')} of {n('steps', 'step', 'steps')}; "
          f"{n('things', 'thing', 'things')}; {n('cases', 'worked case', 'worked cases')}; {n('gaps', 'gap', 'gaps')} "
          f"({c['open-gaps']} open); {n('conflicts', 'conflict', 'conflicts')} ({c['open-conflicts']} unsettled); "
          f"{n('questions', 'question', 'questions')} ({c['open-questions']} open)."
          + (f" Of the laws, {len(shown)} bear{'s' if len(shown) == 1 else ''} on this party." if party else ""))
        w()
        w("**How to read a law.** `must` and `must-not` are duties, and a duty of a breakable rank says what follows a "
          "breach. `should` and `should-not` are manners. `may` is a liberty. `can` is a power and `cannot` its "
          "absence. `counts-as` defines. `holds` is how the world is. A law marked SUPPLIED is a default made where "
          "the canon is silent, and the gap it closes says so. A law marked RULED was given by the owner of the "
          "continuity in a session the fabulaw records, and stands as the canon does. A residual law is what holds "
          "for a party when no other law speaks.")
        w()
        # ranks
        ranks = sorted(L.of("C:rank"), key=lambda r: r.get("number") if _number(r.get("number")) else float("inf"))
        w("## Ranks")
        w()
        w("A law of a lower number prevails over a law of a higher number.")
        w()
        w("| # | Rank | Can it be broken? | What it is |")
        w("|---|---|---|---|")
        for r in ranks:
            if party and not any(d.get("rank") == r["id"] for d in shown):
                continue
            w(f"| {_fmt(r.get('number'))} | {_cell(r.get('name') or r['id'])} `{r['id']}` | "
              f"{'yes' if r.get('breakable') else 'no'} | {_cell(r.get('says') or r.get('summary') or '')} |")
        w()
        # parties
        w("## Parties, and what holds when no law speaks")
        w()
        w("| Party | Kind | How many | Is also | Moved by | Residual law |")
        w("|---|---|---|---|---|---|")
        for p in L.of("C:party"):
            if party and p["id"] not in kin:
                continue
            w(f"| {_cell(p.get('name') or p['id'])} `{p['id']}` | {_cell(p.get('kind') or '')} | "
              f"{_cell(_fmt(p.get('count')) if p.get('count') is not None else '')} | {_cell(self.name(p.get('is')))} | "
              f"{_cell(self.name(p.get('moved-by')))} | "
              f"{_cell(self.name(p.get('residual')))} |")
        w()
        # laws
        for r in ranks:
            mine = [d for d in laws if d.get("rank") == r["id"]]
            if not mine:
                continue
            w(f"## Rank {_fmt(r.get('number'))}: {r.get('name') or r['id']}")
            w()
            for d in mine:
                self.law(d)
        loose = [d for d in laws if not L.is_kind(d.get("rank"), "C:rank")]
        if loose:
            w("## Laws with no rank")
            w()
            for d in loose:
                self.law(d)
        if party:
            w("## When no other law speaks")
            w()
            if res:
                self.law(res)
            else:
                w("No residual law holds for this party: the fabulaw names none for it or a party it is.")
                w()
        # quantities
        qs = [q for q in L.of("C:quantity")
              if not party or ids & set(L.read.get(q["id"], []) + L.written.get(q["id"], []))]
        if qs:
            w("## Quantities")
            w()
            w("| Quantity | Symbol | Of | Range | Starts | Written by | Read by |")
            w("|---|---|---|---|---|---|---|")
            for q in qs:
                rng = q.get("range")
                rng = (f"{_fmt(rng.get('min', ''))} to {_fmt(rng.get('max', ''))}" if isinstance(rng, dict)
                       and not mc.is_pending(rng) else self.name(rng))
                wr = L.written.get(q["id"], [])
                w(f"| {_cell(q.get('name') or q['id'])} `{q['id']}` | {_cell(q.get('symbol') or '')} | "
                  f"{_cell(self.name(q.get('of')))} | {_cell(rng)} | {_cell(self.name(q.get('starts')))} | "
                  f"{_cell(', '.join(f'`{x}`' for x in wr) or ('fixed' if q.get('fixed') else ''))} | "
                  f"{_cell(', '.join(f'`{x}`' for x in L.read.get(q['id'], [])))} |")
            w()
        # procedures
        procs = [p for p in L.of("C:procedure")
                 if not party or set(kin) & (set(_ids(p.get("by"))) | {str(L.by_id.get(s, {}).get("agent"))
                                                                        for s in _ids(p.get("steps"))})]
        if procs:
            w("## Procedures")
            w()
            for p in procs:
                w(f"**{p.get('name') or p['id']}** · `{p['id']}`. {p.get('summary') or ''} Starts: "
                  f"{self.name(p.get('starts'))}. Ends: {self.name(p.get('ends'))}."
                  + (f" Repeats: {self.name(p['repeats'])}." if p.get("repeats") else ""))
                w()
                for sid in _ids(p.get("steps")):
                    s = L.by_id.get(sid)
                    if not s:
                        continue
                    w(f"{_fmt(s.get('number'))}. **{s.get('name') or sid}** `{sid}` ({self.name(s.get('agent'))}"
                      + (f"; {self.name(s['when'])}" if s.get("when") else "") + f"). {s.get('summary') or ''}"
                      + (f" Applies: {', '.join(f'`{x}`' for x in _ids(s.get(STEP_APPLIES)))}."
                         if _ids(s.get(STEP_APPLIES)) else ""))
                w()
        # acts
        acts = [a for a in L.of("C:act") if not party or set(kin) & set(_ids(a.get("by")))]
        if acts:
            w("## Acts")
            w()
            w("| Act | By | Needs | Does | Laws that name it |")
            w("|---|---|---|---|---|")
            for a in acts:
                gov = L.governed.get(a["id"], [])
                w(f"| {_cell(a.get('name') or a['id'])} `{a['id']}` | {_cell(self.name(a.get('by')))} | "
                  f"{_cell(self.name(a.get('needs')))} | {_cell(self.name(a.get('does')))} | "
                  f"{_cell(', '.join(f'`{x}`' for x in gov) or 'none: the residual law of whoever does it')} |")
            w()
        # things
        named = set()
        for d in shown:
            named.update(_ids(d.get("of")))
        for a in acts:
            named.update(_ids(a.get("on")))
        things = [s for s in L.of("C:structure") if not party or s["id"] in named]
        if things:
            w("## Things")
            w()
            for s in things:
                w(f"**{s.get('name') or s['id']}** · `{s['id']}`. {s.get('summary') or ''}")
                vals = s.get("values")
                if isinstance(vals, list) and vals and all(isinstance(v, dict) for v in vals):
                    cols: list[str] = []
                    for v in vals:
                        cols += [k for k in v if k not in cols]
                    w()
                    w("| " + " | ".join(map(_cell, cols)) + " |")
                    w("|" + "---|" * len(cols))
                    for v in vals:
                        w("| " + " | ".join(_cell(self.kv(v.get(k, ""))) for k in cols) + " |")
                elif vals:
                    w()
                    w("Values: " + self.kv(vals) + ".")
                w()
        # gaps
        gaps = [g for g in L.of("P:gap") if not party or ids & set(_ids(g.get("near")) + _ids(g.get("closed-by"))
                                                                    + _ids(g.get("falls-to")))]
        if gaps:
            w("## What the canon leaves unsaid")
            w()
            for state, head in (("open", "Open: nothing closes these yet; the residual law named holds meanwhile"),
                                ("supplied", "Supplied: closed by a default made here, open to a ruling"),
                                ("ruled", "Ruled: closed by the owner's ruling")):
                some = [g for g in gaps if g.get("state") == state]
                if not some:
                    continue
                w(f"**{head}.**")
                w()
                for g in some:
                    w(f"- **{g.get('name') or g['id']}** · `{g['id']}`. {g.get('summary') or ''}"
                      + (f" Closed by: {self.name(g['closed-by'])}." if _ids(g.get("closed-by"))
                         else f" Falls to: {self.name(g.get('falls-to'))}.")
                      + (f" Owed by: {self.name(g['owed-by'])}." if g.get("owed-by") else "")
                      + (f" Asked: `{g['asked']}`." if g.get("asked") else ""))
                w()
        # conflicts
        conflicts = [x for x in L.of("P:conflict") if not party or ids & set(_ids(x.get("of")))]
        if conflicts:
            w("## Where laws or passages collide")
            w()
            for x in conflicts:
                how = x.get("settled-by")
                w(f"- **{x.get('name') or x['id']}** · `{x['id']}`. {x.get('summary') or ''}"
                  + (f" {x['says']}" if x.get("says") else "")
                  + (f" Passages: {', '.join(map(str, x['passages']))}." if isinstance(x.get("passages"), list)
                     else "")
                  + (f" **Unsettled**; asked in `{x.get('asked')}`." if how == "nothing"
                     else f" Settled by {how}: {self.name(x.get('wins'))}."))
            w()
        # cases
        cases = [x for x in L.of("P:case") if not party or ids & set(_ids(x.get("bears")))]
        if cases:
            w("## Worked cases")
            w()
            w("Each is worked from the laws named; a build that disagrees with one has a fault or a different law.")
            w()
            for x in cases:
                w(f"- **{x.get('name') or x['id']}** · `{x['id']}`. {x.get('summary') or ''} Given "
                  f"{self.kv(x.get('given'))}: expect {self.kv(x.get('expect'))}. Laws: "
                  f"{', '.join(f'`{b}`' for b in _ids(x.get('bears')))}."
                  + (f" Follows `{x[CASE_PROCEDURE]}`." if isinstance(x.get(CASE_PROCEDURE), str) else ""))
            w()
        # open questions
        qs_open = [q for q in L.of("D:question") if (q.get("state") or "open") in OPEN_QUESTION_STATES
                   and (not party or str(q.get("about") or "").split("#", 1)[0] in ids)]
        w("## Open questions")
        w()
        for q in qs_open:
            opts = q.get("options") if isinstance(q.get("options"), list) else []
            w(f"- `{q['id']}`: {q.get('asks') or ''}" + (f" Options: {'; '.join(map(str, opts))}." if opts else ""))
        if not qs_open:
            w("None.")
        w()
        # rulings
        said = [q for q in L.of("D:question") if q.get("state") == "answered"
                and (not party or ids & set(_ids((q.get("settled") or {}).get("wrote") if isinstance(q.get("settled"),
                                                                                                     dict) else [])))]
        if said:
            w("## Rulings")
            w()
            for s in L.of("D:session"):
                who = s.get("with") if isinstance(s.get("with"), dict) else {}
                w(f"Session `{s['id']}`, {s.get('at')}: {self.name(who.get('who') or who.get('to'))}, through "
                  f"{'an agent' if s.get('through') == 'agent' else 'a person'}; "
                  f"{len(_ids(s.get('answered')))} answered.")
                w()
            w("| Asked | Answered | Written into |")
            w("|---|---|---|")
            for q in said:
                answers = q.get("answers") if isinstance(q.get("answers"), list) else []
                a = answers[-1] if answers and isinstance(answers[-1], dict) else {}
                wrote = (q.get("settled") or {}).get("wrote") if isinstance(q.get("settled"), dict) else []
                w(f"| {_cell(q.get('asks') or '')} | “{_cell(a.get('says', ''))}”: "
                  f"{_cell(self.kv(a.get('value')))} | {', '.join(f'`{x}`' for x in _ids(wrote))} |")
            w()
        # terms
        terms = L.of("L:term")
        if terms:
            w("## Terms")
            w()
            for t in terms:
                w(f"- **{t.get('name') or t['id']}**: {self.name(t.get('sense') or t.get('summary'))}")
            w()
        return "\n".join(self.out).rstrip("\n") + "\n"


def rulebook(volume: mc.Volume | Law | Path | str, party: str | None = None) -> str:
    """The rulebook, told by rule from the fabulaw alone: whole, or narrowed by bearing to one party (an id or a
    bare slug)."""
    L = _law(volume)
    pid = L.find(party, "C:party") if party else None
    return _Teller(L, pid).tell()


def stem(fabulaw_name: str) -> str:
    """`lending.fabulaw.cosm` -> `lending`."""
    return fabulaw_name[: -len(SUFFIX)] if fabulaw_name.endswith(SUFFIX) else Path(fabulaw_name).stem


rulebook_name = _names.rulebook_name


def entail_rulebook(path: Path | str, party: str | None = None, *, at: dt.datetime | None = None) -> dict:
    """Write a rulebook beside the fabulaw at `path` and record it in the catalog's `shorts` (18.4.11): `{path, at,
    by: rules, mode: rules, entailed: apart}`, with `party` for one party's. Every other byte of the fabulaw is kept.
    Returns `{path, entry, lines, recorded}`. A ValueError in a sentence when the party names nothing."""
    from . import fabulac_job as _fj
    p = Path(path)
    L = Law.of_file(p)
    if L.cat.get("flavour") != FLAVOUR:
        raise ValueError(f"{p.name} is not a fabulaw (its catalog says flavour: {L.cat.get('flavour')})")
    pid = L.find(party, "C:party") if party else None
    text = _Teller(L, pid).tell()
    when = (at or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).replace(microsecond=0)
    base = rulebook_name(stem(p.name), when.strftime("%Y-%m-%d-%H%M"), _slug(pid) if pid else None)
    dst = _fj.free_path(p.parent, base[: -len(".md")], ".md")
    entry: dict[str, Any] = {"path": dst.name, "at": when, "by": "rules", "mode": "rules", "entailed": "apart"}
    if pid:
        entry["party"] = pid
    _fj.write_atomic(dst, text)
    recorded = True
    try:
        src = p.read_bytes().decode("utf-8")
        _fj.write_atomic(p, _fj.record_entry(src, "shorts", entry))
    except (OSError, UnicodeDecodeError, _fj.BuildError):
        recorded = False
    return {"path": dst, "entry": entry, "lines": text.count("\n"), "recorded": recorded}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m enough.fabulaw", description="The fabulaw, by rule: its counts, "
                                 "bearing, rulebook and measure. Its checks run in python -m enough.fabula lint.")
    ap.add_argument("command", choices=["counts", "bearing", "rulebook", "measure"])
    ap.add_argument("path")
    ap.add_argument("more", nargs="*", help="bearing: the party, then reaches")
    ap.add_argument("--for", dest="party")
    ap.add_argument("-o", dest="out")
    a = ap.parse_args(argv)
    try:
        L = Law.of_file(a.path)
        if a.command == "counts":
            print("closure: [" + ", ".join(f"'{x}'" for x in closure_of(L)) + "]")
            print("counts: " + _flow(counts_of(L)))
        elif a.command == "measure":
            print(json.dumps(measure(L), indent=2))
        elif a.command == "bearing":
            if not a.more:
                raise ValueError("bearing needs a party")
            b = bearing(L, a.more[0], a.more[1:])
            print(f"{b['party']}" + (f" in {', '.join(b['reaches'])}" if b["reaches"] else "")
                  + f": {len(b['laws'])} laws bear on it")
            for e in b["laws"]:
                print(f"  {_fmt(e['rank_number']):>3} {str(e['force']):<10} {e['id']}")
            print(f"  when no other law speaks: {b['residual']['id'] if b['residual'] else 'nothing'}")
        else:
            text = rulebook(L, a.party)
            if a.out:
                Path(a.out).write_text(text, encoding="utf-8")
                print(f"{a.out}: {text.count(chr(10))} lines")
            else:
                sys.stdout.write(text)
    except (ValueError, OSError) as e:
        print(str(e), file=sys.stderr)
        return 2
    return 0


__all__ = ["CHECKS", "SEVERITY", "NOTES", "FORCES", "DUTIES", "COUNT_KEYS", "CASE_PROCEDURE", "STEP_APPLIES",
           "OPENING", "FLAVOUR", "SUFFIX", "Law", "agrees", "bearing", "bearing_laws", "closure_of", "counts_of",
           "entail_rulebook", "marks", "measure", "recompute", "rulebook", "rulebook_name", "ruled", "run_checks",
           "stem"]


if __name__ == "__main__":
    raise SystemExit(main())
