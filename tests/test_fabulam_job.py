"""The fabulam's jobs (0.9; `enough/fabulam_job.py`, `enough/fabulam_head.py`; Thym 20.13; the design
`docs/v090-fabulam-design.md`, sections 4.1 to 4.3, 5.2 and 6).

The file job: the six programs of `decompile-lean.thym` run in order over Mathlib's `PrimesCongruentOne.lean` (the
shipped fixture), each landing the fabulam with its run in `derived.runs`; a stopped build taken up again from disk;
the states a card shows. The archive job: a head over three small Lean files of our own
(`tests/fixtures/fabula/fabulam/own/Parity/`, never built, each saying so in its first line): its parts, the
declarations that cross, `statements-agree`, summaries upward, and the fold.

Every model answer is HAND-RECORDED (`tests/fixtures/fabula/fabulam/recorded/`; a person wrote each, and each file
says so). No model runs, nothing of Lean is run, and every run replays with no reader.
"""
from __future__ import annotations

import shutil
from types import SimpleNamespace
from pathlib import Path

import pytest

from enough import fabula as FAB
from enough import fabulam_head as HD
from enough import fabulam_job as J
from enough import macrocosm as mc
from enough import thym_host as H
from enough.canon_derive import DeriveCancelled
from enough.thym import Refusal
from enough.thym import check as ck
from enough.thym import parse as ps
from enough.thym import plan as pl
from enough.thym import run as RUN
from enough.thym import trace as T
from enough.thym.values import Value
from tests.test_fabulam_moves import (DEFAULT_CHECKING, LEAN, MIDDLE, NOW, OWN, REC, SPINE, TARGET, Recorded, build,
                                      engines, fab_path, fabulam, items_of, project, runtime)  # noqa: F401

PRIMES = REC / "primes-congruent-one"
CLONE = Path("/Users/m3u/METMcloud/fabulac-test-repos/mathlib4")


# ---------------------------------------------------------------------------
# The programs
# ---------------------------------------------------------------------------

def _compiled(name: str):
    text = (H.SHIPPED_PROGRAMS / name).read_text(encoding="utf-8")
    c = ck.check(ps.parse(text, path=name))
    assert not isinstance(c, Refusal), str(c)
    return c


def test_the_three_programs_compile_and_plan_and_only_the_survey_asks_nothing():
    assert J.STAGES == ("survey-the-proof", "read-the-proof", "audit-the-comments", "fit-the-wording",
                        "fold-the-argument", "raise-the-questions")
    assert J.program_path().name == "decompile-lean.thym" and J.program_path().parent == H.SHIPPED_PROGRAMS
    c = _compiled("decompile-lean.thym")
    assert [p.name for p in c.programs()] == list(J.STAGES)
    asks = {}
    for prog in c.programs():
        rows = [{"name": p.name, "type": p.type, "path": f"{p.name}.in", "sha256": "0" * 64} for p in prog.takes]
        plan = pl.plan(c, rows, program=prog.name)
        assert not isinstance(plan, Refusal), (prog.name, str(plan))
        asks[prog.name] = any(n.get("asks") for n in plan["nodes"] if n["type"] == "node")
    assert asks == {"survey-the-proof": False, "read-the-proof": True, "audit-the-comments": True,
                    "fit-the-wording": True, "fold-the-argument": True, "raise-the-questions": True}
    plan = pl.plan(c, [{"name": "t", "type": "text", "path": "t.lean", "sha256": "0" * 64},
                       {"name": "f", "type": "fabula", "path": "f.cosm", "sha256": "0" * 64}], program="read-the-proof")
    kept = [n for n in plan["nodes"] if n.get("keeps") == ["its-own-file"]]
    assert len(kept) == 1 and "derive" in str(kept[0])      # the reading keeps the contract block of the file
    a = _compiled("decompile-lean-archive.thym")
    assert [p.name for p in a.programs()] == list(J.HEAD_STAGES)
    e = _compiled("entail-pshort.thym")
    assert [p.name for p in e.programs()] == ["entail-the-pshorts"]
    assert "gives expert: short, student: short, everyone: short" in (H.SHIPPED_PROGRAMS / "entail-pshort.thym"
                                                                      ).read_text(encoding="utf-8")
    assert "the Lean is never read here; nothing is built or run" in (H.SHIPPED_PROGRAMS / "entail-pshort.thym"
                                                                       ).read_text(encoding="utf-8")


def test_under_rules_every_call_but_the_survey_is_refused_at_plan_time(project: Path):  # noqa: F811
    out = build(project, mode="rules", scaffolds=True)
    assert [r["stage"] for r in out["ran"]] == ["survey"] and not out["complete"]
    r = out["refusal"]
    assert (r["check"], r["program"]) == ("rules", "read-the-proof") and "outline only" in r["message"]
    from enough.thym import declarations as dc
    d = dc.load()
    assert dc.chosen(d["derive"].view(1), as_word="proof")["scaffold"] is None
    for axis in ("comments", "fit", "yield", "stages"):
        assert dc.chosen(d["construe"].view(1), as_word=axis)["scaffold"] is None


# ---------------------------------------------------------------------------
# The file job
# ---------------------------------------------------------------------------

def test_with_no_model_the_survey_lands_the_outline_and_the_read_waits(project: Path):  # noqa: F811
    lean = project / LEAN.name
    st = J.file_state(project, lean)
    assert (st["state"], st["exists"], st["landed"], st["of"], st["next"]) == ("none", False, 0, 5,
                                                                              "survey-the-proof")
    assert st["line"] == "no fabulam yet: building it writes primes-congruent-one.fabulam.cosm"
    assert st["targets"] == [TARGET] and st["checking"] is None
    out = build(project, mode="rules", why="the model is not running")
    assert [r["stage"] for r in out["ran"]] == ["survey"] and not out["complete"]
    r = out["refusal"]
    assert r["check"] == "no-model" and r["program"] == "read-the-proof" and r["message"].endswith(
        "; no model is running")
    assert "read-the-proof waits" in out["message"]
    st = out["state"]
    assert (st["state"], st["landed"], st["next"]) == ("outline", 1, "read-the-proof")
    assert st["line"] == "an outline: the survey landed by rules; reading waits for a model"
    # the survey's landing counts too: nothing read by a model yet, no comment set against the source
    assert fabulam(project)["counts"] == {"files": 1, "read": 0, "declarations": 4, "reached": 3, "spine": 0,
                                          "comments": 4, "agrees": 0, "claim": 0, "nothing": 0, "contradicted": 0}
    assert st["checking"] == DEFAULT_CHECKING              # the card shows the sentence of P:claim/checking, in full
    assert fabulam(project)["derived"]["completeness"] == "outline"


