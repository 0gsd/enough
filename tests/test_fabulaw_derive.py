"""The fabulaw's staged derive (0.9.4, lane LWb; `defaults/thym/decompile-fabulaw.thym`, `enough/thym/moves/law.py`,
`enough/fabulaw_job.py`; the design `docs/v094-fabulaw-design.md`, section 7).

The canon is 2P6C's published rules (`tests/fixtures/fabulaw/2p6c/2p6c.txt`, the owner's, cleared for publishing). No
model runs here. `Trial` stands in for one: it answers each request from the items of the hand-made trial fabulaw beside
the canon (`2p6c.fabulaw.cosm`), cut to what that request shows, as the model that wrote the trial would have answered
one part at a time. A real model run of the derive is still owed. The checks hold the derive to the design: stage 1 by
rule, a model only behind a request that cites lines of the part it was shown, gaps where the canon is silent, supplied
law only on `supply: defaults`, questions by rule.
"""
from __future__ import annotations

import copy
import shutil
import datetime as dt
from pathlib import Path

import pytest
import yaml

from enough import fabula
from enough import fabulaw as fw
from enough import fabulaw_job as J
from enough import macrocosm as mc
from enough import repo_engine as RE
from enough import thym_host as H
from enough.thym import Refusal
from enough.thym import check as ck
from enough.thym import parse as ps
from enough.thym.coprocessor import RefusingCoprocessor, candidate
from enough.thym.moves import law as L
from enough.thym.values import Value

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures" / "fabulaw" / "2p6c"
CANON = FIX / "2p6c.txt"
TRIAL = FIX / "2p6c.fabulaw.cosm"
NOW = dt.datetime(2026, 12, 17, 12, 0, tzinfo=dt.timezone.utc)
ENGINE = "model:trial-stand-in"


def _t(inputs: dict, name: str) -> str:
    v = (inputs or {}).get(name)
    v = v[0] if isinstance(v, tuple) else v           # a run's inputs come as (value, digest)
    return v.text() if hasattr(v, "text") else str(v or "")


def _lines(it: dict) -> tuple[int, int] | None:
    sp = it.get("span") or {}
    return L.lines_of(sp.get("lines"))


def _slug(iid: str) -> str:
    return iid.split("/", 1)[1]


def _within(it: dict, a: int, b: int) -> str | None:
    ab = _lines(it)
    if ab is None or not a <= ab[0] <= b:
        return None
    return L._lines_text(ab[0], min(ab[1], b))


