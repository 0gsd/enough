"""What the first heavy run of the fabulam found, mended in 0.9.3 (lane FM; the tracker's `fabulam-heavy-use-cases`).

A run on a part of an archive of 1,923 lines took 111 requests, 20 of them second or third tries, and its score
named seven faults. Each is held here by a test on a small text of our own. No model runs, and nothing of Lean is
built or run.

- An answer that cannot be taken is refused with every fault it holds, at once (`proof.Faults`).
- `nothing-carried`: the audit refuses a claim that quotes a comment, where the model can say it again, and a
  cited work's title is a name and stands.
- A head built from a part of an archive says that it is one (`P:assumption/part-of-an-archive`).
- `HEAD_SPINE_FROM` stays `"target"`, and a head's view has two more cuts.
- What only an unnamed instance names is `perhaps` reached, and so read.
- A structure's fields give a hinge signal.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from types import SimpleNamespace

import pytest

from enough import fabula as FAB
from enough import fabulam_head as HD
from enough import fabulam_job as J
from enough import fabulam_prompts as FP
from enough import lean_reader as LR
from enough import macrocosm as mc
from enough import repo_engine as RE
from enough import thym_host as H
from enough.thym import checks as C
from enough.thym.moves import proof as P
from enough.thym.values import Value

NOW = dt.datetime(2026, 12, 10, 12, 0, tzinfo=dt.timezone.utc)
TEXT_ONLY = "-- Read as text only: enough wrote this file for its tests, and Lean never built it."
KINDS = ("lemma", "statement", "step", "definition")


def _lemma(name: str, lines: str, **more) -> dict:
    return {"id": f"C:lemma/{name}", "type": "lemma", "lean": name, "reached": "yes",
            "span": {"file": "X.lean", "lines": lines}, **more}


def _items() -> list[dict]:
    return [_lemma("gain", "1-9", role="spine"), _lemma("cost", "10-19", role="support"),
            {"id": "C:statement/top", "type": "statement", "lean": "top", "reached": "yes",
             "span": {"file": "X.lean", "lines": "20-30"}}]


def _stage(**change) -> dict:
    row = {"slug": "what-must-be-shown", "name": "What must be shown", "number": 1, "stage": "reduction",
           "says": "It is enough to bound the cost.", "plain": "It is enough to count what is spent.",
           "plain-if": "none", "obvious": "none: the file's way is the obvious one",
           "steps": ["C:statement/top", "C:lemma/gain"], "confidence": "medium"}
    row.update(change)
    return row


def _hinge(**change) -> dict:
    h = {"slug": "the-trade", "name": "The trade", "of": ["C:statement/top"], "quantity": "the length m",
         "where": ["C:lemma/gain"], "says": "A longer chain gains and costs.", "plain": "More helps and more costs.",
         "sides": [{"what": "the gain", "wants": "more", "gives": "1 over m",
                    "grounds": [{"of": "C:lemma/gain", "lines": "3-4"}]},
                   {"what": "the cost", "wants": "less", "gives": "m squared",
                    "grounds": [{"of": "cost", "lines": "12"}]}],
         "meets": "Near the square root.", "grounds": [{"of": "C:statement/top", "lines": "21-22"}],
         "confidence": "medium"}
    h.update(change)
    return h


def _answer(**change) -> dict:
    data = {"stages": [_stage()], "teaching": ["what-must-be-shown"],
            "readings": [{"slug": "it-counts", "name": "It counts", "summary": "The proof works by counting.",
                          "of": ["what-must-be-shown"], "grounds": [{"of": "C:lemma/gain", "lines": "3-4"}],
                          "confidence": "medium"}],
            "hinges": [_hinge()], "decisions": [],
            "atem": {"line": "For every natural number the cost of the chain is at most the square of its length "
                             "plus one.", "focus": "The cost.", "push": "It is bounded.", "pull": "By counting."}}
    data.update(change)
    return data


def _fold(data: dict, **kw):
    return P.parse_stages(data, items=_items(), taken=set(), sources=["X.lean"], step_kinds=KINDS, atem_of=None,
                          **kw)


# ---------------------------------------------------------------------------
# Every fault of an answer at once
# ---------------------------------------------------------------------------

def test_a_fold_that_cannot_be_taken_is_refused_with_every_fault_it_holds_at_once():
    new, teaching, atem = _fold(_answer())                 # a whole answer is taken as it was
    assert [it["id"] for it in new] == ["C:part/what-must-be-shown", "P:reading/it-counts", "P:hinge/the-trade"]
    assert teaching == ["C:part/what-must-be-shown"] and len(P.words_in(atem["line"])) == 19
    # four faults the first real run met one try at a time: the reduction's obvious, a plain that says "up to", a
    # hinge whose of names a lemma, an atem that is too short
    bad = _answer(stages=[_stage(obvious="", plain="It costs up to n coins.")],
                  hinges=[_hinge(of=["C:lemma/gain"])],
                  atem={"line": "The cost is small.", "focus": "f", "push": "p", "pull": "q"})
    with pytest.raises(P.Faults) as e:
        _fold(bad)
    faults = e.value.faults
    assert len(faults) == 4, faults
    assert faults[0].startswith("the reduction has no obvious")
    assert 'stages entry 1: plain says "up to"' in faults[1]
    assert "hinges entry 1: of names the statement it bears on, or the stages it joins" in faults[2]
    assert "the atem's line is 4 words" in faults[3]
    # the words lead with the first fault, as before, and say each other one on a line of its own
    lines = str(e.value).split("\n")
    assert lines[0] == faults[0] and [ln[:6] for ln in lines[1:]] == ["Also: "] * 3
    assert isinstance(e.value, ValueError)                 # every caller that catches a refusal still does
    # a fault in one stage does not hide the next stage's, and a stage that cannot be taken is still one a
    # reading may name: no second fault for it
    two = _answer(stages=[_stage(stage="first"), _stage(slug="the-count", name="The count", number=3, stage="main",
                                                         steps=["C:lemma/nowhere"])])
    with pytest.raises(P.Faults) as e:
        _fold(two)
    assert [f.split(":")[0] for f in e.value.faults] == ["stages entry 1", "stages entry 2",
                                                         "the stages' numbers are [1, 3]; they run 1, 2, 3 with "
                                                         "no gap"]
    assert not any("readings" in f or "teaching" in f for f in e.value.faults)
    # one fault is said as it always was: the rules that mend an answer after the last try read its start
    with pytest.raises(ValueError) as e:
        _fold(_answer(readings=[]))
    assert str(e.value).startswith("readings holds three to six key ideas") and "\n" not in str(e.value)
    assert P.told_faults([f"fault {k}" for k in range(P.FAULTS_TOLD + 5)]).endswith("Also: 5 more of the same kinds")


def test_a_hinge_says_each_thing_that_is_wrong_with_it_and_every_hinge_does():
    rows = [_hinge(of=["C:lemma/gain"], where=["nowhere"], confidence="certain",
                   sides=[{**_hinge()["sides"][0], "wants": "larger"}, _hinge()["sides"][1]]),
            _hinge(slug="another", name="Another", meets="Up to a constant, near the root.")]
    with pytest.raises(P.Faults) as e:
        P.parse_hinges(rows, items=_items(), used=set())
    told = "\n".join(e.value.faults)
    for words in ("hinges entry 1: of names the statement", "hinges entry 1: where names the items",
                  "hinges entry 1, side 1: a side is", "hinges entry 1: confidence is high, medium or low",
                  'hinges entry 2 says "up to"'):
        assert words in told, (words, told)
    assert len(e.value.faults) == 5


def test_a_heads_roles_are_refused_with_its_stages_in_one_refusal():
    items = [{**it, "role-there": "spine"} if it["id"] == "C:lemma/gain" else it for it in _items()]
    found: list[str] = []
    judged = P.head_roles({"roles": [{"of": "C:lemma/gain", "role": "tool"}, {"of": "nowhere", "role": "spine"}]},
                          items, found)
    assert len(judged) == 3 and len(found) == 3            # two rows that are no role, and a spine with no why
    assert found[2] == "gain is spine here and has no why: give it under roles"
    with pytest.raises(P.Faults) as e:
        P.parse_stages(_answer(stages=[_stage(obvious="")]), items=judged, taken=set(), sources=["h"],
                       step_kinds=KINDS, atem_of=None, faults=found)
    assert e.value.faults[:3] == found and e.value.faults[3].startswith("the reduction has no obvious")
    with pytest.raises(P.Faults):                          # asked alone, the roles' faults are raised
        P.head_roles({"roles": [{"of": "nowhere", "role": "spine"}]}, items)


def test_a_yield_and_an_audit_say_every_fault_too():
    items = _items()
    y = {"yield": {"says": "It delivers a bound.", "beyond": "perhaps", "bound": "roughly", "confidence": "medium",
                   "grounds": [{"of": "C:lemma/gain", "lines": "3-4"}], "chooses": [], "no-trivial": "None is."},
         "case": {"name": "A case", "given": "no number", "expect": "none"},
         "slack": [{"on": "nowhere"}]}
    with pytest.raises(P.Faults) as e:
        P.parse_yield(y, fname="X.lean", st=items[2], items=items, taken=set(), many=False)
    assert [f.split(" ")[0] for f in e.value.faults] == ["yield.beyond", "yield.bound", "the", "slack"]
    rows = [{"lines": "6", "kind": "note", "on": ""}, {"lines": "8-9", "kind": "note", "on": ""}]
    a = {"audit": [{"lines": "6", "verdict": "maybe"},
                   {"lines": "8-9", "verdict": "claim",
                    "claim": {"name": "a note", "says": "It says so.", "checked": "partial", "by": "nowhere",
                              "short-of": "", "mismatch": "size", "false-as-written": "no"}}],
         "works": [{"name": "A book", "summary": "A book the note cites.", "lines": "40"}]}
    with pytest.raises(P.Faults) as e:
        P.parse_comments(a, fname="X.lean", cat={}, items=items, rows=rows, taken=set())
    assert [f[:11] for f in e.value.faults] == ["lines 6: ve", "lines 8-9: ", "lines 8-9: ", "lines 8-9: ",
                                                "works entry"]
    assert "lines must be those of the comment that names it" in e.value.faults[4]


def test_a_refusal_of_several_faults_is_told_to_the_model_as_a_list_and_a_fold_is_told_what_to_check_first():
    ins = {"name": Value("string", "x"), "items": Value("string", "[]")}
    one = FP.stages_messages({}, {**ins, "failed": Value("string", "the reduction has no obvious")})
    assert one[-1]["content"].startswith("Your last answer could not be taken: the reduction has no obvious.")
    many = FP.stages_messages({}, {**ins, "failed": Value("string", P.told_faults(["a fault", "b fault", "c"]))})
    assert many[-1]["content"] == ("Your last answer could not be taken, for 3 reasons:\n- a fault\n- b fault\n- c\n"
                                   "Answer again, whole, so that every one of them is mended.")
    assert FP.FOLD_CHECK in FP.stages_messages({}, ins)[-1]["content"]
    for name, text in FP.SYSTEMS.items():                   # no system prompt grew: the asks are in the user message
        assert len(text) < 2000 or name.startswith("pshort"), (name, len(text))


# ---------------------------------------------------------------------------
# nothing-carried: refused where the model is asked, and a cited work's title is a name
# ---------------------------------------------------------------------------

QUOTED = ("the long form of the column of index k is the sum over the places of the level of the weights of the "
          "chain at that place")
TITLE = "On the classification of the automorphic representations of the general linear group over a function field"
SOURCE = (f"{TEXT_ONLY}\n\n/-- Here {QUOTED}. -/\ntheorem a : True := trivial\n\n"
          f"-- See [{TITLE}].\ntheorem b : True := trivial\n")


def _audit(says: str, **work) -> dict:
    return {"audit": [{"lines": "3", "verdict": "claim",
                       "claim": {"name": "the long form", "says": says, "checked": "not-checkable"}},
                      {"lines": "6", "verdict": "nothing"}],
            "works": [{"name": TITLE, "summary": "A paper the comment cites for the classification.", "lines": "6",
                       **work}]}


def test_the_audit_refuses_a_claim_that_quotes_its_comment_and_takes_a_cited_works_title():
    items = [_lemma("a", "4-4"), _lemma("b", "7-7")]
    rows = [{"lines": "3", "kind": "doc", "on": "a"}, {"lines": "6", "kind": "note", "on": "b"}]

    def parse(data, source=SOURCE):
        return P.parse_comments(data, fname="X.lean", cat={}, items=items, rows=rows, taken=set(), source=source)

    with pytest.raises(P.Faults) as e:
        parse(_audit(f"The comment says that {QUOTED}."))
    assert len(e.value.faults) == 1 and e.value.faults[0].startswith("lines 3: its summary carries the file's own")
    assert "say it again in words of your own, with no run of more than 80 characters" in e.value.faults[0]
    # said in the audit's own words it is taken, and the work keeps its title, which stands in the file whole
    done, new = parse(_audit("The comment gives the column's long form as a sum of weights over places."))
    work = next(it for it in new if it["type"] == "work")
    assert work["name"] == TITLE and P.carried_run(work["name"], SOURCE)
    assert P.carried_names(work) == ("name",) and P.carried_names(new[0]) == ()
    # a work's summary is the model's telling and is held as any other field
    with pytest.raises(P.Faults) as e:
        parse(_audit("It gives a sum.", summary=f"The comment cites {TITLE}."))
    assert e.value.faults == [e.value.faults[0]] and e.value.faults[0].startswith("works entry 1: its summary carries")
    # with no source handed over nothing is held (a caller of 0.9.2 reads as it did)
    parse(_audit(f"The comment says that {QUOTED}."), source=None)
    assert FP.OWN_WORDS in FP.comments_messages({}, {})[-1]["content"]
    # the check itself: the title stands, a quoting summary does not
    ctx = SimpleNamespace(engines={**H.engines(feed=None), **RE.engines()}, now=NOW, coprocessor=None)
    t = Value("text", SOURCE, origin={"path": "X.lean"})

    def carried(nodes: list[dict]) -> tuple[bool, str]:
        return C.verdict("nothing-carried", Value("fabula", {"name": "x", "nodes": nodes}), {"t": t},
                         {"modifiers": {}}, {"name": "survey"}, ctx)
    ok, why = carried(new)
    assert ok, why
    ok, why = carried([{**new[0], "summary": f"The comment says that {QUOTED}."}])
    assert not ok and "its summary carries the file's own text" in why
    ok, why = carried([{**work, "type": "person"}])           # a person's name is no title
    assert not ok and "its name carries" in why


def test_after_the_last_try_a_claim_keeps_the_sentences_that_are_the_models_own():
    data = _audit(f"The comment gives a sum. It says that {QUOTED}. It names no bound.")
    err = "lines 3: its says carries the file's own words (…)"
    assert P._claim_unsettled(data, err) is False           # that rule mends a verdict, never a quotation
    assert P._claim_reworded(data, err, SOURCE) is True
    assert data["audit"][0]["claim"]["says"] == "The comment gives a sum. It names no bound."
    assert P._claim_reworded(data, err, SOURCE) is False     # nothing is left to take out
    whole = _audit(f"It says that {QUOTED}.")
    assert P._claim_reworded(whole, err, SOURCE) is False    # no sentence of the model's own: the build says so
    assert P._claim_reworded(data, "lines 3: verdict is agrees", SOURCE) is False


# ---------------------------------------------------------------------------
# A head built from a part of an archive says that it is one
# ---------------------------------------------------------------------------

def _rules(stage, plan, info, mode, scaffolds, program):
    from enough.thym.coprocessor import RefusingCoprocessor
    return {"coprocessor": RefusingCoprocessor(), "agent_free": False, "rules": scaffolds, "preflight": None,
            "environment": {}, "root": H.host_root(), "engines": {**H.engines(feed=None), **RE.engines()},
            "calls": None}


def _archive(tmp_path: Path, more: str = "") -> Path:
    proj = tmp_path / "project"
    lib = proj / "Lib"
    lib.mkdir(parents=True)
    (lib / "A.lean").write_text(f"{TEXT_ONLY}\n{more}\ntheorem a_fact : True := trivial\n", encoding="utf-8")
    (lib / "B.lean").write_text(f"{TEXT_ONLY}\nimport Lib.A\nimport Mathlib.Tactic\n\ntheorem top : True := by\n"
                                "  exact a_fact\n", encoding="utf-8")
    return proj


def test_a_head_of_a_part_of_an_archive_says_so_by_rule_and_its_pshort_must_cite_it(tmp_path: Path):
    proj = _archive(tmp_path, more="import Lib.Deep.Bounds\nimport Lib.Deep.Sums\n")
    J.run_archive_build(proj, proj / "Lib", mode="rules", why="no model", runtime=_rules, now=NOW, target=["top"])
    head = J.fabulam_path(proj / "Lib")
    doc = HD.load(head)
    its = {n["id"]: n for n in doc["nodes"]}
    part = its[P.PART_OF_ID]
    assert part["type"] == "assumption" and part["carries"] == "must" and part["checked"] == "no"
    assert part["summary"] == ("The folder read is a part of Lib, not the whole of it: 2 modules of Lib that its "
                               "files import are not in the folder and were not read.")
    assert "Lib.Deep.Bounds, Lib.Deep.Sums" in part["says"] and "was not followed into them" in part["says"]
    own = its["C:dependency/lib"]
    assert own["summary"] == ("The folder is a part of Lib: it imports 2 modules of Lib that it does not hold, and "
                              "they were not read.")
    assert own["version"] == {"pending": "which commit of Lib is the folder a part of?"}   # not Lean's version
    assert its["C:dependency/mathlib"]["summary"] == "The archive imports modules of Mathlib."
    assert FAB.lint(head).errors == [], [str(e) for e in FAB.lint(head).errors]
    for density in P.DENSITIES:
        assert P.PART_OF_ID in P.must_cite(doc, doc["nodes"], density)
    text, _left = P.pshort_view({k: v for k, v in doc.items() if k != "nodes"}, doc["nodes"])
    assert P.PART_OF_ID in text                             # the entailer is shown it


def test_a_folder_that_holds_all_it_imports_of_its_own_name_is_no_part(tmp_path: Path):
    proj = _archive(tmp_path)
    J.run_archive_build(proj, proj / "Lib", mode="rules", why="no model", runtime=_rules, now=NOW, target=["top"])
    doc = HD.load(J.fabulam_path(proj / "Lib"))
    assert P.PART_OF_ID not in {n["id"] for n in doc["nodes"]}
    assert P.PART_OF_ID not in P.must_cite(doc, doc["nodes"], "expert")
    # by rule: one first name over the folder's modules, and an import under it that is no file of the folder
    ol = {"A.lean": {"imports": [{"module": "Lib.Z", "line": 2}, {"module": "Mathlib.X", "line": 3}]},
          "B.lean": {"imports": [{"module": "Lib.A", "line": 2}, {"module": "Lib.Z", "line": 3}]}}
    assert P.left_out({"A.lean": "Lib.A", "B.lean": "Lib.B"}, ol) == ("Lib", ["Lib.Z"], ["A.lean", "B.lean"])
    assert P.left_out({"A.lean": "A", "B.lean": "B"}, ol) is None          # the modules show no one name
    assert P.left_out({"A.lean": "Lib.A", "B.lean": "Other.B"}, ol) is None


# ---------------------------------------------------------------------------
# The head's spine stays the target part's, and a head's view has two more cuts
# ---------------------------------------------------------------------------

def test_the_heads_spine_stays_the_target_parts_and_a_long_head_is_cut_twice_more():
    # "reached" was measured on the first real run's head: 73,806 characters after the twelve cuts 0.9.2 shipped,
    # and 44,792 after the two below, against the 43,000 one request holds. The next cut would take a spine lemma
    # or a stage, which a pshort must cite. So the spine a head is given stays the target part's.
    assert HD.HEAD_SPINE_FROM == "target"
    says = "For every natural number the thing holds, and it holds for a reason that takes a full line to say. "
    lemmas = [{"id": f"C:lemma/l{k}", "type": "lemma", "name": f"l{k}", "lean": f"l{k}", "reached": "yes",
               "role": "spine" if k < 30 else "support", "says": says * 2, "why": says,
               "told-in": "fabula/x/a", "span": {"file": "X.lean", "lines": f"{k}-{k}"}} for k in range(120)]
    defs = [{"id": f"C:definition/d{k}", "type": "definition", "name": f"d{k}", "lean": f"d{k}", "reached": "yes",
             "says": says * 2, "fields": [{"name": "m", "says": says}],
             "span": {"file": "X.lean", "lines": f"{200 + k}-{200 + k}"}} for k in range(120)]
    relied = [{"id": f"C:reliance/r{k}", "type": "reliance", "name": f"r{k}", "on": "dependency", "lean": [f"M.r{k}"],
               "gives": says * 2, "told-in": "fabula/x/a"} for k in range(150)]
    stage = {"id": "C:part/main", "type": "part", "division": "stage", "number": 1, "stage": "reduction",
             "name": "Main", "says": says, "plain": says, "plain-if": "none",
             "steps": [f"C:lemma/l{k}" for k in range(40)] + ["C:definition/d0"]}
    items = lemmas + defs + relied + [stage]
    text, left = P.pshort_view({"name": "x"}, items)
    assert len(text) <= P.PSHORT_CHARS
    assert left[-2:] == ["the library results a head took from its parts",
                         "the definitions and lemmas no stage names, the spine lemmas kept"]
    rows = {r["id"] for r in mc.yaml_load(text)["items"]}
    assert not any(r.startswith("C:reliance/") for r in rows)
    assert {r for r in rows if r.startswith("C:definition/")} == {"C:definition/d0"}        # a stage's step
    assert {r for r in rows if r.startswith("C:lemma/")} == {f"C:lemma/l{k}" for k in range(30)}   # the spine
    assert "…" not in text


# ---------------------------------------------------------------------------
# What only an unnamed instance names is perhaps reached
# ---------------------------------------------------------------------------

def _graph() -> dict:
    # T names A. The instance I names L, which names M; nothing names I. The simp lemma S names K.
    kinds = {"T": "theorem", "A": "lemma", "I": "instance", "L": "lemma", "M": "lemma", "S": "lemma", "K": "lemma",
             "N": "lemma"}
    uses = {"T": ["A"], "I": ["L", "A"], "L": ["M"], "S": ["K"]}
    decls = {k: {"file": "f.lean", "line": i + 1, "kind": v, "attributes": ["simp"] if k == "S" else [],
                 "modifiers": []} for i, (k, v) in enumerate(kinds.items())}
    return {"ok": True, "language": "lean", "decls": decls, "uses": {k: uses.get(k, []) for k in decls},
            "used-by": {}, "outside": {}, "order": ["f.lean"],
            "files": {"f.lean": {"module": "f", "imports": [], "declarations": len(decls)}},
            "targets-by-rule": {"f.lean": ["T"]}}


def test_what_an_unnamed_instance_names_is_perhaps_reached_and_so_on_down():
    r = LR.reach(_graph(), ["T"])
    got = {k: v["reached"] for k, v in r["decls"].items()}
    assert got == {"T": "yes", "A": "yes",                  # reached by name stays `yes`, with its depth
                   "I": "perhaps", "L": "perhaps", "M": "perhaps",
                   "S": "perhaps", "K": "no",               # it passes on from an instance only
                   "N": "no"}
    assert r["decls"]["A"]["depth"] == 1 and r["decls"]["L"] == {"reached": "perhaps", "depth": None, "carries": 0}
    assert r["reached"] == 2 and r["files"]["f.lean"] == {"declarations": 8, "reached": 2, "perhaps": 4}


def test_a_lemma_only_an_instance_names_is_surveyed_as_one_a_model_reads(tmp_path: Path):
    proj = tmp_path / "project"
    proj.mkdir()
    lean = proj / "Held.lean"
    lean.write_text(f"{TEXT_ONLY}\n\nclass Bounded (n : Nat) : Prop where\n  le : n ≤ 9\n\n"
                    "theorem nine_le : 9 ≤ 9 := Nat.le_refl 9\n\ntheorem unused : True := trivial\n\n"
                    "instance : Bounded 9 := ⟨nine_le⟩\n\n"
                    "theorem final (n : Nat) [h : Bounded n] : n ≤ 9 := h.le\n", encoding="utf-8")
    out = J.run_file_build(proj, lean, mode="rules", why="no model", runtime=_rules, now=NOW, target=["final"])
    assert [r["stage"] for r in out["ran"]] == ["survey"], out
    doc = HD.load(proj / "held.fabulam.cosm")
    its = {n.get("lean"): n for n in doc["nodes"] if isinstance(n.get("lean"), str)}
    assert its["nine_le"]["reached"] == "perhaps" and its["unused"]["reached"] == "no"
    assert isinstance(its["nine_le"]["says"], dict) and "pending" in its["nine_le"]["says"]   # a model reads it
    assert "says" not in its["unused"]                       # what nothing reaches is outlined and never read
    assert FAB.lint(proj / "held.fabulam.cosm").errors == []
    ctx = SimpleNamespace(engines={**H.engines(feed=None), **RE.engines()}, now=NOW, coprocessor=None)
    t = Value("text", lean.read_text(encoding="utf-8"), origin={"path": "Held.lean"})
    ok, why = C.verdict("reach-agrees", Value("fabula", doc), {"t": t}, {"modifiers": {}}, {"name": "survey"}, ctx)
    assert ok, why


# ---------------------------------------------------------------------------
# A structure's fields give a hinge signal
# ---------------------------------------------------------------------------

def test_a_structures_fields_are_where_to_look_for_a_hinge():
    data = {"id": "C:definition/Chain.Data", "type": "definition", "lean": "Chain.Data", "form": "structure",
            "reached": "yes", "says": "What a chain carries.",
            "fields": [{"name": "m", "says": "The length of the chain. It lies between 2 and the logarithm."},
                       {"name": "m_mem"}, "no mapping"]}
    assert P.hinge_signals([data]) == [
        "the proof carries m, a field of C:definition/Chain.Data: The length of the chain. It lies between 2 and "
        "the logarithm.", "the proof carries m_mem, a field of C:definition/Chain.Data"]
    assert P.hinge_signals([{**data, "reached": "no"}])[0].startswith("none: ")     # one no target reaches
    assert P.hinge_signals([{**data, "reached": "perhaps"}])[0].startswith("none: ")
    many = {**data, "fields": [{"name": f"f{k}", "says": "A number."} for k in range(60)]}
    assert len(P.hinge_signals([many])) == P.SIGNAL_FIELDS    # where to look, never a list of all there is
    # the signals a fold had before stand first, in their order
    items = [{"id": "C:constant/c", "type": "constant", "name": "The factor 3", "where": ["C:lemma/a"]}, data]
    assert P.hinge_signals(items)[0] == "the proof fixes The factor 3, in C:lemma/a"
    # a hinge may name the structure and ground a side in its lines: nothing in the parser had to change
    lemmas = _items() + [{**data, "span": {"file": "X.lean", "lines": "31-40"}}]
    row = _hinge(where=["Chain.Data"])
    row["sides"][0]["grounds"] = [{"of": "Chain.Data", "lines": "33"}]
    [h] = P.parse_hinges([row], items=lemmas, used=set())
    assert h["where"] == ["C:definition/Chain.Data"] and h["sides"][0]["grounds"][0]["lines"] == "33"


# ---------------------------------------------------------------------------
# What the two rebuilds on the mended engine found (run 2 and run 3 of 2026-12-10)
# ---------------------------------------------------------------------------

def test_a_line_inside_one_listed_comment_is_that_comments_and_no_second_try():
    """Six of the eight second tries of the two rebuilds were an audit that gave a person, an aim or a work one
    line of the comment that names it, not the comment's lines as listed."""
    asked = {"1-5", "11-40", "44"}
    assert P.comment_holding((3, 3), asked) == (1, 5) and P.comment_holding((12, 20), asked) == (11, 40)
    assert P.comment_holding((6, 6), asked) is None and P.comment_holding((4, 12), asked) is None
    assert P.comment_holding((3, 3), {"1-5", "2-9"}) is None            # two hold it: nothing is guessed
    source = f"{TEXT_ONLY}\n\n/-- A note\nby a person\nof some length. -/\ntheorem a : True := trivial\n"
    rows = [{"lines": "3-5", "kind": "doc", "on": "a"}]
    data = {"audit": [{"lines": "3-5", "verdict": "nothing"}],
            "people": [{"name": "A Person", "summary": "The note's author, as the note says.", "lines": "4"}]}

    def parse(d):
        return P.parse_comments(d, fname="X.lean", cat={}, items=[_lemma("a", "6-6")], rows=rows, taken=set(),
                                source=source)
    _done, new = parse(data)
    person = next(it for it in new if it["type"] == "person")
    assert person["provenance"]["sources"] == ["X.lean#L3-L5"]      # the comment's lines, not the one line given
    with pytest.raises(P.Faults) as e:                      # a line in no listed comment is refused as before
        parse({**data, "people": [{**data["people"][0], "lines": "9"}]})
    assert e.value.faults == ["people entry 1: lines must be those of the comment that names it, as the comments "
                              "are listed"]