def test_the_six_stage_job_lands_a_whole_fabulam_that_passes_its_own_checks(project: Path):  # noqa: F811
    cp = Recorded(PRIMES)
    out = build(project, cp)
    assert out["complete"] and "refusal" not in out, out
    assert [r["stage"] for r in out["ran"]] == ["survey", "read", "audit", "fold", "question"]   # no wording: no fit
    assert out["message"] == "primes-congruent-one.fabulam.cosm: every stage landed"
    doc = fabulam(project)
    assert [r["program"] for r in doc["derived"]["runs"]] == [
        "survey-the-proof", "read-the-proof", "audit-the-comments", "fold-the-argument", "raise-the-questions"]
    assert doc["derived"]["completeness"] == "full"
    st = out["state"]
    assert (st["state"], st["line"], st["landed"], st["of"], st["next"]) == (
        "complete", "built: every stage landed", 5, 5, None)
    assert [s["stage"] for s in st["stages"] if s["landed"]] == ["survey", "read", "audit", "fold", "question"]
    # every check of 2.A: no error; the one warning is the rule's candidate the reading called bookkeeping
    rep = FAB.lint(fab_path(project))
    assert rep.errors == [], [str(e) for e in rep.errors]
    assert [(w.check, w.item) for w in rep.warnings] == [("spine-rule-differs", f"C:lemma/{MIDDLE}")]
    it = items_of(doc)
    spine, mid = it[f"C:lemma/{SPINE}"], it[f"C:lemma/{MIDDLE}"]
    assert (spine["role"], mid["role"]) == ("spine", "bookkeeping") and spine["why"].startswith("Without it")
    assert spine["leans-on"] == [f"C:reliance/{s}" for s in (
        "infinitely-many-primes", "a-cyclotomic-value-is-large", "a-root-is-prime-to-p", "a-root-has-order-k",
        "the-order-divides-p-minus-one")]
    assert it["C:reliance/a-root-has-order-k"]["lean"] == ["isRoot_cyclotomic_iff.mp"]     # as the file writes it
    assert it["C:reliance/infinitely-many-primes"]["stance"] == "assumed"
    y = it["P:yield/what-the-proof-delivers"]
    assert (y["beyond"], y["of"], y["bound"], y["confidence"]) == ("yes", f"C:statement/{TARGET}", "none", "medium")
    assert y["provenance"]["confidence"] == 0.35 and y["grounds"] == [{"of": f"C:lemma/{SPINE}", "lines": "33-59"}]
    case = it["P:case/k-three-n-two"]
    assert (case["from"], case["stands"], case["of"]) == ("worked", "inside", "P:yield/what-the-proof-delivers")
    assert doc["teaching"] == ["C:part/what-must-be-found", "C:part/a-number-built-to-have-the-right-factor",
                               "C:part/from-one-to-many"]
    assert doc["atem"]["of"] == f"C:statement/{TARGET}" and doc["atem"]["line"].startswith("For every whole number k")
    assert [(r["lines"], r["verdict"]) for r in doc["audit"]] == [("1-5", "nothing"), ("10-15", "agrees"),
                                                                 ("26-27", "agrees"), ("67", "agrees")]
    assert it["N:aim/primes-congruent-to-one"]["stance"] == "hearsay"
    # what was read, by rule, at every landing: the catalog's counts, after audit (0.9.2)
    assert doc["counts"] == {"files": 1, "read": 1, "declarations": 4, "reached": 3, "spine": 1, "comments": 4,
                             "agrees": 3, "claim": 0, "nothing": 1, "contradicted": 0}
    assert list(doc).index("counts") == list(doc).index("audit") + 1
    # completeness is written by the job, once, after the last program: the stages' move leaves it alone
    assert it["P:claim/checking"]["says"] == DEFAULT_CHECKING
    with pytest.raises(J.BuildError) as e:
        build(project, cp)
    assert e.value.status == 409 and "already built" in str(e.value)


def test_full_is_written_only_when_the_last_program_has_landed(project: Path):  # noqa: F811
    seen: list[str] = []

    def stop() -> bool:
        st = J.file_state(project, project / LEAN.name)
        if st["exists"]:
            seen.append(fabulam(project)["derived"]["completeness"])
        return st["landed"] >= 4                           # stop before the questions
    with pytest.raises(DeriveCancelled):
        build(project, should_stop=stop)
    assert set(seen) == {"outline"}
    st = J.file_state(project, project / LEAN.name)
    assert (st["state"], st["landed"], st["next"]) == ("partway", 4, "raise-the-questions")
    assert st["line"] == "4 of 5 stages landed; the build can take up again from question"
    assert FAB.lint(fab_path(project)).errors == []         # what has landed passes the checks as it stands
    out = build(project, resume_only=True)
    assert [r["stage"] for r in out["ran"]] == ["question"] and out["complete"]
    assert fabulam(project)["derived"]["completeness"] == "full"


def test_a_stopped_build_takes_up_again_from_disk_after_the_last_program_that_landed(project: Path):  # noqa: F811
    def stop() -> bool:
        return J.file_state(project, project / LEAN.name)["landed"] >= 2
    with pytest.raises(DeriveCancelled) as e:
        build(project, should_stop=stop)
    assert "nothing of it was written" in str(e.value)
    st = J.file_state(project, project / LEAN.name)
    assert (st["state"], st["landed"], st["next"]) == ("partway", 2, "audit-the-comments")
    cp = Recorded(PRIMES)
    out = build(project, cp, resume_only=True)
    assert [r["stage"] for r in out["ran"]] == ["audit", "fold", "question"] and out["complete"]
    assert not cp.asked("read")                             # the reading was not asked again


def test_a_file_that_changed_is_built_again_from_the_survey_and_one_that_is_gone_keeps_its_fabulam(project: Path):  # noqa: F811
    build(project, mode="rules", why="no model")
    lean = project / LEAN.name
    lean.write_text(lean.read_text(encoding="utf-8") + "\n-- a line added later\n", encoding="utf-8")
    st = J.file_state(project, lean)
    assert (st["state"], st["moved"], st["landed"], st["next"]) == ("moved", True, 0, "survey-the-proof")
    assert st["line"].startswith("the Lean file has changed since its fabulam was surveyed")
    with pytest.raises(J.BuildError) as e:
        build(project, mode="rules", why="no model", resume_only=True)
    assert e.value.status == 409 and "nothing to take up again" in str(e.value)
    out = build(project, mode="rules", why="no model")
    assert [r["stage"] for r in out["ran"]] == ["survey"] and out["state"]["state"] == "outline"
    assert fabulam(project)["source"]["lines"] == 77
    lean.unlink()
    st = J.file_state(project, lean)
    assert (st["state"], st["line"]) == ("gone", "the Lean file is not there any more; its fabulam stays as it is")
    with pytest.raises(J.BuildError) as e:
        build(project, mode="rules", why="no model")
    assert e.value.status == 404


def test_a_file_that_ends_in_more_than_three_results_waits_for_the_person_to_pick(tmp_path: Path):
    proj = tmp_path / "project"
    proj.mkdir()
    shutil.copy(OWN / "Many.lean", proj / "Many.lean")
    lean = proj / "Many.lean"
    assert J.targets_by_rule(lean) == ["Many.one_le_two", "Many.two_le_three", "Many.three_le_four",
                                       "Many.four_le_five"]
    st = J.file_state(proj, lean)
    assert (st["state"], st["line"]) == ("pick", "this file ends in 4 results: choose the one to tell")
    out = J.run_file_build(proj, lean, mode="rules", why="no model", runtime=runtime(), now=NOW)
    assert out["ran"] == [] and out["refusal"]["check"] == "pick" and not (proj / "many.fabulam.cosm").exists()
    out = J.run_file_build(proj, lean, mode="rules", why="no model", runtime=runtime(), now=NOW,
                           target=["Many.two_le_three"])
    assert [r["stage"] for r in out["ran"]] == ["survey"]
    doc = mc.yaml_load((proj / "many.fabulam.cosm").read_text(encoding="utf-8"))
    assert doc["source"]["target"] == ["Many.two_le_three"] and doc["source"]["target-by"] == "given"
    assert [n["id"] for n in doc["nodes"] if n["type"] == "statement"] == ["C:statement/Many.two_le_three"]
    # the person's choice is kept by the next build, which leaves it out
    again = J.run_file_build(proj, lean, mode="rules", why="no model", runtime=runtime(), now=NOW, restart=True)
    assert again["state"]["targets"] == ["Many.two_le_three"] and again["state"]["target_by"] == "given"
    # the same choice given again changes nothing: the build is taken up, not started again from the survey
    with pytest.raises(RuntimeError) as e:
        J.run_file_build(proj, lean, mode="model", runtime=runtime(Recorded(PRIMES)), now=NOW,
                         target=["Many.two_le_three"])
    assert "read was refused" in str(e.value) and J.file_state(proj, lean)["landed"] == 1


def test_with_a_public_wording_the_fit_runs_before_the_fold_and_without_lean(project: Path):  # noqa: F811
    shutil.copy(OWN / "wording.md", project / "wording.md")
    cp = Recorded(PRIMES)
    out = build(project, cp, wording="wording.md")
    assert out["complete"], out
    assert [r["stage"] for r in out["ran"]] == ["survey", "read", "audit", "fit", "fold", "question"]
    sent = cp.asked("fit")[0]
    assert "code" not in sent and "minFac" not in "".join(sent.values()) and "leave remainder 1" in sent["wording"]
    doc = fabulam(project)
    it = items_of(doc)
    assert doc["source"]["wording"] == "wording.md" and it["E:work/wording"]["stance"] == "hearsay"
    fit = it[f"P:fit/{TARGET}"]
    assert (fit["of"], fit["against"], fit["how"], fit["differences"]) == (f"C:statement/{TARGET}",
                                                                            "E:work/wording", "same", [])
    assert FAB.lint(fab_path(project)).errors == []
    assert out["state"]["wording"] == "wording.md" and out["state"]["of"] == 6