class Trial:
    """A stand-in for a model: each request of the derive answered from the trial fabulaw's items, cut to the part or
    the findings the request shows. `answers` puts other answers in place of a job's (by `<job>` or `<job>.<part>`):
    a mapping, or a list of them, one per attempt, the last kept for the rest."""

    def __init__(self, answers: dict | None = None) -> None:
        self.doc = mc.yaml_load(TRIAL.read_text(encoding="utf-8"))
        self.nodes = self.doc["nodes"]
        self.by = {n["id"]: n for n in self.nodes}
        self.answers = {k: (list(v) if isinstance(v, list) else v) for k, v in (answers or {}).items()}
        self.sent: list[tuple[str, dict]] = []

    def complete(self, contract, inputs, *, budget):
        job, part = _t(inputs, "fabulaw"), _t(inputs, "part")
        self.sent.append((job, {k: _t(inputs, k) for k in inputs}))
        key = f"{job}.{part}" if f"{job}.{part}" in self.answers else job
        got = self.answers.get(key)
        if isinstance(got, list):
            got = got.pop(0) if len(got) > 1 else got[0]
        if callable(got):
            got = got(inputs)
        out = got if got is not None else getattr(self, job)(inputs)
        return candidate({**out, "engine": ENGINE}, engine=ENGINE, tokens=0)

    def asked(self, job: str) -> list[dict]:
        return [ins for k, ins in self.sent if k == job]

    def _of(self, kind: str) -> list[dict]:
        return [n for n in self.nodes if n["type"] == kind]

    def _range(self, inputs) -> tuple[int, int]:
        ab = L.lines_of(_t(inputs, "lines").split(" of ")[0])
        assert ab is not None
        return ab

    # -- stage 2
    def cast(self, inputs) -> dict:
        a, b = self._range(inputs)
        out: dict = {"terms": [], "parties": [], "reaches": [], "things": [], "quantities": []}
        keys = {"term": "terms", "party": "parties", "reach": "reaches", "structure": "things",
                "quantity": "quantities"}
        for n in self.nodes:
            key = keys.get(n["type"])
            lines = _within(n, a, b) if key else None
            if not lines:
                continue
            if key == "terms":
                out[key].append({"word": n["name"], "sense": n["sense"], "lines": lines})
                continue
            row = {"slug": _slug(n["id"]), "name": n["name"], "summary": n["summary"], "lines": lines,
                   "stance": n.get("stance") if n.get("stance") in L.READ_STANCES else "observed"}
            row.update({k: n[k] for k in L.CAST[key][1] if k in n and not mc.is_pending(n[k])})
            out[key].append(row)
        return out

    # -- stage 3
    def laws(self, inputs) -> dict:
        a, b = self._range(inputs)
        out: dict = {"acts": [], "procedures": [], "laws": []}
        for n in self._of("act"):
            if (lines := _within(n, a, b)):
                out["acts"].append({"slug": _slug(n["id"]), "lines": lines, **{k: n[k] for k in (
                    "name", "summary", "by", "on", "needs", "does") if k in n}})
        for n in self._of("procedure"):
            if not (lines := _within(n, a, b)):
                continue
            steps = sorted((self.by[s] for s in n["steps"]), key=lambda e: e["number"])
            rows = []
            for e in steps:
                ab = _lines(e) or _lines(n)
                rows.append({"name": e["name"], "summary": e["summary"],
                             "lines": L._lines_text(max(ab[0], a), min(ab[1], b)) if ab[0] <= b and ab[1] >= a
                             else lines, **({"agent": e["agent"]} if not mc.is_pending(e.get("agent")) else {}),
                             **({"act": e["act"]} if e.get("act") else {})})
            out["procedures"].append({"slug": _slug(n["id"]), "lines": lines, "steps": rows, **{
                k: n[k] for k in ("name", "summary", "of", "by", "reach", "starts", "ends", "repeats")
                if k in n and not mc.is_pending(n[k])}})
        for n in self._of("law"):
            if n.get("residual") or n.get("stance") == "assumed" or not (lines := _within(n, a, b)):
                continue
            row = {"slug": _slug(n["id"]), "lines": lines,
                   "stance": n.get("stance") if n.get("stance") in L.READ_STANCES else "observed"}
            for k in ("name", "says", "force", "binds", "reach", "of", "when", "reads", "writes", "formula",
                      "enforced-by", "left-to", "fixed"):
                if k in n and not mc.is_pending(n[k]):
                    row[k] = n[k]
            if isinstance(n.get("unless"), list):
                row["unless"] = [{"when": u["when"], **({"then": u["then"]} if not mc.is_pending(u.get("then"))
                                                         else {})} for u in n["unless"]]
            br = n.get("breach")
            if br == "none" or (isinstance(br, dict) and "then" in br):
                row["breach"] = br
            out["laws"].append(row)
        return out

    # -- stage 4
    def rank(self, inputs) -> dict:
        shown = mc.yaml_load(_t(inputs, "laws"))
        ranks = [{"slug": _slug(r["id"]), "lines": L._lines_text(*_lines(r)), **{
            k: r[k] for k in ("name", "summary", "number", "breakable", "says") if k in r}} for r in self._of("rank")]
        unless = [{"law": n["id"], "when": u["when"], "by": u["law"]} for n in self._of("law")
                  for u in n.get("unless") or [] if isinstance(u, dict) and isinstance(u.get("law"), str)]
        ids = {x["id"] for x in shown}
        return {"ranks": ranks, "laws": {x["id"]: _slug(self.by[x["id"]]["rank"]) for x in shown},
                "unless": [u for u in unless if u["law"] in ids and u["by"] in ids]}

    # -- stage 5
    def closure(self, inputs) -> dict:
        res, given = [], set()
        for row in mc.yaml_load(_t(inputs, "residual")) or []:
            r = self.by[row["party"]].get("residual")
            if not r:
                res.append({"party": row["party"], "none": True})
            elif r in given:
                res.append({"party": row["party"], "law": r})
            else:
                law = self.by[r]
                given.add(r)
                res.append({"party": row["party"], "slug": _slug(r), "name": law["name"], "says": law["says"],
                            "force": law["force"], "rank": law["rank"], "lines": L._lines_text(*_lines(law)),
                            **({"breach": law["breach"]} if "breach" in law and not mc.is_pending(law["breach"])
                               else {}),
                            "stance": law.get("stance") if law.get("stance") in L.READ_STANCES else "deduced"})
        gaps = [{"id": g["id"], "name": f"Unsaid: {g['name']}, {g['field']}", "summary": g["unsaid"]}
                for g in mc.yaml_load(_t(inputs, "gaps")) or []]
        return {"residual": res, "gaps": gaps}

    # -- stage 6
    def collide(self, inputs) -> dict:
        out = []
        for row in mc.yaml_load(_t(inputs, "pairs")):
            c = next((c for c in self._of("conflict") if set(c["of"]) == set(row["of"])), None)
            if c is None:
                out.append({"of": row["of"], "collide": "no"})
            else:
                out.append({"of": row["of"], "collide": "yes", "slug": _slug(c["id"]), **{
                    k: c[k] for k in ("name", "summary", "says", "when", "settled-by", "wins") if k in c}})
        return {"pairs": out}