def test_a_head_does_not_tell_a_lemma_it_holds_as_a_result_taken_from_a_dependency():
    """Run 2's head told four lemmas of the folder as known results taken on trust: the target's part had read them
    as a dependency's (they stand in other files), and the head copied the reliances beside the lemmas themselves."""
    target = {"id": "C:statement/top", "type": "statement", "lean": "top", "reached": "yes",
              "span": {"file": "Top.lean", "lines": "3-9"}}
    crossing = {"id": "C:lemma/Deep.sign_of_half", "type": "lemma", "lean": "Deep.sign_of_half", "reached": "yes",
                "span": {"file": "Deep.lean", "lines": "1-2"}}

    def reliance(slug: str, lean: list[str]) -> dict:
        return {"id": f"C:reliance/{slug}", "type": "reliance", "name": slug, "summary": "It gives a sign.",
                "stance": "assumed", "on": "dependency", "lean": lean, "gives": "A sign.",
                "used-by": ["C:statement/top"]}
    pdoc = {"id": "fabula/x--Top", "nodes": [dict(target), reliance("ours-in-full", ["Deep.sign_of_half"]),
                                             reliance("ours-by-last-name", ["sign_of_half"]),
                                             reliance("outside", ["Nat.Prime.eq_one_or_self_of_dvd"])]}
    comp = {"id": "C:component/Top", "file": "Lib/Top.lean", "offers": ["C:statement/top"]}
    doc = {"nodes": [{"id": "C:component/Top", "type": "component", "files": ["C:file/f"],
                      "offers": ["C:statement/top"]}, {"id": "C:file/f", "type": "file", "path": "Lib/Top.lean"},
                     dict(target), dict(crossing)]}
    HD._copy_proof(doc, pdoc, comp, "oes:fabula/x--Top")
    assert [n["id"] for n in doc["nodes"] if n.get("type") == "reliance"] == ["C:reliance/outside"]
    assert HD._ours("sign_of_half", {"Deep.sign_of_half"}) and not HD._ours("of_half", {"Deep.sign_of_half"})