def test_a_run_replays_from_its_record_with_no_reader_and_no_model(project: Path, tmp_path: Path):  # noqa: F811
    """A recorded engine answer (the reader's outline, graph and reach) and a recorded model answer are replayed:
    the survey's run and the reading's run give their outputs again with no engine and no coprocessor. A run's
    inputs must be as they were, so the outline is put back before the reading's run is replayed (the job lands
    over it)."""
    root = tmp_path / "root"
    lean, fab = project / LEAN.name, fab_path(project)
    first = J.run_file_build(project, lean, mode="rules", why="no model", runtime=runtime(None, root), now=NOW)
    outline = fab.read_bytes()

    def stop() -> bool:
        return J.file_state(project, lean)["landed"] >= 2
    with pytest.raises(DeriveCancelled):
        J.run_file_build(project, lean, mode="model", runtime=runtime(Recorded(PRIMES), root), now=NOW,
                         should_stop=stop)
    read_run = next(r for r in fabulam(project)["derived"]["runs"] if r["program"] == "read-the-proof")["run"]
    survey_dir = Path(first["ran"][0]["trace"]).parent
    read_dir = T.find(read_run, root=root).parent
    assert sorted(p.name for p in (survey_dir / "candidates").glob("*-e*.cosm"))      # the reader's answers, recorded
    assert sorted(p.name for p in (read_dir / "candidates").glob("*.cosm"))
    fab.write_bytes(outline)
    for run_dir in (survey_dir, read_dir):
        again = RUN.replay(run_dir, inputs_root=project, root=tmp_path / "replays", engines={})
        assert isinstance(again, T.Trace) and again.replay["identical"], (run_dir.name, getattr(again, "replay", again))


def test_an_outside_agent_stands_in_as_the_model_through_a_folder_of_answers(project: Path, tmp_path: Path):  # noqa: F811
    """A calibration run: the model is whoever writes the answers. A request with no answer is written out and the
    build waits; with the answer beside it, the build takes up again and asks the next."""
    from tests.test_fabulam_moves import recorded
    answers = tmp_path / "answers"
    lean = project / LEAN.name
    given = {"read-the-proof": ["read"], "audit-the-comments": ["comments"], "fold-the-argument": ["yield", "stages"],
             "raise-the-questions": None}
    waited: list[str] = []
    out = None
    for _ in range(12):
        try:
            out = J.run_file_build(project, lean, mode="model", runtime=J.agent_runtime(project, answers,
                                                                                    who="a-blind-decompiler"), now=NOW)
            break
        except RuntimeError as e:
            assert "answer-wanted" in str(e) and "nothing of it was written" in str(e), str(e)
        request = max(answers.rglob("*.request.md"), key=lambda p: p.stat().st_mtime_ns)
        stage = request.parent.name
        waited.append(stage)
        assert request.parent.parent.name == "primes-congruent-one"
        text = request.read_text(encoding="utf-8")
        assert "## system" in text and "## user" in text and "## where the answer goes" in text
        if stage == "read-the-proof":
            assert "comments blanked" in text and "theorem exists_prime_gt_modEq_one" in text
            assert "Copyright" not in text                  # the agent that reads the proof sees no comment
        k = len(list(request.parent.glob("*.cosm")))
        body = "questions: []\n" if given[stage] is None else recorded(PRIMES, given[stage][k])
        answer = request.with_name(request.name.replace(".request.md", ".cosm"))
        answer.write_text("engine: model:a-blind-decompiler\noutput: |\n" + "".join(
            ("  " + ln if ln.strip() else "") + "\n" for ln in body.rstrip("\n").split("\n")), encoding="utf-8")
    assert out is not None and out["complete"], out
    assert waited == ["read-the-proof", "audit-the-comments", "fold-the-argument", "fold-the-argument",
                      "raise-the-questions"]
    doc = fabulam(project)
    assert {r.get("model") for r in doc["derived"]["runs"][1:]} == {"a-blind-decompiler"}
    assert FAB.lint(fab_path(project)).errors == []


def test_the_fixture_is_mathlibs_file_byte_for_byte():
    assert LEAN.read_text(encoding="utf-8").startswith("/-\nCopyright (c) 2020 Riccardo Brasca. All rights reserved.")
    notice = (LEAN.parent / "NOTICE.md").read_text(encoding="utf-8")
    assert "6ebcce37335bcb6bca64596e5d57bb3035648030" in notice and "Apache License, Version 2.0" in notice
    assert "Copyright (c) 2020 Riccardo Brasca. All rights reserved." in notice
    theirs = CLONE / "Mathlib" / "NumberTheory" / "PrimesCongruentOne.lean"
    if not theirs.is_file():
        pytest.skip("the Mathlib clone is not on this machine")
    assert theirs.read_bytes() == LEAN.read_bytes()


# ---------------------------------------------------------------------------
# The archive job: a head over three small Lean files of our own
# ---------------------------------------------------------------------------

@pytest.fixture
def archive(tmp_path: Path) -> Path:
    proj = tmp_path / "project"
    proj.mkdir()
    shutil.copytree(OWN / "Parity", proj / "Parity")
    return proj


def load(p: Path) -> dict:
    return mc.yaml_load(p.read_text(encoding="utf-8"))


def test_the_three_files_say_in_their_first_line_that_they_are_read_as_text_only():
    for p in sorted((OWN / "Parity").glob("*.lean")) + [OWN / "Many.lean"]:
        assert p.read_text(encoding="utf-8").split("\n")[0] == (
            "-- Read as text only: enough wrote this file for its tests, and Lean never built it."), p.name