def runtime(cp):
    def make(stage, plan, info, mode, scaffolds, program):
        return {"coprocessor": cp if (mode == "model" and cp is not None) else RefusingCoprocessor(),
                "agent_free": False, "rules": scaffolds, "preflight": None,
                "environment": {"route": "local"} if mode == "model" else {},
                "root": H.host_root(), "engines": {**H.engines(feed=None), **RE.engines()}, "calls": None}
    return make


@pytest.fixture
def project(tmp_path: Path) -> Path:
    proj = tmp_path / "project"
    proj.mkdir()
    shutil.copy(CANON, proj / CANON.name)
    return proj


def build(project: Path, cp=None, **kw):
    kw.setdefault("mode", "model")
    kw.setdefault("runtime", runtime(cp if cp is not None else Trial()))
    return J.run_build(project, project / CANON.name, now=NOW, **kw)


def doc_of(project: Path) -> dict:
    return mc.yaml_load((project / "2p6c.fabulaw.cosm").read_text(encoding="utf-8"))


def items(doc: dict) -> dict[str, dict]:
    return {n["id"]: n for n in doc["nodes"]}


def of(doc: dict, prefix: str) -> list[dict]:
    return [n for n in doc["nodes"] if n["id"].startswith(prefix + "/")]


@pytest.fixture(scope="module")
def whole(tmp_path_factory) -> tuple[Path, dict, Trial]:
    """One whole build of 2P6C with the stand-in, shared by the tests that only read it."""
    proj = tmp_path_factory.mktemp("whole")
    shutil.copy(CANON, proj / CANON.name)
    mp = pytest.MonkeyPatch()
    mp.setenv("ENOUGH_THYM_ROOT", str(proj / "thym-root"))
    try:
        cp = Trial()
        out = J.run_build(proj, proj / CANON.name, mode="model", runtime=runtime(cp), now=NOW)
    finally:
        mp.undo()
    return proj, out, cp


# ---------------------------------------------------------------------------
# The program
# ---------------------------------------------------------------------------