def test_a_name_of_one_letter_is_a_use_where_the_file_declares_it():
    """Run 2 left a definition unread that every sign of the proof is a value of: its name is one letter with a
    subscript, which the reader took for a variable wherever it stood."""
    text = (f"{TEXT_ONLY}\nnamespace Sign\n\ndef χ₄ (n : Nat) : Int := if n % 4 = 1 then 1 else -1\n\n"
            "theorem at_one : χ₄ 1 = 1 := by\n  decide\n\n"
            "theorem free (n : Nat) : n + m = m + n := by\n  omega\n\nend Sign\n")
    ol = LR.outline("Sign.lean", text)
    assert ol["ok"]
    refs = {d["qual"]: [(r["name"], r["to"]) for r in d["refs"]] for d in ol["defs"]}
    assert ("χ₄", "Sign.χ₄") in refs["Sign.at_one"]
    assert all(name != "m" for name, _to in refs["Sign.free"])      # a letter the file does not declare is no use
    assert all(to != "Sign.χ₄" for _n, to in refs["Sign.χ₄"])       # and a declaration does not use itself by it
    reach = LR.reach(LR.graph({"Sign.lean": ol}), ["Sign.at_one"])
    assert reach["decls"]["Sign.χ₄"]["reached"] == "yes"


def test_the_part_of_an_archive_item_claims_nothing_the_head_does_not_hold(tmp_path: Path):
    """Run 2's scorer: the item said that what the proof takes from the modules left out "is told as a result it
    leans on", and the head named no such result. It says only that it was not followed."""
    it = P.part_of_item("Lib", ["Lib.Deep"], ["Lib/A.lean"], 2, "Lib")
    assert it["says"].endswith("Those modules were not read, and what the proof takes from them was not followed "
                               "into them.") and "leans on" not in it["says"]