def test_a_head_over_three_files_is_built_part_by_part_and_folded(archive: Path):
    cp = Recorded(REC / "parity")
    out = J.run_archive_build(archive, archive / "Parity", mode="model", runtime=runtime(cp), now=NOW,
                              target=["Parity.isEven_add"])
    assert out["complete"] and "refusal" not in out, out
    assert out["message"] == ("parity.fabulam.cosm: every stage landed; 3 of 3 files read; 0 not reached and left as "
                              "outlines")
    head_path = archive / "parity.fabulam.cosm"
    parts = {n: archive / "parity.fabulam.parts" / f"{n}.fabulam.cosm" for n in ("Basic", "Double", "Sum")}
    # every volume passes its own checks, parts-resolve and statements-agree among them
    for p in [head_path, *parts.values()]:
        rep = FAB.lint(p)
        assert rep.errors == [], (p.name, [str(e) for e in rep.errors])
    head = load(head_path)
    # the files were read in the order of the imports, and each part is named in that order
    assert [p["file"] for p in out["parts"]] == ["Basic.lean", "Double.lean", "Sum.lean"]
    assert [(p["uri"], p["path"]) for p in head["parts"]] == [
        (f"oes:fabula/parity--Parity-{n}", f"parity.fabulam.parts/{n}.fabulam.cosm") for n in ("Basic", "Double",
                                                                                              "Sum")]
    for p in head["parts"]:
        assert p["sha256"] == HD._sha(archive / p["path"])
    it = items_of(head)
    # the declarations that cross, stated in the head with what the part says, and where each is told
    st, iseven, dbl = (it["C:statement/Parity.isEven_add"], it["C:definition/Parity.IsEven"],
                       it["C:lemma/Parity.double_add"])
    assert (st["depth"], iseven["depth"], dbl["depth"]) == (0, 1, 1)
    assert st["uses"] == ["C:definition/Parity.IsEven", "C:lemma/Parity.double_add"]
    assert st["told-in"] == "oes:fabula/parity--Parity-Sum/C/statement/Parity.isEven_add"
    assert dbl["told-in"] == "oes:fabula/parity--Parity-Double/C/lemma/Parity.double_add"
    double, summ, basic = load(parts["Double"]), load(parts["Sum"]), load(parts["Basic"])
    theirs = items_of(double)["C:lemma/Parity.double_add"]
    assert (dbl["says"], dbl["digest"]) == (theirs["says"], theirs["digest"])
    assert dbl["says"] == "For all natural numbers a and b, 2 · a + 2 · b = 2 · (a + b)."
    assert iseven["says"] == items_of(basic)["C:definition/Parity.IsEven"]["says"]
    # the fold judged the crossing lemma for the whole argument, beside its role in its own part
    assert (theirs["role"], dbl["role-there"], dbl["role"]) == ("support", "support", "spine")
    assert dbl["why"].startswith("Without it the two halves could not be gathered into one.")
    # a part that uses a crossing declaration relies on the head's statement of it, and the two agree
    rel = items_of(summ)["C:reliance/Parity.double_add"]
    assert (rel["on"], rel["stance"], rel["lean"], rel["digest"]) == ("part", "deduced", ["Parity.double_add"],
                                                                      dbl["digest"])
    assert rel["stated-in"] == "oes:fabula/parity/C/lemma/Parity.double_add" and rel["gives"] == dbl["says"]
    assert rel["linked"] == "last"        # the file writes `double_add`; its namespace supplies the rest (0.9.2)
    assert items_of(summ)["C:statement/Parity.isEven_add"]["leans-on"] == ["C:reliance/Parity.IsEven",
                                                                         "C:reliance/Parity.double_add"]
    assert summ["head"] == basic["head"] == "oes:fabula/parity"
    assert summ["source"]["path"] == "../Parity/Sum.lean" and summ["source"]["module"] == "Parity.Sum"
    # in a part: reached and depth are the archive's, carries counts within the part's own file
    b = items_of(basic)
    assert (b["C:definition/Parity.IsEven"]["reached"], b["C:definition/Parity.IsEven"]["depth"],
            b["C:definition/Parity.IsEven"]["carries"]) == ("yes", 1, 0)
    assert b["C:lemma/Parity.isEven_double"]["reached"] == "no" and "role" not in b["C:lemma/Parity.isEven_double"]
    assert "says" not in b["C:lemma/Parity.isEven_double"]              # what the targets do not reach is not read
    assert basic["atem"]["of"] == "C:definition/Parity.IsEven"          # a part with no final theorem
    assert not [n for n in basic["nodes"] if n["type"] in ("statement", "yield")]
    # summaries upward: each component, and the target's yield with its worked example
    comp = it["C:component/Parity.Sum"]
    assert comp["does"] == summ["atem"]["line"] and comp["stages"] == ["What must be shown", "Adding the halves"]
    assert comp["counts"] == {"declarations": 1, "reached": 1, "spine": 0, "comments": 3, "agrees": 2, "claim": 0,
                              "nothing": 1, "contradicted": 0} and comp["completeness"] == "full"
    assert comp["told-in"] == "oes:fabula/parity--Parity-Sum" and comp["offers"] == ["C:statement/Parity.isEven_add"]
    # the head's own count: its files, those a model read, and its components' counts summed (0.9.2)
    comps = [n for n in head["nodes"] if n["type"] == "component"]
    assert list(head["counts"]) == ["files", "read", "declarations", "reached", "spine", "comments", "agrees",
                                    "claim", "nothing", "contradicted"]
    assert (head["counts"]["files"], head["counts"]["read"]) == (3, 3)
    for k in list(head["counts"])[2:]:
        assert head["counts"][k] == sum(c["counts"][k] for c in comps), k
    # the part that holds the target gives the head the step inside its final theorem; it has no spine lemma of
    # its own, no library reliance, no hinge and no contradicted claim, so nothing else goes up
    step = it["C:step/the-witness"]
    assert (step["inside"], step["span"]) == ("C:statement/Parity.isEven_add", {"file": "Sum.lean", "lines": "15-17"})
    assert step["told-in"] == "oes:fabula/parity--Parity-Sum/C/step/the-witness"
    assert step["says"] == items_of(summ)["C:step/the-witness"]["says"]
    assert not [n for n in head["nodes"] if n["type"] in ("hinge", "reliance")]
    y = it["P:yield/what-the-proof-delivers"]
    assert y["told-in"] == "oes:fabula/parity--Parity-Sum/P/yield/what-the-proof-delivers"
    assert y["says"] == items_of(summ)["P:yield/what-the-proof-delivers"]["says"]
    assert y["grounds"] == [{"of": "C:statement/Parity.isEven_add", "lines": "14-17"}]
    assert it["P:case/six-and-ten"]["of"] == "P:yield/what-the-proof-delivers"
    # the fold: the head's own stages, teaching order, reading and atem, from the summaries, with no Lean
    assert head["teaching"] == ["C:part/what-must-be-shown", "C:part/the-doubles-add"]
    assert it["C:part/the-doubles-add"]["steps"] == ["C:lemma/Parity.double_add"]
    assert head["atem"]["line"].startswith("For all natural numbers m and n") and head["derived"]["completeness"] == \
        "full"
    sent = cp.asked("head")[0]
    assert set(sent) == {"fabulam", "name", "components", "crossing", "yields", "steps", "signals"}
    assert "C:step/the-witness" in sent["steps"] and sent["signals"].startswith("none: the proof chooses nothing")
    assert "rw [" not in "".join(sent.values()) and "obtain" not in "".join(sent.values())
    assert "Parity.double_add" in sent["crossing"] and "role-there: support" in sent["crossing"]
    # no request held more than one file: each reading named its own file and saw its neighbours by statement only
    read_sum = cp.asked("read.Sum")[0]
    assert read_sum["path"] == "Sum.lean" and "Parity.double_add: For all natural numbers a and b" in \
        read_sum["neighbours"]
    assert "Nat.mul_add" not in read_sum["code"]
    st = J.archive_state(archive, archive / "Parity")
    assert (st["state"], st["files"], st["read"], st["unreached"]) == ("complete", 3, 3, 0)
    assert st["head_line"] == "3 of 3 files read; 0 not reached and left as outlines"
    assert [(p["file"], p["state"], p["tied"]) for p in st["parts"]] == [("Basic.lean", "complete", True),
                                                                        ("Double.lean", "complete", True),
                                                                        ("Sum.lean", "complete", True)]


def test_a_head_of_more_parts_than_one_request_carries_folds_in_rounds(archive: Path, monkeypatch):
    """The design's 4.4: a head with more than `HEAD_PARTS` parts folds in rounds, then once over the rounds' notes."""
    from enough.thym.moves import proof as P
    from tests.test_fabulam_moves import recorded
    monkeypatch.setattr(P, "HEAD_PARTS", 2)
    notes = ["notes:\n  - 'Parity.Basic says what even means, and Parity.Double adds two doubles.'\n",
             "notes:\n  - 'Parity.Sum shows the sum of two even numbers is even.'\n"]
    cp = Recorded(REC / "parity", {"head": [*notes, recorded(REC / "parity", "head")]})
    out = J.run_archive_build(archive, archive / "Parity", mode="model", runtime=runtime(cp), now=NOW,
                              target=["Parity.isEven_add"])
    assert out["complete"], out
    asked = cp.asked("head")
    assert [a.get("round") for a in asked] == ["1 of 2", "2 of 2", None]
    assert "components" not in asked[2] and "Parity.Sum shows the sum" in asked[2]["notes"]
    assert asked[0]["components"].count("- id: C:component/") == 2
    assert FAB.lint(archive / "parity.fabulam.cosm").errors == []


def test_a_file_the_target_does_not_reach_is_outlined_by_rule_and_never_read(archive: Path):
    shutil.copy(OWN / "Many.lean", archive / "Parity" / "Many.lean")      # a fourth file, of no use to the target
    cp = Recorded(REC / "parity")
    out = J.run_archive_build(archive, archive / "Parity", mode="model", runtime=runtime(cp), now=NOW,
                              target=["Parity.isEven_add"])
    assert out["complete"], out
    assert out["state"]["head_line"] == "3 of 4 files read; 1 not reached and left as outlines"
    assert not [k for k, _ in cp.sent if k.endswith(".Many")]              # no model read the unreached file
    head = load(archive / "parity.fabulam.cosm")
    comp = items_of(head)["C:component/Parity.Many"]
    assert comp["does"].startswith("No declaration of it is reached from the targets")
    assert {k: comp["counts"][k] for k in ("declarations", "reached", "spine")} == {
        "declarations": 4, "reached": 0, "spine": 0} and comp["completeness"] == "outline"
    assert comp["counts"]["comments"] > 0 and {comp["counts"][k] for k in ("agrees", "claim", "nothing",
                                                                           "contradicted")} == {0}
    assert (head["counts"]["files"], head["counts"]["read"]) == (4, 3)
    assert comp["told-in"] == "oes:fabula/parity--Parity-Many"
    path = archive / "parity.fabulam.parts" / "Many.fabulam.cosm"
    part = load(path)
    assert part["derived"]["completeness"] == "outline"
    assert [r["program"] for r in part["derived"]["runs"]] == ["survey-the-proof"]
    assert {x["reached"] for x in part["nodes"] if x["type"] in ("lemma", "statement", "definition")} == {"no"}
    assert not [x for x in part["nodes"] if x["type"] == "statement"] and part["source"]["target"] == [
        "Parity.isEven_add"]                                               # a part repeats the head's target
    assert FAB.lint(path).errors == [] and FAB.lint(archive / "parity.fabulam.cosm").errors == []
    assert "parity.fabulam.parts/Many.fabulam.cosm" in [p["path"] for p in head["parts"]]