def test_the_program_compiles_its_stages_are_the_designs_and_only_the_survey_asks_nothing():
    from enough import fabulac_job as fj
    text = (H.SHIPPED_PROGRAMS / J.PROGRAM_FILE).read_text(encoding="utf-8")
    c = ck.check(ps.parse(text, path=J.PROGRAM_FILE))
    assert not isinstance(c, Refusal), str(c)
    assert [p.name for p in c.programs()] == list(J.STAGES)
    asks = {p.name: fj.plan_asks(c, p.name) for p in c.programs()}
    assert asks.pop("survey-the-canon") is False
    assert all(asks.values())
    assert "supply-the-defaults" not in J.stages_for(None)
    assert J.stages_for("defaults") == J.STAGES


def test_the_new_as_words_are_declared_with_no_scaffold():
    m = mc.yaml_load((HERE.parent / "defaults/cosm/manifests/fabula.manifest.cosm").read_text(encoding="utf-8"))
    moves = {x["name"]: x for x in m["moves"]}
    assert "law" in moves["derive"]["thym-1"]["modifiers"]["as"].split(" | ")
    assert moves["survey"]["modifiers"]["as"] == "law"
    words = [w.strip() for w in moves["construe"]["modifiers"]["as"].split("|")]
    assert set(L.CONSTRUE_AS) <= set(words)
    assert set(L.CONSTRUE_AS) <= set(moves["construe"]["scaffold-when"][0]["as"])
    assert {"as": ["law"], "scaffold": "none"} in moves["derive"]["thym-1"]["scaffold-when"]


# ---------------------------------------------------------------------------
# Stage 1, by rule
# ---------------------------------------------------------------------------

def test_the_survey_by_rule_finds_the_trials_seven_parts_and_a_rules_build_stops_there(project):
    out = build(project, mode="rules")
    assert [r["stage"] for r in out["ran"]] == ["survey"]
    assert out["refusal"]["program"] == "cast-the-continuity"
    doc = doc_of(project)
    trial = mc.yaml_load(TRIAL.read_text(encoding="utf-8"))
    want = [(p["id"], p["span"]["lines"]) for p in trial["nodes"] if p["type"] == "part"]
    assert [(p["id"], p["span"]["lines"]) for p in of(doc, "C:part")] == want
    assert doc["source"]["kind"] == "canon"
    assert doc["source"]["texts"][0]["sha256"] == J._sha(project / CANON.name)
    assert doc["derived"]["completeness"] == "outline"
    assert J.state(project / CANON.name, fab=project / "2p6c.fabulaw.cosm")["landed"] == 1


def test_parts_by_rule_cut_a_long_text_at_blank_lines_and_a_text_with_no_heading_is_one_run():
    lines = [f"Sentence {i}." if i % 7 else "" for i in range(1, 400)]
    parts = L.parts_of(lines, most=150)
    assert all(p["b"] - p["a"] < 150 for p in parts)
    assert parts[0]["a"] == 1 and parts[-1]["b"] == max(i for i, x in enumerate(lines, 1) if x)
    assert all(not lines[p["b"] - 1] == "" for p in parts)
    assert L.parts_of(["# Title", "", "## One", "", "a", "b", "", "## Two", "", "c"]) == [
        {"heading": "One", "a": 3, "b": 6}, {"heading": "Two", "a": 8, "b": 10}]


# ---------------------------------------------------------------------------
# The whole derive, with the stand-in
# ---------------------------------------------------------------------------