# ---------------------------------------------------------------------------
# The owner's rulings of 2026-12-10: the pshort for everyone is shown the student pshort; `part-told`
# ---------------------------------------------------------------------------

FIX = Path(__file__).resolve().parent / "fixtures" / "fabula" / "fabulam"
FIX_FAB = FIX / "primes-congruent-one.fabulam.cosm"


def _fix_pshort(density: str) -> str:
    return (FIX / f"primes-congruent-one.pshort-{density}-2026-11-22-1200.md").read_text(encoding="utf-8")


def _ctx() -> SimpleNamespace:
    return SimpleNamespace(engines={**H.engines(feed=None), **RE.engines()}, now=NOW, coprocessor=None)


def test_the_pshort_for_everyone_is_shown_the_student_pshort_and_its_footer_says_so():
    from enough.thym.values import read_value
    fab = read_value(FIX_FAB, "fabula")
    cat, items = P._fabulam(fab, "a fabulam")
    student = Value("short", _fix_pshort("student"))
    body = P.shown_body(student, cat, fab, "everyone")
    # the body alone: no line that rules write goes into the request
    assert body and not body.startswith("#") and "A pshort of" not in body and "entailed apart" not in body
    assert body.split("\n\n")[0] == P.pshort_parts(student.text())["body"][0]
    req = P.entail_pshort(_ctx(), fab, "everyone", **{"with": student})
    assert req.inputs["student"].text() == body and P.request_chars(req.inputs) <= P.REQUEST_CHARS
    assert "student" not in P.entail_pshort(_ctx(), fab, "everyone").inputs        # alone, it is shown none
    # the request says what the student pshort is for, and only when it is there
    shown = FP.pshort_messages({}, {k: v.text() for k, v in req.inputs.items()})[-1]["content"]
    assert FP.PSHORT_SHOWN in shown and body in shown and "cite nothing to it" in FP.PSHORT_SHOWN
    alone = FP.pshort_messages({}, {k: v.text() for k, v in req.inputs.items() if k != "student"})[-1]["content"]
    assert FP.PSHORT_SHOWN not in alone
    # only everyone is shown one, and only the student pshort of the same fabulam
    for density in ("expert", "student"):
        with pytest.raises(Exception, match="only the pshort for everyone is shown another"):
            P.entail_pshort(_ctx(), fab, density, **{"with": student})
    for other in (Value("short", _fix_pshort("expert")), Value("short", "Some words.\n"),
                  Value("short", _fix_pshort("student").replace("primes-congruent-one.fabulam.cosm", "x.fabulam.cosm"))):
        with pytest.raises(Exception, match="takes the student pshort of primes-congruent-one.fabulam.cosm"):
            P.entail_pshort(_ctx(), fab, "everyone", **{"with": other})
    # the view is held shorter by what the student pshort takes of the request
    full, _l = P.pshort_view(cat, items)
    assert P.pshort_view(cat, items, room=len(full) // 2)[1] != []
    # the footer: the clause stands before what was left out, and the footer's check holds it to what was sent
    foot = P.pshort_footer(cat, fab, "everyone", "2026-12-10", "m", ["the bookkeeping lemmas"], shown=True)
    assert foot == ("*a pshort of primes-congruent-one.fabulam.cosm, at everyone, entailed apart on 2026-12-10 by m; "
                    "shown the student pshort for order and emphasis; left out for length: the bookkeeping lemmas*")
    assert P._FOOT.match(foot).group("shown") and not P._FOOT.match(_fix_pshort("student").strip().split("\n")[-1]
                                                                 ).group("shown")
    text = _fix_pshort("everyone")
    assert text.rstrip().endswith(f"; {P.SHOWN_STUDENT}*")

    def footer(text: str, sent: dict, density: str = "everyone") -> tuple[bool, str]:
        v = P.short_value(text, fabula=fab, order="told", density=density, requests=[sent])
        return C.verdict("footer", v, {"f": fab}, {"modifiers": {"as": density}}, {"name": "entail"},
                         SimpleNamespace(engines={}, now=dt.datetime(2026, 11, 22, 12, 0, tzinfo=dt.timezone.utc),
                                         coprocessor=None))
    view = {"items": P.pshort_view(cat, items)[0]}
    assert footer(text, {**view, "student": body}) == (True, "")
    ok, why = footer(text, view)
    assert not ok and why == "the footer says the student pshort was shown, and no request carried it"
    ok, why = footer(text.replace(f"; {P.SHOWN_STUDENT}", ""), {**view, "student": body})
    assert not ok and why == "the request was shown the student pshort and the footer does not say so"
    # `apart` reads what was shown as it reads the items: a student pshort that carried lines would be refused
    v = P.short_value(text, fabula=fab, order="told", density="everyone",
                      requests=[{**view, "student": body + "\nlines: 12-14\n"}])
    ok, why = C.verdict("apart", v, {"f": fab}, {"modifiers": {"as": "everyone"}}, {"name": "entail"}, _ctx())
    assert not ok and why == "the request's student carries a span or lines"


def test_the_job_runs_the_shown_program_until_the_texts_block_holds_it():
    from enough import fabulac_job as fj
    from enough.thym import Refusal
    shipped = J.program_path(J.PSHORT_FILE).read_text(encoding="utf-8")
    prog = J.pshorts_program()
    assert not isinstance(fj._checked(None, prog), Refusal)
    if "entail f as everyone with " in shipped:             # the day the text's block is synced, the file is run
        assert prog == shipped
        return
    assert prog == shipped.replace(J.STUDENT_LINE + J.EVERYONE_LINE, J.SHOWN_LINES) and prog != shipped
    gives = [ln.strip().split("  ")[0] for ln in prog.splitlines() if ln.strip().startswith(("give ", "let "))]
    # the student pshort is given last: the three requests keep their numbers, and a recorded answer its name
    assert gives == ["give expert: entail f as expert", "let s = entail f as student",
                     "give everyone: entail f as everyone with s", "give student: s"]


def test_a_pshort_of_a_part_of_an_archive_says_that_it_tells_a_part():
    from enough.thym import contracts as ct
    from enough.thym import declarations as dc
    assert "part-told" in ct.CHECKS and "part-told" not in ct.AHEAD         # a row of the synced 7.3 (0.9.3)
    assert "part-told" in C.CHECKS.names()
    decl = dc.load()["entail"].view(1)
    for density in P.DENSITIES:
        assert "part-told" in dc.chosen(decl, as_word=density)["contract"]
    doc = mc.yaml_load(FIX_FAB.read_text(encoding="utf-8"))
    part = P.part_of_item("Mathlib", ["Mathlib.NumberTheory.Deep"], ["PrimesCongruentOne.lean"], 1, "Mathlib")
    whole, slice_ = Value("fabula", doc), Value("fabula", {**doc, "nodes": doc["nodes"] + [part]})
    text = _fix_pshort("expert")

    def told(fab: Value, text: str) -> tuple[bool, str]:
        v = P.short_value(text, fabula=fab, order="told", density="expert")
        return C.verdict("part-told", v, {"f": fab}, {"modifiers": {"as": "expert"}}, {"name": "entail"}, _ctx())
    assert told(whole, text) == (True, "")                  # a fabulam that is no part asks nothing
    ok, why = told(slice_, text)
    assert not ok and why == ("the fabulam tells a part of a larger archive and the pshort does not say so: cite "
                              "P:assumption/part-of-an-archive where it says what was read")
    foot = text.rstrip().split("\n")[-1]
    said = text.replace(foot, f"The file read is a part of a larger archive. [{P.PART_OF_ID}]\n\n{foot}")
    assert told(slice_, said) == (True, "")