def test_with_no_model_the_head_and_every_part_are_outlined_and_the_job_takes_up_again(archive: Path):
    out = J.run_archive_build(archive, archive / "Parity", mode="rules", why="the model is not running",
                              runtime=runtime(), now=NOW, target=["Parity.isEven_add"])
    assert not out["complete"] and out["refusal"]["check"] == "no-model"
    st = out["state"]
    assert st["state"] == "partway" and [(p["file"], p["state"], p["tied"]) for p in st["parts"]] == [
        ("Basic.lean", "outline", True), ("Double.lean", "outline", True), ("Sum.lean", "outline", True)]
    for p in [archive / "parity.fabulam.cosm", *(archive / "parity.fabulam.parts").glob("*.cosm")]:
        assert FAB.lint(p).errors == [], p.name
    cp = Recorded(REC / "parity")
    again = J.run_archive_build(archive, archive / "Parity", mode="model", runtime=runtime(cp), now=NOW)
    assert again["complete"], again
    assert [r["stage"] for r in again["ran"] if r.get("file") == "Basic.lean"] == ["read", "audit", "fold",
                                                                                   "question"]
    assert again["state"]["targets"] == ["Parity.isEven_add"]             # the person's target was kept


def test_survey_refuses_past_the_band_in_the_python_bands_words(tmp_path: Path):
    proj = tmp_path / "project"
    (proj / "Big").mkdir(parents=True)
    for k in range(61):
        (proj / "Big" / f"F{k}.lean").write_text(f"theorem t{k} : True := trivial\n", encoding="utf-8")
    with pytest.raises(RuntimeError) as e:
        J.run_archive_build(proj, proj / "Big", mode="rules", why="no model", runtime=runtime(), now=NOW,
                            target=["t0"])
    assert "more than sixty Lean files: past what this build reads" in str(e.value)
    shutil.rmtree(proj / "Big")
    (proj / "Long").mkdir()
    (proj / "Long" / "L.lean").write_text("theorem t : True := trivial\n" + "-- a line\n" * 12001, encoding="utf-8")
    with pytest.raises(RuntimeError) as e:
        J.run_archive_build(proj, proj / "Long", mode="rules", why="no model", runtime=runtime(), now=NOW)
    assert "more than twelve thousand lines of Lean: past what this build reads" in str(e.value)


def test_where_a_fabulam_lives_and_what_the_host_knows_before_the_survey(tmp_path: Path):
    clone = tmp_path / "work" / "lib4"
    (clone / "Lib" / "Num").mkdir(parents=True)
    (clone / "lean-toolchain").write_text("leanprover/lean4:v4.37.0-rc1\n", encoding="utf-8")
    (clone / "LICENSE").write_text("Apache License\nVersion 2.0, January 2004\n", encoding="utf-8")
    lean = clone / "Lib" / "Num" / "PrimesCongruentOne.lean"
    shutil.copy(LEAN, lean)
    root, where = HD.home(lean)
    assert (root, where) == (clone, tmp_path / "work")       # beside the folder that holds lean-toolchain
    fab = J.fabulam_path(lean)
    assert fab == tmp_path / "work" / "primes-congruent-one.fabulam.cosm"
    doc = HD.catalog_alone(lean, target=None, said="It builds.", said_by="A maintainer")
    src = doc["source"]
    assert (src["path"], src["toolchain"], src["module"]) == ("lib4/Lib/Num/PrimesCongruentOne.lean",
                                                             "leanprover/lean4:v4.37.0-rc1",
                                                             "Lib.Num.PrimesCongruentOne")
    assert src["checking"] == {"said": "It builds.", "said-by": "A maintainer"} and doc["nodes"] == []
    assert "target" not in src                               # the rule finds it at the survey
    # 0.9.2: an entry left out keeps what was there; an empty one clears it (said: the whole entry; said_at: its when)
    full = HD.catalog_alone(lean, said="It builds.", said_by="A maintainer", said_at="2026-11-20")
    assert HD.catalog_alone(lean, before=full)["source"]["checking"] == full["source"]["checking"]
    assert HD.catalog_alone(lean, before=full, said_at="")["source"]["checking"] == {"said": "It builds.",
                                                                                   "said-by": "A maintainer"}
    assert "checking" not in HD.catalog_alone(lean, before=full, said="")["source"]
    assert "checking" not in HD.catalog_alone(lean, before=full, said="", said_by="Someone else")["source"]
    assert J._entries_changed(full, None, None, "", None, None) and J._entries_changed(full, None, None, None, None, "")
    assert not J._entries_changed(full, None, None, None, None, None)
    assert not J._entries_changed(HD.catalog_alone(lean), None, None, "", None, None)   # nothing there to clear
    head = J.fabulam_path(clone / "Lib" / "Num")
    assert head == tmp_path / "work" / "num.fabulam.cosm"
    assert HD.part_path(head, "Sub/File.lean") == tmp_path / "work" / "num.fabulam.parts" / "Sub" / "File.fabulam.cosm"
    out = J.run_file_build(tmp_path / "work", lean, mode="rules", why="no model", runtime=runtime(), now=NOW)
    got = mc.yaml_load(fab.read_text(encoding="utf-8"))
    assert got["source"]["toolchain"] == "leanprover/lean4:v4.37.0-rc1" and out["state"]["state"] == "outline"
    assert got["source"]["module"] == "Lib.Num.PrimesCongruentOne"
    means = next(n for n in got["nodes"] if n["id"] == "R:means/lean")
    assert means["version"] == "leanprover/lean4:v4.37.0-rc1"


# ---------------------------------------------------------------------------
# Found by the first real runs (lane M6)
# ---------------------------------------------------------------------------

def test_a_file_is_never_taken_for_another_librarys_module_of_the_same_last_name():
    """A folder's `ZMod.lean` is `<the folder's module>.ZMod` even when a file of the set imports
    `Lib.Analysis.Fourier.ZMod`, which sorts first and ends in the same name."""
    from enough.thym.moves import proof as P
    outlines = {"Top.lean": {"imports": [{"module": "Lib.Num.Series.Mid"}, {"module": "Lib.Analysis.Fourier.ZMod"}]},
                "Mid.lean": {"imports": [{"module": "Lib.Num.Series.ZMod"}, {"module": "Lib.Algebra.Basic"}]},
                "ZMod.lean": {"imports": [{"module": "Lib.Num.Series.Basic"}]},
                "Basic.lean": {"imports": []}}
    want = {p: "Lib.Num.Series." + p[:-5] for p in outlines}
    assert P._modules(sorted(outlines), outlines) == want
    assert P._modules(sorted(outlines), outlines, "Lib.Num.Series") == want
    assert P._modules(["A.lean"], {"A.lean": {"imports": []}}) == {"A.lean": "A"}