def test_the_whole_derive_lands_every_stage_but_supply_and_counts_by_rule(whole):
    proj, out, cp = whole
    assert out["complete"], out
    assert [r["stage"] for r in out["ran"]] == ["survey", "cast", "laws", "rank", "closure", "collide", "ask"]
    doc = doc_of(proj)
    assert doc["derived"]["completeness"] == "full"
    assert [r["program"] for r in doc["derived"]["runs"]] == [s for s in J.STAGES if s != J.SUPPLY_STAGE]
    law = fw.Law(doc, doc["nodes"])
    assert doc["counts"] == fw.counts_of(law)
    assert doc["closure"] == fw.closure_of(law)
    assert {k for k, _ in cp.sent} == {"cast", "laws", "rank", "closure", "collide"}
    assert len(cp.asked("cast")) == len(cp.asked("laws")) == 7       # one request a part


def test_the_derive_holds_every_law_of_the_trial_and_nothing_it_did_not_read(whole):
    proj, _out, _cp = whole
    doc = doc_of(proj)
    trial = mc.yaml_load(TRIAL.read_text(encoding="utf-8"))
    want = {n["id"] for n in trial["nodes"] if n["type"] == "law"}
    got = {n["id"] for n in of(doc, "C:law")}
    assert got == want
    for n in of(doc, "C:law"):
        assert n.get("stance") in ("observed", "deduced"), n["id"]        # nothing supplied without supply: defaults
        assert n["span"]["file"] == "2p6c.txt" and L.lines_of(n["span"]["lines"])
        assert not mc.is_pending(n["rank"])
    assert sorted(doc["closure"]) == sorted(trial["closure"])
    parties = items(doc)
    for p in of(doc, "C:party"):
        assert p.get("residual") in doc["closure"], p["id"]
    assert set(parties["C:law/what-the-rules-leave"]["binds"]) >= {"C:party/table", "C:party/player"}


def test_the_derived_fabulaw_passes_its_own_checks_but_the_formulas_lane_W7_owes(whole):
    proj, out, _cp = whole
    rep = fabula.lint(proj / "2p6c.fabulaw.cosm")
    wrong = [str(p) for p in rep.errors if p.check != "formula-names"]
    assert not wrong, wrong
    assert set(out["findings"]["errors"]) <= {"formula-names"}


def test_every_pending_field_is_a_gap_that_falls_to_a_residual_law_and_is_asked(whole):
    proj, _out, _cp = whole
    doc = doc_of(proj)
    by = items(doc)
    gaps = of(doc, "P:gap")
    assert gaps
    for it in doc["nodes"]:
        if it["id"].split("/")[0] in ("P:gap", "P:conflict", "D:question", "C:part"):
            continue
        for fpath, _q in mc.walk_pending(it):
            gid = f"P:gap/{L.slug(it['id'].split('/', 1)[1], 40)}-{L.slug(fpath, 20)}"
            assert gid in by, (it["id"], fpath)
    for g in gaps:
        assert g["state"] == "open"
        assert by[g["falls-to"]]["residual"] is True
        q = by[g["asked"]]
        assert q["about"] == f"{g['id']}#state" and q["state"] == "open" and q["raised"]["by"] == "rules"
    assert doc["counts"]["open-questions"] == len(of(doc, "D:question"))


def test_the_trials_conflict_is_proposed_by_rule_judged_and_asked(whole):
    proj, _out, cp = whole
    doc = doc_of(proj)
    c = items(doc).get("P:conflict/stackword-of-one-card")
    assert c is not None, [x["id"] for x in of(doc, "P:conflict")]
    assert c["settled-by"] == "nothing" and items(doc)[c["asked"]]["kind"] == "choice"
    shown = [row["of"] for ins in cp.asked("collide") for row in mc.yaml_load(ins["pairs"])]
    assert all(len(p) == 2 for p in shown) and len(shown) <= L.COLLIDE_PAIRS


def test_the_rulebook_reads_the_derived_fabulaw(whole):
    proj, _out, _cp = whole
    book = fw.rulebook(proj / "2p6c.fabulaw.cosm")
    assert book.splitlines()[0].startswith("#") or fw.OPENING in book
    assert "C:law/only-two-decisions" in book
    law = fw.Law.of_file(proj / "2p6c.fabulaw.cosm")
    assert not [d["id"] for d in law.laws if "SUPPLIED" in fw.marks(law, d)]
    got = fw.bearing(proj / "2p6c.fabulaw.cosm", "C:party/acting-player")
    assert got["residual"]["id"] == "C:law/only-two-decisions"