def test_a_chunks_answer_that_is_no_yaml_is_asked_again_and_a_failing_extra_is_left_out_at_last(tmp_path: Path):
    """A reading in more than one request: an answer the YAML parser refuses is asked again (it is no fault of the
    runtime), and when the last try still holds a reliance the file does not write, that entry alone is left out."""
    from enough.thym.moves import answer_mapping
    from enough.thym.moves import proof as P
    with pytest.raises(ValueError) as bad:
        answer_mapping("declarations:\n  - lean: \"a\"\n    says: 'it's broken: here'\n  - lean: b\n")
    assert "not YAML that can be read at line" in str(bad.value) and "quote any value" in str(bad.value)
    proj = tmp_path / "project"
    proj.mkdir()
    lines = ["-- Read as text only: enough wrote this file for its tests, and Lean never built it.", "",
             "theorem long_one : True := by"]
    lines += [f"  have h{k} : True := trivial" for k in range(1, 351)] + ["  exact h350", ""]
    lean = proj / "Long.lean"
    lean.write_text("\n".join(lines), encoding="utf-8")
    note = "notes:\n  - 'These lines restate what is already known, one small step after another.'\n"
    broken = "declarations:\n  - lean: \"long_one\"\n    says: 'it's broken: here'\n  - lean: b\n"
    invented = """declarations:
  - lean: "long_one"
    says: 'The statement that is always true holds.'
    quantifiers: [{kind: for-all, what: 'nothing: the statement has no variable'}]
    method: 'It restates what is already known, step after step, and then concludes.'
reliances:
  - {slug: made-up, name: 'a made-up result', lean: [Nat.no_such_lemma_anywhere], known-as: 'nothing', field: none, case: 'none', gives: 'Nothing.'}
"""
    assert P.CHUNK_TRIES == 3
    from enough.thym.coprocessor import candidate

    class AsWritten(Recorded):
        """An answer that is no YAML reaches the move as the model wrote it (the app's coprocessor does the same)."""
        def complete(self, contract, inputs, *, budget):
            try:
                return super().complete(contract, inputs, budget=budget)
            except Exception:  # noqa: BLE001
                return candidate(broken, engine="model:hand-recorded", tokens=0)

    cp = AsWritten(REC / "primes-congruent-one", {"read": [note, note, broken, invented, invented]})
    with pytest.raises(Exception) as e:                    # the build goes on to the audit, which has no answer here
        J.run_file_build(proj, lean, mode="model", runtime=runtime(cp), now=NOW)
    assert "audit" in str(e.value) or "comments" in str(e.value)
    asked = cp.asked("read")
    assert len(asked) == 5 and "not YAML that can be read" in asked[3]["failed"]
    assert "Nat.no_such_lemma_anywhere" in asked[4]["failed"]
    doc = mc.yaml_load((proj / "long.fabulam.cosm").read_text(encoding="utf-8"))
    its = items_of(doc)
    assert its["C:statement/long_one"]["method"].startswith("It restates")
    assert not [i for i in its if i.startswith("C:reliance/")]      # the invented reliance was left out by rule


def test_two_parts_of_one_name_in_two_folders_keep_their_answers_apart(tmp_path: Path):
    """An outside agent's answers sit under the part's folders below `<head>.fabulam.parts/`."""
    make = J.agent_runtime(tmp_path, tmp_path / "answers", who="a-blind-decompiler")
    seen = []
    for sub in ("MulChar", "Cyclotomic"):
        part = tmp_path / "num.fabulam.parts" / sub / "Basic.fabulam.cosm"
        plan = {"inputs": [{"name": "t", "path": f"{sub}/Basic.lean"}, {"name": "f", "path": str(part)}]}
        seen.append(make("read-the-proof", plan, None, "model", False, None)["coprocessor"].folder)
    assert seen == [tmp_path / "answers" / "MulChar" / "Basic" / "read-the-proof",
                    tmp_path / "answers" / "Cyclotomic" / "Basic" / "read-the-proof"]
    plan = {"inputs": [{"name": "f", "path": str(tmp_path / "primes-congruent-one.fabulam.cosm")}]}
    assert make("read-the-proof", plan, None, "model", False, None)["coprocessor"].folder == (
        tmp_path / "answers" / "primes-congruent-one" / "read-the-proof")


# ---------------------------------------------------------------------------
# 0.9.2: the head tells the proof
# ---------------------------------------------------------------------------

@pytest.fixture
def balance_archive(tmp_path: Path):
    """A head over one file of our own, `own/Balance.lean`, which holds the target, two spine lemmas, a hinge and a
    comment its Lean contradicts. Every answer is hand-recorded."""
    proj = tmp_path / "project"
    (proj / "Balance").mkdir(parents=True)
    shutil.copy(OWN / "Balance.lean", proj / "Balance" / "Balance.lean")
    cp = Recorded(REC / "balance")
    out = J.run_archive_build(proj, proj / "Balance", mode="model", runtime=runtime(cp), now=NOW)
    assert out["complete"] and "refusal" not in out, out
    head = proj / "balance.fabulam.cosm"
    doc = load(head)
    return proj, cp, head, doc, proj / doc["parts"][0]["path"]


def test_the_part_that_holds_the_target_gives_its_head_the_proof(balance_archive):
    proj, cp, head_path, head, part_path = balance_archive
    for p in (head_path, part_path):
        rep = FAB.lint(p)
        assert rep.errors == [], (p.name, [str(e) for e in rep.errors])
    part = load(part_path)
    uri = head["parts"][0]["uri"]
    it, theirs = items_of(head), items_of(part)
    st = "C:statement/Balance.err_le"
    saving, cost = it["C:lemma/Balance.saving_le"], it["C:lemma/Balance.cost_le"]
    # the spine lemmas, in the shape a crossing item has, each told in its part
    for lemma in (saving, cost):
        mine = theirs[lemma["id"]]
        assert (lemma["lean"], lemma["says"], lemma["digest"], lemma["depth"]) == (
            mine["lean"], mine["says"], mine["digest"], mine["depth"])
        assert lemma["told-in"] == f"{uri}/C/lemma/{lemma['lean']}" and lemma["span"]["file"] == "Balance.lean"
        assert (lemma["role-there"], lemma["why-there"]) == ("spine", mine["why"])
        assert (lemma["role"], lemma["why"]) == ("spine", mine["why"])     # the head's fold took the part's role
    assert (saving["automation"], saving["followed"]) == (["nlinarith"], "yes") and "followed" not in cost
    # the component's offers stay the crossing items: the part's reach starts from them
    comp = next(n for n in head["nodes"] if n["type"] == "component")
    assert comp["offers"] == [st]
    # uses, by rule: the statement names the copied lemmas it reaches in the part, so the spine's chain holds
    assert it[st]["uses"] == ["C:lemma/Balance.saving_le", "C:lemma/Balance.cost_le"]
    # the steps inside what the head now holds
    assert it["C:step/the-product"]["inside"] == "C:lemma/Balance.saving_le"
    assert it["C:step/adding-the-two"]["inside"] == st
    assert it["C:step/the-product"]["span"] == {"file": "Balance.lean", "lines": "21-22"}
    # the library result a held lemma leans on
    rel = it["C:reliance/dividing-by-a-positive-number"]
    assert (rel["stance"], rel["on"], rel["lean"], rel["used-by"]) == ("assumed", "dependency", ["div_le_iff"],
                                                                      ["C:lemma/Balance.saving_le"])
    assert rel["gives"] == theirs[rel["id"]]["gives"] and saving["leans-on"] == [rel["id"]]
    # the hinge: every ground of it names an item the head holds; its `of` is the head's statement
    h, ph = it["P:hinge/how-many-rounds"], theirs["P:hinge/how-many-rounds"]
    assert h["of"] == [st] and h["where"] == [st]            # the definition that fixes the rounds does not cross
    assert (h["quantity"], h["sides"], h["meets"], h["grounds"], h["confidence"]) == (
        ph["quantity"], ph["sides"], ph["meets"], ph["grounds"], ph["confidence"])
    assert h["told-in"] == f"{uri}/P/hinge/how-many-rounds"
    # the claim the source contradicts goes up; the one the lines cannot settle stays in its part
    claim = it["P:claim/the-cost-is-at-most-the-root"]
    assert (claim["checked"], claim["by"], claim["mismatch"]) == ("contradicted", ["C:lemma/Balance.cost_le"],
                                                                 "formula")
    assert claim["about"] == "C:lemma/Balance.cost_le" and "P:claim/the-saving-shrinks" not in it
    # the counts: the component gains its part's comment verdicts, and the head sums its components
    want = {"declarations": 4, "reached": 4, "spine": 2, "comments": 6, "agrees": 3, "claim": 2, "nothing": 1,
            "contradicted": 1}
    assert comp["counts"] == want and head["counts"] == {"files": 1, "read": 1, **want}
    # the fold was shown the spine first, the steps, the reliance, the hinge and the signals, and no Lean
    sent = cp.asked("head")[0]
    assert set(sent) == {"fabulam", "name", "components", "crossing", "yields", "steps", "reliances", "hinges",
                         "signals"}
    order = [sent["crossing"].index(x) for x in (st, "C:lemma/Balance.saving_le", "C:lemma/Balance.cost_le")]
    assert order == sorted(order) and "role-there: spine" in sent["crossing"]
    assert "how-many-rounds" in sent["hinges"] and "div_le_iff" in sent["reliances"]
    assert "the proof chooses the number of rounds n" in sent["signals"]
    assert "nlinarith [" not in "".join(sent.values()) and ":= by" not in "".join(sent.values())
    # what the prompt adds to any request of the build, the head's fold with its asks too, is within the room kept
    from enough import fabulam_prompts as FP
    from enough.thym.moves import proof as P
    from enough.thym.values import Value
    for key, ins in cp.sent:
        if ins:
            vals = {k: Value("string", v) for k, v in ins.items()}
            assert FP.user_chars(vals) <= P.request_chars(vals), key
    # a head's stage may name a copied step, and a close stage says its job
    assert it["C:part/adding-the-ceilings"]["steps"] == ["C:step/adding-the-two"]
    assert it["C:part/adding-the-ceilings"]["job"].startswith("It puts the two ceilings together")
    assert J.archive_state(proj, proj / "Balance")["state"] == "complete"