# ---------------------------------------------------------------------------
# Nothing invented
# ---------------------------------------------------------------------------

def _cast_with(cp: Trial, inputs, change) -> dict:
    out = copy.deepcopy(cp.cast(inputs))
    change(out)
    return out


def test_an_answer_citing_lines_outside_its_part_is_asked_again_and_then_refused(project):
    cp = Trial()
    bad = {"terms": [{"word": "polarity", "sense": "a sign", "lines": "40"}]}
    cp.answers["cast.overview"] = [bad, lambda ins: cp.cast(ins)]
    out = build(project, cp)
    assert out["complete"], out
    again = [ins for ins in cp.asked("cast") if ins.get("part") == "overview"]
    assert len(again) == 2 and "outside the part shown, 3 to 5" in again[1]["failed"]
    with pytest.raises(RuntimeError, match="outside the part shown"):
        build(project, Trial({"cast.overview": bad}), restart=True)


def test_a_derive_writes_nothing_assumed_and_a_force_outside_the_nine_is_refused(project):
    assumed = {"parties": [{"slug": "x", "name": "x", "summary": "x.", "kind": "role", "lines": "5",
                            "stance": "assumed"}]}
    with pytest.raises(RuntimeError, match="writes nothing assumed"):
        build(project, Trial({"cast.overview": assumed}))
    cp = Trial()
    cp.answers["laws.overview"] = {"laws": [{"name": "x", "says": "x", "force": "shall", "lines": "5"}]}
    with pytest.raises(RuntimeError, match="force is one of"):
        build(project, cp, restart=True)


def test_a_quantity_with_no_start_and_a_name_the_build_does_not_hold_become_gaps(project):
    cp = Trial()

    def cast(ins):
        out = cp.cast(ins)
        for q in out["quantities"]:
            q.pop("starts", None)
            q.pop("fixed", None)
        return out
    cp.answers["cast"] = cast

    def laws(ins):
        out = cp.laws(ins)
        for a in out["acts"]:
            a["by"] = ["C:party/nobody-the-canon-names"]
        return out
    cp.answers["laws"] = laws
    out = build(project, cp)
    assert out["complete"], out
    doc = doc_of(project)
    by = items(doc)
    for q in of(doc, "C:quantity"):
        assert mc.is_pending(q["starts"])
        assert f"P:gap/{L.slug(q['id'].split('/', 1)[1], 40)}-starts" in by
    for a in of(doc, "C:act"):
        assert mc.is_pending(a["by"]) and f"P:gap/{L.slug(a['id'].split('/', 1)[1], 40)}-by" in by


def test_a_party_the_canon_gives_no_residual_law_is_a_gap(project):
    cp = Trial()

    def closure(ins):
        out = cp.closure(ins)
        out["residual"] = [{"party": r["party"], "none": True} for r in out["residual"]]
        return out
    cp.answers["closure"] = closure
    out = build(project, cp)
    doc = doc_of(project)
    assert doc["closure"] == []
    res = [g for g in of(doc, "P:gap") if g["id"].endswith("-residual")]
    assert res and all(mc.is_pending(g["falls-to"]) for g in res)
    assert "closure-whole" in out["findings"]["errors"]


def test_a_model_may_not_settle_a_conflict_by_ruling(project):
    cp = Trial()

    def collide(ins):
        out = cp.collide(ins)
        for row in out["pairs"]:
            if row["collide"] == "yes":
                row["settled-by"] = "ruling"
        return out
    cp.answers["collide"] = collide
    with pytest.raises(RuntimeError, match="a ruling is the owner's"):
        build(project, cp)


# ---------------------------------------------------------------------------
# Supply, only on supply: defaults
# ---------------------------------------------------------------------------