def test_one_hinge_keeps_one_id_when_a_heads_fold_writes_again_a_hinge_it_was_given(balance_archive):
    """The head holds the hinge its target part gave it. A fold that writes that hinge again, under another name
    but with the same `of` and `quantity`, has revised it: the hinge keeps the held id and its `told-in`, and the
    head holds one hinge, not two. The request says so above the held hinges."""
    from enough import fabulam_prompts as FP
    from enough.thym.moves import proof as P
    from enough.thym.values import read_value
    _proj, _cp, head_path, head, _part = balance_archive
    held = next(n for n in head["nodes"] if n["id"] == "P:hinge/how-many-rounds")
    ctx = SimpleNamespace(engines={}, now=NOW, coprocessor=None)
    req = P.fold_head(ctx, Value("folder", {}), **{"with": read_value(head_path, "fabula")})
    user = FP.head_messages({}, req.inputs)[-1]["content"]
    assert FP.HELD_HINGES in user and "Do not write one of them a second time" in FP.HELD_HINGES
    assert "part-hinges" not in req.inputs or not req.inputs["part-hinges"]    # the part's one hinge is held
    stages = mc.yaml_load(mc.yaml_load((REC / "balance" / "stages.1.cosm").read_text(encoding="utf-8"))["output"])
    answer = mc.yaml_load(mc.yaml_load((REC / "balance" / "head.1.cosm").read_text(encoding="utf-8"))["output"])
    again = {**stages["hinges"][0], "slug": "the-count-of-rounds", "name": "The count of rounds",
             "where": list(held["where"]),
             "meets": "At n equal to the root of x the two parts are equal."}
    answer["hinges"] = [again]
    out = req.parse(mc.dump(answer))
    hinges = [n for n in out.payload["nodes"] if n["id"].startswith("P:hinge/")]
    assert [h["id"] for h in hinges] == ["P:hinge/how-many-rounds"]
    assert hinges[0]["name"] == "The count of rounds" and hinges[0]["meets"] == again["meets"]
    assert hinges[0]["told-in"] == held["told-in"]
    assert out.origin["fold"]["revised"] == ["P:hinge/how-many-rounds"]
    assert "the-count-of-rounds" not in mc.dump(out.payload)
    # a hinge on another quantity is the head's own, beside the held one
    answer["hinges"] = [{**again, "quantity": "the size of each round"}]
    out = req.parse(mc.dump(answer))
    assert sorted(n["id"] for n in out.payload["nodes"] if n["id"].startswith("P:hinge/")) == [
        "P:hinge/how-many-rounds", "P:hinge/the-count-of-rounds"]
    assert out.origin["fold"]["revised"] == []


def test_a_parts_hinge_reaches_the_heads_fold_as_a_signal_and_is_no_item_of_the_head(balance_archive):
    """Every part's hinge is written on its component by rule, in one line, and a head's fold is shown the ones
    the head does not hold as "a part's hinge, seen from one file". Which hinge is copied up does not change."""
    from enough import fabulam_prompts as FP
    from enough.thym.moves import proof as P
    _proj, _cp, head_path, head, _part = balance_archive
    comp = next(n for n in head["nodes"] if n["type"] == "component")
    assert [h["id"] for h in comp["hinges"]] == ["P:hinge/how-many-rounds"]
    assert comp["hinges"][0]["quantity"] == "the number of rounds n" and comp["hinges"][0]["says"].endswith(".")
    assert FAB.lint(head_path).errors == []
    # a head whose rule did not copy the hinge up (a part that holds no target) is shown it as a signal
    doc = {**head, "nodes": [n for n in head["nodes"] if n["id"] != "P:hinge/how-many-rounds"]}
    req = P.fold_head(SimpleNamespace(engines={}, now=NOW, coprocessor=None), Value("folder", {}),
                      **{"with": Value("fabula", doc)})
    shown = mc.yaml_load(str(req.inputs["part-hinges"].text() if isinstance(req.inputs["part-hinges"], Value)
                             else req.inputs["part-hinges"]))
    assert shown == [{"part": comp["name"], **comp["hinges"][0]}]
    user = FP.head_messages({}, req.inputs)[-1]["content"]
    assert FP.PART_HINGES in user and "cannot be cited" in FP.PART_HINGES and FP.HELD_HINGES not in user


def test_a_by_rule_summary_carries_no_long_run_of_the_files_opening_comment():
    """Thym 7.3, `nothing-carried`: no field but `lean` holds more than 80 code points of the file's own text. The
    survey's summary of a file keeps the opening comment's whole sentences within that, or the rule's own words."""
    from enough.thym.moves import proof as P
    short = "Primes congruent to one."
    long = "Set-up for this proof: records of the data and parameters of this proof, names for its objects."
    assert P.CARRIED_CHARS == 80 and len(long) > 80
    assert P.doc_line({"doc": short}) == "Primes congruent to one"
    assert P.doc_line({"doc": long}) is None and P.doc_line({}) is None and P.doc_line(None) is None
    assert P.doc_line({"doc": f"{short} {long}"}) == "Primes congruent to one"


def test_a_part_copied_again_replaces_its_own_copies_and_changes_nothing_else(balance_archive):
    _proj, _cp, head_path, head, part_path = balance_archive
    before = head_path.read_bytes()
    up = HD.copy_upward(head_path, part_path)
    assert head_path.read_bytes() == before                 # found again by told-in: the same copies, no byte moved
    assert sorted(up["proof"]) == ["C:lemma/Balance.cost_le", "C:lemma/Balance.saving_le",
                                   "C:reliance/dividing-by-a-positive-number", "C:step/adding-the-two",
                                   "C:step/the-product", "P:claim/the-cost-is-at-most-the-root",
                                   "P:hinge/how-many-rounds"]
    assert (HD.HEAD_SPINE_FROM, HD.HEAD_SPINE) == ("target", 40)
    # a part that no longer calls a lemma spine takes its copy back, with the step inside it and the hinge on it
    doc = load(part_path)
    for n in doc["nodes"]:
        if n["id"] == "C:lemma/Balance.cost_le":
            n["role"] = "support"
            n.pop("why")
    part_path.write_text(mc.dump(doc), encoding="utf-8")
    up = HD.copy_upward(head_path, part_path)
    it = items_of(load(head_path))
    assert "C:lemma/Balance.cost_le" not in it and "P:hinge/how-many-rounds" not in it
    assert it["C:statement/Balance.err_le"]["uses"] == ["C:lemma/Balance.saving_le"]
    assert it["P:claim/the-cost-is-at-most-the-root"]["by"] == [
        next(n["id"] for n in head["nodes"] if n["type"] == "component")]      # the part, where it is told


def test_a_heads_fold_is_shown_the_spine_before_what_carries_most():
    from enough.thym.moves import proof as P

    def decl(kind: str, name: str, carries: int, **more) -> dict:
        return {"id": f"C:{kind}/{name}", "type": kind, "lean": name, "reached": "yes", "depth": 1,
                "carries": carries, "span": {"file": "X.lean", "lines": "1-2"}, **more}
    items = [decl("lemma", f"book{k}", 100 - k) for k in range(60)]
    items += [decl("lemma", "size_estimate", 0, **{"role-there": "spine", "depth": 3, "uses": ["C:definition/Data"]}),
              decl("lemma", "star", 2, **{"role-there": "spine", "depth": 1}),
              decl("definition", "Data", 1), decl("statement", "target", 9, depth=0)]
    first, rest = P.head_shown(items)
    assert [it["lean"] for it in first] == ["target", "star", "size_estimate", "Data"]
    assert len(rest) == 60 and [it["lean"] for it in rest[:2]] == ["book0", "book1"]     # every one, no count
    assert "the steps" in P.HEAD_CUTS and P.HEAD_CUTS[-2].startswith("the later sentences")
    assert P.HEAD_CUTS[-1].endswith("the spine lemmas themselves kept")     # the last: a head given many spines


def test_a_heads_fold_breaks_a_tie_of_carries_by_what_the_spine_and_the_statements_reach():
    """Most crossing items of a real head carry nothing. Among equals the one fewer steps of `uses` from a
    statement or a spine lemma comes first, then the lesser depth, then the head's own order; one that none of
    them reaches comes last. So what the argument leans on is not lost to an earlier file's bookkeeping."""
    from enough.thym.moves import proof as P

    def decl(kind: str, name: str, carries: int = 0, depth: int = 5, **more) -> dict:
        return {"id": f"C:{kind}/{name}", "type": kind, "lean": name, "reached": "yes", "depth": depth,
                "carries": carries, "span": {"file": "X.lean", "lines": "1-2"}, **more}
    items = [decl("definition", f"early{k}") for k in range(50)]
    items += [decl("lemma", "shallow", depth=2), decl("lemma", "carrier", 4),
              decl("definition", "level", uses=["C:definition/window"]), decl("definition", "window"),
              decl("lemma", "middle", uses=["C:definition/level"]),
              decl("lemma", "star", **{"role-there": "spine", "depth": 1, "uses": ["C:lemma/middle"]}),
              decl("statement", "target", 9, depth=0, uses=["C:lemma/star"])]
    first, rest = P.head_shown(items)
    assert [it["lean"] for it in first] == ["target", "star", "middle"]
    assert [it["lean"] for it in rest[:4]] == ["carrier", "level", "window", "shallow"]
    assert [it["lean"] for it in rest[4:]] == [f"early{k}" for k in range(50)]


def test_a_heads_fold_shows_every_crossing_item_that_fits_and_leaves_out_from_the_end(tmp_path: Path):
    """No count holds a head's crossing items. The fold's request shows them all while it fits in one request;
    past that it leaves out from the last shown, as few as it takes, and never the spine."""
    from enough.thym.moves import proof as P

    def head(n: int) -> Value:
        says = "It bounds the loss at one level by the budget of that level. " * 4
        nodes = [{"id": "C:component/A", "type": "component", "name": "A", "file": "A.lean",
                  "counts": {"reached": 3}, "does": "It holds the bounds.", "offers": []},
                 {"id": "C:statement/target", "type": "statement", "lean": "target", "reached": "yes", "depth": 0,
                  "carries": n, "says": "The target holds.", "span": {"file": "A.lean", "lines": "1-2"}}]
        nodes += [{"id": f"C:lemma/l{k}", "type": "lemma", "lean": f"l{k}", "reached": "yes", "depth": 2,
                   "carries": n - k, "says": says, "span": {"file": "A.lean", "lines": "3-4"}} for k in range(n)]
        return Value("fabula", {"oes": "macrocosm", "flavour": "fabulam", "id": "fabula/h", "name": "h",
                                "parts": ["fabula/h--A"], "source": {"kind": "folder"}, "nodes": nodes})

    def shown(n: int) -> list[str]:
        req = P.fold_head(SimpleNamespace(engines={}, now=None, coprocessor=None), Value("folder", {}), **{"with": head(n)})
        assert P.request_chars(req.inputs) <= P.REQUEST_CHARS
        rows = mc.yaml_load(req.inputs["crossing"].text() if isinstance(req.inputs["crossing"], Value)
                            else str(req.inputs["crossing"]))
        return [r["lean"] for r in rows]

    few = shown(60)
    assert few == ["target"] + [f"l{k}" for k in range(60)]                 # more than the old count of forty
    many = shown(400)
    assert many[0] == "target" and 60 < len(many) < 401
    assert many[1:] == [f"l{k}" for k in range(len(many) - 1)]              # left out from the end only


def test_a_head_given_many_spine_lemmas_still_folds_in_one_request():
    """Under `HEAD_SPINE_FROM = "reached"` every reached part gives its spine, and the spine with all it names can
    pass one request by itself. The fold's last cut leaves out what the spine names and keeps every spine lemma
    and every statement."""
    from enough.thym.moves import proof as P
    says = "It bounds the loss at one level by the budget of that level, for every level of the chain. " * 5
    nodes = [{"id": "C:component/A", "type": "component", "name": "A", "file": "A.lean",
              "counts": {"reached": 3}, "does": "It holds the bounds.", "offers": []},
             {"id": "C:statement/target", "type": "statement", "lean": "target", "reached": "yes", "depth": 0,
              "carries": 9, "says": "The target holds.", "span": {"file": "A.lean", "lines": "1-2"}}]
    for k in range(60):
        nodes.append({"id": f"C:lemma/s{k}", "type": "lemma", "lean": f"s{k}", "reached": "yes", "depth": 2,
                      "carries": 0, "says": says, "role-there": "spine", "why-there": "It carries the bound.",
                      "uses": [f"C:definition/d{k}", f"C:definition/e{k}"], "span": {"file": "A.lean", "lines": "3-4"}})
        for x in "de":
            nodes.append({"id": f"C:definition/{x}{k}", "type": "definition", "lean": f"{x}{k}", "reached": "yes",
                          "depth": 3, "carries": 0, "says": says, "span": {"file": "A.lean", "lines": "5-6"}})
    head = Value("fabula", {"oes": "macrocosm", "flavour": "fabulam", "id": "fabula/h", "name": "h",
                            "parts": ["fabula/h--A"], "source": {"kind": "folder"}, "nodes": nodes})
    req = P.fold_head(SimpleNamespace(engines={}, now=None, coprocessor=None), Value("folder", {}), **{"with": head})
    assert P.request_chars(req.inputs) <= P.REQUEST_CHARS
    rows = mc.yaml_load(req.inputs["crossing"].text() if isinstance(req.inputs["crossing"], Value)
                        else str(req.inputs["crossing"]))
    assert [r["lean"] for r in rows] == ["target"] + [f"s{k}" for k in range(60)]


def test_which_parts_give_their_spine_is_one_constant(monkeypatch):

    """`HEAD_SPINE_FROM = "target"`: a part with no final theorem gives the head no spine. `"reached"`: every reached
    part does, at most `HEAD_SPINE` lemmas in all."""
    def lemma(name: str, carries: int) -> dict:
        return {"id": f"C:lemma/{name}", "type": "lemma", "lean": name, "form": "lemma", "reached": "yes",
                "depth": 2, "carries": carries, "role": "spine", "why": "Without it the bound has no size.",
                "says": f"{name} holds.", "digest": name, "span": {"file": "Size.lean", "lines": "3-9"}}
    crossing = {"id": "C:definition/Data", "type": "definition", "lean": "Data", "reached": "yes",
                "span": {"file": "Size.lean", "lines": "1-2"}}
    comp = {"id": "C:component/Size", "file": "Lib/Size.lean", "offers": ["C:definition/Data"]}
    pdoc = {"id": "fabula/x--Size", "nodes": [dict(crossing), lemma("size_le", 3), lemma("loss_le", 5),
                                              {"id": "C:step/s", "type": "step", "name": "S", "summary": "S.",
                                               "stance": "opinion", "inside": "C:lemma/loss_le", "says": "It adds.",
                                               "span": {"file": "Size.lean", "lines": "4-5"}, "confidence": "high"}]}

    def copied() -> list[dict]:
        doc = {"nodes": [{"id": "C:component/Size", "type": "component", "files": ["C:file/f"],
                          "offers": ["C:definition/Data"]}, {"id": "C:file/f", "type": "file", "path": "Lib/Size.lean"},
                         dict(crossing)]}
        ids = HD._copy_proof(doc, pdoc, comp, "oes:fabula/x--Size")
        assert ids == [n["id"] for n in doc["nodes"][3:]]
        return doc["nodes"][3:]
    assert copied() == []                                   # the part holds no target
    monkeypatch.setattr(HD, "HEAD_SPINE_FROM", "reached")
    got = copied()
    assert [n["id"] for n in got] == ["C:lemma/loss_le", "C:lemma/size_le", "C:step/s"]          # by carries
    assert got[0]["role-there"] == "spine" and got[0]["span"] == {"file": "Lib/Size.lean", "lines": "3-9"}
    assert got[0]["told-in"] == "oes:fabula/x--Size/C/lemma/loss_le" and got[2]["inside"] == "C:lemma/loss_le"
    monkeypatch.setattr(HD, "HEAD_SPINE", 1)
    assert [n["id"] for n in copied()] == ["C:lemma/loss_le", "C:step/s"]