def _default(ins) -> dict:
    gap = mc.yaml_load(_t(ins, "gap"))
    return {"law": {"name": f"Default: {gap['name']}", "says": "The table decides, and its decision stands for the "
                    "match.", "force": "may", "rank": "C:rank/agreement", "binds": ["C:party/table"]}}


def test_supply_runs_only_on_supply_defaults_and_marks_every_law_it_writes(project):
    cp = Trial({"supply": _default})
    out = build(project, cp, supply="defaults")
    assert out["complete"], out
    assert [r["stage"] for r in out["ran"]][-2:] == ["supply", "ask"]
    doc = doc_of(project)
    by = items(doc)
    supplied = [n for n in of(doc, "C:law") if n["stance"] == "assumed"]
    assert supplied and len(supplied) == len(cp.asked("supply"))       # one request a gap
    for n in supplied:
        assert n["provenance"] == {"mode": "derived", "sources": [n["provenance"]["sources"][0]], "confidence": 0.4,
                                   "state": "pending"}
        gap = by[n["provenance"]["sources"][0]]
        assert gap["state"] == "supplied" and gap["closed-by"] == [n["id"]]
    assert doc["counts"]["supplied"] == len(supplied) and doc["counts"]["open-gaps"] == 0
    rep = fabula.lint(project / "2p6c.fabulaw.cosm")
    assert not [p for p in rep.errors if p.check == "supplied-said"]
    law = fw.Law.of_file(project / "2p6c.fabulaw.cosm")
    assert all("SUPPLIED" in fw.marks(law, d) for d in law.laws if d["stance"] == "assumed")
    assert fw.rulebook(project / "2p6c.fabulaw.cosm").count("SUPPLIED") > len(supplied)
    assert not [q for q in of(doc, "D:question") if q["about"].startswith("P:gap/")]   # a supplied gap is not asked


def test_supply_is_refused_as_a_word_it_does_not_know(project):
    with pytest.raises(J.BuildError, match="supply is defaults"):
        build(project, supply="everything")


# ---------------------------------------------------------------------------
# A build taken up again
# ---------------------------------------------------------------------------

def test_a_build_that_stops_takes_up_again_after_the_last_stage_that_landed(project):
    first = Trial({"closure": {"residual": "not a list"}})
    with pytest.raises(RuntimeError, match="closure"):
        build(project, first)
    st = J.state(project / CANON.name, fab=project / "2p6c.fabulaw.cosm")
    assert st["landed"] == 4 and st["next"] == "close-the-laws"
    cp = Trial()
    out = build(project, cp)
    assert [r["stage"] for r in out["ran"]] == ["closure", "collide", "ask"]
    assert not cp.asked("cast") and not cp.asked("laws")


def test_a_canon_that_moved_is_built_again_from_the_survey(project):
    build(project, mode="rules")
    canon = project / CANON.name
    canon.write_text(canon.read_text(encoding="utf-8") + "\nA line added.\n", encoding="utf-8")
    st = J.state(canon, fab=project / "2p6c.fabulaw.cosm")
    assert st["moved"] and st["landed"] == 0
    out = build(project, mode="rules")
    assert [r["stage"] for r in out["ran"]] == ["survey"]


def test_a_whole_build_is_not_built_twice_without_restart(whole):
    proj, _out, _cp = whole
    with pytest.raises(J.BuildError, match="already built"):
        J.run_build(proj, proj / CANON.name, mode="model", runtime=runtime(Trial()), now=NOW)


# ---------------------------------------------------------------------------
# The ask stage, by rule
# ---------------------------------------------------------------------------

def test_questions_by_rule_ask_each_open_gap_and_each_unsettled_conflict_once():
    doc = mc.yaml_load(TRIAL.read_text(encoding="utf-8"))
    doc["nodes"] = [n for n in doc["nodes"] if n["type"] != "question"]
    for n in doc["nodes"]:
        n.pop("asked", None)
    qs = L.questions(Value("fabula", doc), at="2026-12-17T12:00:00Z")
    gaps = [n for n in doc["nodes"] if n["type"] == "gap" and n["state"] == "open"]
    conflicts = [n for n in doc["nodes"] if n["type"] == "conflict" and n["settled-by"] == "nothing"]
    assert len(qs) == len(gaps) + len(conflicts)
    assert {q["about"] for q in qs} == {f"{g['id']}#state" for g in gaps} | {f"{c['id']}#settled-by"
                                                                               for c in conflicts}
    doc["nodes"] += qs
    assert L.questions(Value("fabula", doc), at="2026-12-17T12:00:00Z") == []
    landed = J.by_rule(doc)
    for g in gaps:
        assert next(n for n in landed["nodes"] if n["id"] == g["id"])["asked"].startswith("D:question/")


def test_collide_proposes_no_pair_of_two_facts_and_no_pair_a_conflict_holds():
    doc = mc.yaml_load(TRIAL.read_text(encoding="utf-8"))
    b = L._Build(doc, doc["nodes"])
    pairs = L.proposed_pairs(b)
    by = b.by_id
    held = {frozenset(c["of"]) for c in b.of("P:conflict")}
    for x, y in pairs:
        assert not (by[x]["force"] == by[y]["force"] == "holds") or set(by[x].get("writes") or []) & set(
            by[y].get("writes") or [])
        assert frozenset((x, y)) not in held
    assert len(pairs) <= L.COLLIDE_PAIRS


def test_the_catalog_alone_keeps_the_persons_bounds_or_leaves_them_pending(tmp_path):
    canon = tmp_path / "rules.txt"
    canon.write_text("RULES\n\nA player must wait.\n", encoding="utf-8")
    doc = J.catalog_alone(canon, name="rules", bounds="One match.")
    assert doc["continuity"]["bounds"] == "One match." and doc["flavour"] == "fabulaw"
    assert mc.is_pending(J.catalog_alone(canon, name="rules")["continuity"]["bounds"])
    assert J.fabulaw_path(canon).name == "rules.fabulaw.cosm"
    assert yaml.safe_dump(doc)


# ---------------------------------------------------------------------------
# The prompts a real model would be given
# ---------------------------------------------------------------------------

def test_every_stage_has_a_prompt_whose_example_is_yaml_the_stage_can_read():
    from enough import fabulaw_prompts as FP
    assert set(FP.SYSTEMS) == {"cast", "laws", "rank", "closure", "collide", "supply"}
    for job, shape in FP.SHAPES.items():
        data = yaml.safe_load(shape)
        assert isinstance(data, dict), job
        assert all(not (isinstance(v, dict) and None in v.values()) for v in data.values()), job
    assert FP.messages({}, {"fabulam": Value("string", "read")}) is None
    msgs = FP.messages({"schema": {"says": L.CAST_SAYS}}, {"fabulaw": Value("string", "cast"),
                                                           "text": Value("string", "   5  A line."),
                                                           "failed": Value("string", "lines 40 lie outside")})
    assert msgs[0]["role"] == "system" and "never anything else" in msgs[0]["content"]
    assert "   5  A line." in msgs[1]["content"] and "could not be taken: lines 40" in msgs[1]["content"]


def test_the_host_registers_the_fabulaws_prompts_first():
    assert H.PROMPT_MODULES[0] == "enough.fabulaw_prompts"


def test_the_command_line_derives_by_rule_and_stops_before_a_model(project, capsys):
    assert J.main([str(project / CANON.name), "--rules", "--bounds", "One match of 2P6C."]) == 0
    said = capsys.readouterr().out
    assert "2p6c.fabulaw.cosm: survey landed" in said
    doc = doc_of(project)
    assert doc["continuity"]["bounds"] == "One match of 2P6C." and len(of(doc, "C:part")) == 7
    assert J.main([str(project / "nothing.txt"), "--rules"]) == 1
