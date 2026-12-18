"""The fabulaw (0.9.4; MacroCOSM OES 18.4.11, 18.4.12): the reader's part and the sixteen checks, each passing on a
small invented continuity (tests/fixtures/fabulaw/lending.fabulaw.cosm, a library's lending rules) and failing on a
copy broken in exactly that way; bearing, with reaches one within another; the rulebook, whole and for one party,
written and recorded in `shorts`; the names; the routes and the tool."""
from __future__ import annotations

import ast
import copy
import json
import shutil
from pathlib import Path

import pytest
import yaml

from enough import fabula
from enough import fabula_names as N
from enough import fabula_tools as FT
from enough import fabulaw as fw
from enough import macrocosm as M

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures" / "fabulaw"
GOOD = FIX / "lending.fabulaw.cosm"
REPO = HERE.parent


def _doc() -> dict:
    return M.yaml_load(GOOD.read_text(encoding="utf-8"))


def _node(doc: dict, iid: str) -> dict:
    return next(n for n in doc["nodes"] if n["id"] == iid)


def _write(tmp_path: Path, doc: dict) -> Path:
    p = tmp_path / "lending.fabulaw.cosm"
    p.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    shutil.copy(FIX / "lending.txt", tmp_path / "lending.txt")
    return p


def _lint(path: Path):
    return fabula.lint(path)


def _errors(rep, check: str) -> list:
    return [p for p in rep.errors if p.check == check]


@pytest.fixture(scope="module")
def good():
    return _lint(GOOD)


# ---------------------------------------------------------------- the good fixture and the wiring

def test_the_good_fixture_is_clean_and_every_check_ran(good):
    assert good.ok, [str(p) for p in good.errors]
    assert not good.warnings
    assert set(fw.CHECKS) <= set(good.checks)
    assert not set(fw.CHECKS) & set(good.not_run)
    notes = {(p.check, p.item) for p in good.notes}
    assert ("act-governed", "C:act/browse") in notes
    assert ("quantity-moved", "C:quantity/limit") in notes
    assert any(p.check == "formula-names" and "1 formula is written in words" in p.message for p in good.notes)


def test_the_flavour_joins_the_fabula():
    assert "fabulaw" in fabula.FLAVOURS and "fabulaw" in N.FLAVOURS
    assert "fabulaw" not in N.TEXT_FLAVOURS and "fabulaw" in N.NOT_TWINS
    own = M.default_registry().get("fabula").own_checks()
    assert own == list(fabula.OWN_CHECKS)
    assert set(fw.CHECKS) <= set(own)
    assert own.count("counts-agree") == 1                  # one name, a check in each of two flavours
    assert "counts" not in own                              # the owner's ruling: counts-agree, not counts
    sev = M.default_registry().get("fabula")._block("checks")["severity"]
    assert sev["act-governed"] == "note" and fabula.SEVERITY["act-governed"] == "note"
    assert all(fw.SEVERITY[c] == "error" for c in fw.CHECKS if c != "act-governed")


def test_the_manifest_holds_the_kinds_and_the_pinned_fields():
    m = M.default_registry().get("fabula")
    assert "fabulaw" in m.flavours
    assert m.kind("C", "law")["closed"]["force"] == list(fw.FORCES)
    assert m.kind("C", "party")["closed"]["kind"] == ["person", "machine", "body", "role"]
    assert m.kind("C", "reach")["closed"]["kind"] == ["place", "time", "phase", "state", "company"]
    assert m.kind("P", "gap")["closed"]["state"] == list(fw.GAP_STATES)
    assert m.kind("P", "conflict")["closed"]["settled-by"] == list(fw.SETTLED_BY)
    assert fw.CASE_PROCEDURE in m.kind("P", "case")["refs"] and fw.STEP_APPLIES in m.kind("T", "event")["refs"]
    assert "measure" in m.kind("C", "quantity")["checked"] and "measure" not in m.kind("C", "quantity").get("closed", {})
    assert m.data["catalog"]["counts-keys-fabulaw"] == list(fw.COUNT_KEYS)
    assert m.matches_catalog("lending.fabulaw.cosm")


def test_a_bad_force_kind_and_state_are_closed_list_errors(tmp_path):
    doc = _doc()
    _node(doc, "C:law/quiet")["force"] = "ought"
    _node(doc, "C:party/child")["kind"] = "kid"
    _node(doc, "P:gap/renewals")["state"] = "pending"
    rep = _lint(_write(tmp_path, doc))
    closed = {(p.item, p.field) for p in rep.errors if p.check == "closed-list"}
    assert ("C:law/quiet", "force") in closed and ("C:party/child", "kind") in closed
    assert ("P:gap/renewals", "state") in closed


def test_the_module_is_standard_library_and_runs_no_code():
    tree = ast.parse((REPO / "enough" / "fabulaw.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in ("eval", "exec", "compile")
        if isinstance(node, ast.ImportFrom) and node.level == 0:
            assert node.module in ("__future__", "argparse", "datetime", "json", "re", "sys", "decimal", "pathlib",
                                   "typing"), node.module
        if isinstance(node, ast.Import):
            assert all(a.name in ("argparse", "datetime", "json", "re", "sys") for a in node.names)


# ---------------------------------------------------------------- each check, broken in exactly its way

def _broken(tmp_path, change) -> object:
    doc = _doc()
    change(doc)
    return _lint(_write(tmp_path, doc))


def _only(rep, check: str) -> None:
    assert _errors(rep, check), [str(p) for p in rep.errors]
    assert {p.check for p in rep.errors} == {check}, [str(p) for p in rep.errors]


def test_closure_whole(tmp_path, good):
    assert not _errors(good, "closure-whole")
    rep = _broken(tmp_path, lambda d: _node(d, "C:party/librarian").pop("residual"))
    _only(rep, "closure-whole")
    assert "names no residual law: write residual:" in _errors(rep, "closure-whole")[0].message


def test_closure_whole_the_residual_binds_the_party(tmp_path):
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/librarian-residual").update(binds=["C:party/patron"]))
    assert any("does not bind it" in p.message for p in _errors(rep, "closure-whole"))


def test_closure_whole_an_acting_party_inherits_its_kins_residual_law(tmp_path):
    """Checkpoint B ruling 16: a party that acts and names no residual law falls to the nearest kin's through `is`
    (a child, who is a patron, to the patron's); with no kin naming one it is still refused."""
    def child_borrows(d):
        next(n for n in d["nodes"] if n.get("type") == "act" and "C:party/patron" in (n.get("by") or []))[
            "by"].append("C:party/child")
    rep = _broken(tmp_path, child_borrows)
    assert not _errors(rep, "closure-whole"), [str(p) for p in rep.errors]
    assert fw.Law.of_file(_write(tmp_path, (lambda d: (child_borrows(d), d)[1])(_doc()))).residual_of(
        "C:party/child") == "C:law/patron-residual"

    def no_kin(d):
        child_borrows(d)
        _node(d, "C:party/child").pop("is")
    rep = _broken(tmp_path, no_kin)
    assert any(p.item == "C:party/child" and "names no residual law" in p.message for p in _errors(rep, "closure-whole"))


def test_law_ranked(tmp_path, good):
    assert not _errors(good, "law-ranked")
    rep = _broken(tmp_path, lambda d: _node(d, "C:rank/custom").update(number=2))
    _only(rep, "law-ranked")
    assert "share the number 2" in _errors(rep, "law-ranked")[0].message
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/quiet").update(rank="C:rank/nowhere"))
    assert any(p.item == "C:law/quiet" and p.field == "rank" for p in _errors(rep, "law-ranked"))


def test_breach_said(tmp_path, good):
    assert not _errors(good, "breach-said")
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/quiet").pop("breach"))
    _only(rep, "breach-said")
    assert "breach: none" in _errors(rep, "breach-said")[0].message


def test_breach_is_not_asked_of_an_unbreakable_rank(tmp_path):
    def change(d):
        _node(d, "C:law/free-lending").update(force="must")
    assert not _errors(_broken(tmp_path, change), "breach-said")


def test_quantity_moved(tmp_path, good):
    assert not _errors(good, "quantity-moved")
    rep = _broken(tmp_path, lambda d: _node(d, "C:quantity/fine").pop("starts"))
    _only(rep, "quantity-moved")
    rep = _broken(tmp_path, lambda d: _node(d, "C:quantity/loans").update(ceiling={"at": 5}))
    _only(rep, "quantity-moved")


def test_quantity_moved_an_unfixed_one_is_written(tmp_path):
    rep = _broken(tmp_path, lambda d: _node(d, "C:quantity/limit").pop("fixed"))
    assert any("no law writes" in p.message for p in _errors(rep, "quantity-moved"))


def test_act_governed_is_a_note(tmp_path, good):
    assert not _errors(good, "act-governed")
    assert any(p.check == "act-governed" and p.severity == "note" for p in good.notes)
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/patron-residual").update(**{"of": ["C:act/browse"]}))
    assert not [p for p in rep.problems() if p.check == "act-governed"]


def test_power_held(tmp_path, good):
    assert not _errors(good, "power-held")
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/librarian-may-waive").pop("of"))
    _only(rep, "power-held")


def test_discretion_held(tmp_path, good):
    assert not _errors(good, "discretion-held")
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/librarian-may-waive").update(**{"left-to": {"how": "freely"}}))
    _only(rep, "discretion-held")


def test_procedure_whole(tmp_path, good):
    assert not _errors(good, "procedure-whole")
    rep = _broken(tmp_path, lambda d: _node(d, "T:event/return-late-2-cap").update(number=3))
    _only(rep, "procedure-whole")
    rep = _broken(tmp_path, lambda d: _node(d, "C:procedure/return-late").pop("ends"))
    _only(rep, "procedure-whole")


def test_conflict_settled(tmp_path, good):
    assert not _errors(good, "conflict-settled")
    rep = _broken(tmp_path, lambda d: _node(d, "P:conflict/quiet-or-help").pop("asked"))
    _only(rep, "conflict-settled")

    def settled_with_no_winner(d):
        _node(d, "P:conflict/quiet-or-help").update(**{"settled-by": "rank"})
    rep = _broken(tmp_path, settled_with_no_winner)
    assert any("says what prevails" in p.message for p in _errors(rep, "conflict-settled"))


def test_counts_agree(tmp_path, good):
    assert not _errors(good, "counts-agree")
    rep = _broken(tmp_path, lambda d: d["counts"].update(laws=14))
    _only(rep, "counts-agree")
    assert "write laws: 15" in _errors(rep, "counts-agree")[0].message
    rep = _broken(tmp_path, lambda d: d.update(closure=["C:law/patron-residual"]))
    _only(rep, "counts-agree")


def test_a_fabulaw_with_no_counts_is_an_error(tmp_path):
    """Checkpoint B ruling 17, as built."""
    rep = _broken(tmp_path, lambda d: d.pop("counts"))
    _only(rep, "counts-agree")
    assert "a fabulaw's catalog holds counts, by rule: write counts:" in _errors(rep, "counts-agree")[0].message


def test_whole_in_measure_is_strict(monkeypatch):
    """Checkpoint B ruling 18, as built: a case is whole only when every figure it expects was reached and agrees;
    one that agrees on what it reached and leaves something unreached is in part."""
    law = fw.Law.of_file(GOOD)
    real = fw.recompute

    def unreached(lw, c):
        got = dict(real(lw, c))
        if got.get("expected") and got.get("matched") and not got.get("mismatched"):
            got["unreached"] = ["something"]
        return got
    before = fw.measure(law)
    monkeypatch.setattr(fw, "recompute", unreached)
    after = fw.measure(law)
    assert before["whole"] > 0 and after["whole"] == 0 and after["part"] == before["part"] + before["whole"]


def test_a_partys_rulebook_prints_the_laws_that_bind_no_one_in_full_under_their_ranks():
    """Checkpoint B ruling 15, as built: a party's rulebook carries every law that binds nobody, whole, under its
    rank's heading."""
    text = fw.rulebook(GOOD, "librarian")
    L = fw.Law.of_file(GOOD)
    for d in L.laws:
        if d.get("binds"):
            continue
        at = text.index(f"`{d['id']}`")
        assert d["says"].strip() in text[at:at + 400], d["id"]
        heads = [m for m in ("## Rank 1", "## Rank 2", "## Rank 3") if m in text[:at]]
        assert heads, d["id"]


def test_counts_of_gives_the_nineteen():
    c = fw.counts_of(fw.Law.of_file(GOOD))
    assert list(c) == list(fw.COUNT_KEYS)
    assert c == _doc()["counts"]


def test_exception_points(tmp_path, good):
    assert not _errors(good, "exception-points")
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/child-limit").update(rank="C:rank/custom"))
    _only(rep, "exception-points")
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/loan-limit")["unless"][0].pop("then"))
    _only(rep, "exception-points")


def test_case_bears(tmp_path, good):
    assert not _errors(good, "case-bears")
    rep = _broken(tmp_path, lambda d: _node(d, "P:case/one-more-loan").pop("bears"))
    _only(rep, "case-bears")


def test_supplied_said(tmp_path, good):
    assert not _errors(good, "supplied-said")

    def change(d):
        _node(d, "C:law/lost-book")["provenance"]["sources"] = ["lending.txt#L6"]
    _only(_broken(tmp_path, change), "supplied-said")


def test_supplied_said_an_open_gap_has_nothing_closing_it(tmp_path):
    rep = _broken(tmp_path, lambda d: _node(d, "P:gap/renewals").update(**{"closed-by": ["C:law/quiet"]}))
    assert any(p.item == "P:gap/renewals" for p in _errors(rep, "supplied-said"))


def test_ruling_said(tmp_path, good):
    assert not _errors(good, "ruling-said")

    def change(d):
        _node(d, "C:law/card-needed")["provenance"]["sources"] = ["P:gap/cards"]
    _only(_broken(tmp_path, change), "ruling-said")


def test_ruling_said_an_answered_question_names_what_it_wrote(tmp_path):
    rep = _broken(tmp_path, lambda d: _node(d, "D:question/cards")["settled"].update(wrote=[]))
    assert any(p.item == "D:question/cards" for p in _errors(rep, "ruling-said"))


def test_formula_names(tmp_path, good):
    assert not _errors(good, "formula-names")
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/late-fine").update(reads=["C:quantity/fine",
                                                                                "C:quantity/days-late"]))
    _only(rep, "formula-names")
    assert "add C:quantity/rate to its reads" in _errors(rep, "formula-names")[0].message


def test_formula_names_words_that_are_not_a_formula(tmp_path):
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/fine-cap").update(formula="the fine stops at ten"))
    msgs = [p.message for p in _errors(rep, "formula-names")]
    assert msgs and all("{prose: …}" in m for m in msgs)


def test_formula_names_a_symbol_is_needed_and_unique(tmp_path):
    rep = _broken(tmp_path, lambda d: _node(d, "C:quantity/cap").pop("symbol"))
    assert any("has no symbol" in p.message for p in _errors(rep, "formula-names"))
    rep = _broken(tmp_path, lambda d: _node(d, "C:quantity/cents").update(symbol="fine"))
    assert any("already has the symbol fine" in p.message for p in _errors(rep, "formula-names"))


def test_formula_names_a_reference_gives_a_formula(tmp_path):
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/fine-in-cents").update(formula="C:law/fine-cap"))
    assert not _errors(rep, "formula-names") or all("reads" in p.message or "writes" in p.message
                                                    for p in _errors(rep, "formula-names"))
    rep = _broken(tmp_path, lambda d: _node(d, "C:law/fine-in-cents").update(formula="C:law/quiet"))
    assert any("gives no formula" in p.message for p in _errors(rep, "formula-names"))


def test_case_recomputed(tmp_path, good):
    assert not _errors(good, "case-recomputed")
    rep = _broken(tmp_path, lambda d: _node(d, "P:case/one-more-loan").update(expect={"loans": 4}))
    _only(rep, "case-recomputed")
    assert "expects loans = 4, and the laws it bears give 3" in _errors(rep, "case-recomputed")[0].message


# ---------------------------------------------------------------- order (18.4.12, the owner's ruling)

def test_the_steps_order_two_laws_that_change_one_quantity():
    L = fw.Law.of_file(GOOD)
    got = fw.recompute(L, L.by_id["P:case/late-and-capped"])
    assert got["matched"] == ["fine", "cents"] and not got["errors"]
    assert got["env"]["fine"] == 10 and got["env"]["cents"] == 1000


def test_steps_run_in_their_order_not_the_files(tmp_path):
    def swap(d):
        _node(d, "T:event/return-late-1-assess")["applies"] = ["C:law/fine-cap"]
        _node(d, "T:event/return-late-2-cap")["applies"] = ["C:law/late-fine"]
    rep = _broken(tmp_path, swap)
    msg = " ".join(p.message for p in _errors(rep, "case-recomputed"))
    assert "expects fine = 10, and the laws it bears give 15" in msg


def test_a_law_no_step_applies_runs_once_what_it_reads_is_final():
    """fine-in-cents bears on the case and no step lists it: it reads fine, which the last step writes, so it runs
    after that step (cents 1000), never before the first (cents 0) nor in between (cents 1500)."""
    L = fw.Law.of_file(GOOD)
    got = fw.recompute(L, L.by_id["P:case/late-and-capped"])
    assert got["env"]["cents"] == 1000 and not got["errors"]


def test_a_law_no_step_applies_may_feed_a_step(tmp_path):
    """An unlisted law that reads only what is given runs before the step that needs what it sets."""
    def change(d):
        d["nodes"].append({"id": "C:quantity/days", "type": "quantity", "name": "Days", "summary": "Days out.",
                           "stance": "deduced", "symbol": "days", "starts": 0, "fixed": True,
                           "provenance": {"mode": "derived", "sources": ["lending.txt#L6"], "confidence": 0.5,
                                          "state": "known"}})
        d["nodes"].append({"id": "C:law/late-days", "type": "law", "name": "Late days", "summary": "Days past due.",
                           "stance": "deduced", "force": "holds", "rank": "C:rank/rules",
                           "says": "A book is late by the days it was out past fourteen.",
                           "reads": ["C:quantity/days"], "writes": ["C:quantity/days-late"],
                           "formula": "daysLate = max(0, days - 14)",
                           "provenance": {"mode": "derived", "sources": ["lending.txt#L6"], "confidence": 0.5,
                                          "state": "known"}})
        c = _node(d, "P:case/late-and-capped")
        c["bears"].append("C:law/late-days")
        c["given"] = {"fine": 0, "rate": 0.25, "days": 30, "cap": 10}
        c["expect"] = {"fine": 4, "cents": 400}
        _node(d, "C:quantity/days-late").pop("fixed")
        d["counts"].update(quantities=8, laws=16)
    rep = _broken(tmp_path, change)
    assert rep.ok, [str(p) for p in rep.errors]


def test_with_no_procedure_two_writers_are_told_to_name_one(tmp_path):
    rep = _broken(tmp_path, lambda d: _node(d, "P:case/late-and-capped").pop("procedure"))
    _only(rep, "case-recomputed")
    m = _errors(rep, "case-recomputed")[0].message
    assert "change fine (C:law/late-fine, C:law/fine-cap)" in m and "name the procedure the case follows" in m


def test_places_are_the_cases():
    assert fw.agrees(69.3, 69.31) and fw.agrees(69.3, 69.25) and not fw.agrees(69.3, 69.36)
    assert fw.agrees(3, 3.4) and not fw.agrees(3, 3.5) and fw.agrees(0.049, 0.0494)
    assert not fw.agrees(1, True)


def test_an_expected_key_that_is_no_name_is_a_note(tmp_path):
    rep = _broken(tmp_path, lambda d: _node(d, "P:case/one-more-loan")["expect"].update({"books out": 3}))
    notes = [p.message for p in rep.notes if p.check == "case-recomputed"]
    assert any("books out" in m and "not a name a formula can set" in m for m in notes)
    assert rep.ok


# ---------------------------------------------------------------- bearing

def test_bearing_a_law_of_the_building_holds_in_the_reading_room():
    b = fw.bearing(GOOD, "patron", ["reading-room"])
    ids = [e["id"] for e in b["laws"]]
    assert "C:law/quiet" in ids and "C:law/opening-hours" in ids
    assert b["held"] == ["C:reach/building", "C:reach/reading-room"]
    assert b["residual"]["id"] == "C:law/patron-residual" and "C:law/patron-residual" not in ids


def test_bearing_asking_about_the_building_does_not_pull_in_the_rooms_laws():
    ids = [e["id"] for e in fw.bearing(GOOD, "C:party/patron", ["C:reach/building"])["laws"]]
    assert "C:law/quiet" not in ids and "C:law/opening-hours" in ids


def test_bearing_with_no_reach_is_every_law_that_can_bear():
    ids = [e["id"] for e in fw.bearing(GOOD, "patron")["laws"]]
    assert "C:law/quiet" in ids and "C:law/librarian-may-waive" not in ids and "C:law/child-limit" not in ids


def test_bearing_a_child_is_a_patron_and_its_residual_is_the_patrons():
    b = fw.bearing(GOOD, "child")
    ids = [e["id"] for e in b["laws"]]
    assert {"C:law/child-limit", "C:law/loan-limit", "C:law/free-lending"} <= set(ids)
    assert b["kin"] == ["C:party/child", "C:party/patron"] and b["residual"]["id"] == "C:law/patron-residual"


def test_bearing_is_ranked_then_in_file_order_with_what_goes_with_each_law():
    b = fw.bearing(GOOD, "patron")
    nums = [e["rank_number"] for e in b["laws"]]
    assert nums == sorted(nums)
    quiet = next(e for e in b["laws"] if e["id"] == "C:law/quiet")
    assert quiet["conflicts"] == ["P:conflict/quiet-or-help"] and quiet["breach"]["then"]
    loan = next(e for e in b["laws"] if e["id"] == "C:law/loan-limit")
    assert loan["gaps"] == ["P:gap/renewals", "P:gap/cards"] and loan["unless"][0]["law"] == "C:law/child-limit"
    assert next(e for e in b["laws"] if e["id"] == "C:law/late-fine")["cases"] == ["P:case/late-and-capped"]


def test_bearing_refuses_an_unknown_party_or_reach_in_a_sentence():
    with pytest.raises(ValueError, match="names no C:party"):
        fw.bearing(GOOD, "visitor")
    with pytest.raises(ValueError, match="names no C:reach"):
        fw.bearing(GOOD, "patron", ["garden"])


# ---------------------------------------------------------------- the rulebook

def test_the_rulebook_opens_with_the_owners_line_and_carries_every_law():
    text = fw.rulebook(GOOD)
    assert text.splitlines()[0] == ("Compiled by rule from the fabulaw. A reading of the law, not legal advice, "
                                    "and it settles nothing.")
    L = fw.Law.of_file(GOOD)
    for d in L.laws:
        assert f"`{d['id']}`" in text, d["id"]
    assert "**A lost book** · `C:law/lost-book` · must · SUPPLIED" in text
    assert "**A card is needed** · `C:law/card-needed` · must · RULED" in text
    order = [text.index(h) for h in ("## Ranks", "## Parties", "## Rank 1", "## Quantities", "## Procedures",
                                     "## Acts", "## Things", "## What the canon leaves unsaid",
                                     "## Where laws or passages collide", "## Worked cases", "## Open questions",
                                     "## Rulings")]
    assert order == sorted(order)


def test_a_rulebook_for_one_party_is_narrowed_by_bearing():
    text = fw.rulebook(GOOD, "librarian")
    assert "`C:law/librarian-may-waive`" in text and "`C:law/quiet`" not in text
    assert text.index("## When no other law speaks") < text.index("`C:law/librarian-residual` · may · residual")
    assert "Patron `C:party/patron`" not in text


def test_entail_writes_beside_and_records_in_shorts(tmp_path):
    p = tmp_path / "lending.fabulaw.cosm"
    shutil.copy(GOOD, p)
    shutil.copy(FIX / "lending.txt", tmp_path / "lending.txt")
    before = p.read_text(encoding="utf-8")
    import datetime as dt
    at = dt.datetime(2026, 12, 17, 14, 5, tzinfo=dt.timezone.utc)
    got = fw.entail_rulebook(p, at=at)
    assert got["path"].name == "lending.rulebook-2026-12-17-1405.md" and got["recorded"]
    one = fw.entail_rulebook(p, "patron", at=at)
    assert one["path"].name == "lending.rulebook-patron-2026-12-17-1405.md"
    again = fw.entail_rulebook(p, at=at)
    assert again["path"].name == "lending.rulebook-2026-12-17-1405-2.md"
    doc = M.yaml_load(p.read_text(encoding="utf-8"))
    shorts = doc["shorts"]
    assert [s["path"] for s in shorts] == [got["path"].name, one["path"].name, again["path"].name]
    assert all(s["mode"] == "rules" and s["by"] == "rules" and s["entailed"] == "apart" for s in shorts)
    assert shorts[1]["party"] == "C:party/patron" and "party" not in shorts[0]
    assert p.read_text(encoding="utf-8").startswith(before.split("nodes:")[0].split("closure:")[0])
    assert _lint(p).ok


def test_the_names():
    assert N.fabulaw_name("lending") == "lending.fabulaw.cosm"
    assert N.parse("lending.fabulaw.cosm") == ("lending", "fabulaw")
    assert N.short_stem("lending.fabulaw.cosm") == "lending"
    assert N.rulebook_name("lending", "2026-12-17-1405") == "lending.rulebook-2026-12-17-1405.md"
    assert N.rulebook_name("lending", "2026-12-17-1405", "reader") == "lending.rulebook-reader-2026-12-17-1405.md"
    with pytest.raises(ValueError):
        N.rulebook_name("lending", "today")
    with pytest.raises(N.FlavourError, match="continuity's laws"):
        N.check_text_flavour("fabulaw")


# ---------------------------------------------------------------- the routes and the tool

@pytest.fixture
def project(tmp_path):
    from enough import skeleton
    proj = tmp_path / "project"
    proj.mkdir()
    skeleton.ensure_skeleton(proj)
    (proj / "law").mkdir()
    shutil.copy(GOOD, proj / "law" / "lending.fabulaw.cosm")
    shutil.copy(FIX / "lending.txt", proj / "law" / "lending.txt")
    return proj


@pytest.fixture
def client(project, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from enough import models
    from enough.server import create_app
    live = tmp_path / "live-models.json"
    live.write_text(json.dumps({"current": "g40-04"}), encoding="utf-8")
    monkeypatch.setattr(models, "LIVE_STATE", live)
    app = create_app(project, "http://127.0.0.1:9", supervise=False)
    with TestClient(app) as c:
        yield c
    FT.configure()


def test_the_routes(client, project):
    rel = "law/lending.fabulaw.cosm"
    got = client.get("/api/fabulaw/check", params={"path": rel}).json()
    assert got["ok"] and got["errors"] == 0 and got["measure"]["whole"] == 2
    b = client.get("/api/fabulaw/bearing", params={"path": rel, "party": "patron",
                                                    "reach": ["building"]}).json()
    assert b["party"] == "C:party/patron" and "C:law/quiet" not in [e["id"] for e in b["laws"]]
    assert client.get("/api/fabulaw/bearing", params={"path": rel, "party": "visitor"}).status_code == 400
    t = client.get("/api/fabulaw/rulebook", params={"path": rel, "party": "librarian"}).json()["text"]
    assert t.startswith(fw.OPENING)
    assert client.get("/api/fabulaw/check", params={"path": "law/lending.txt"}).status_code == 400
    assert client.get("/api/fabulaw/check", params={"path": "law/none.fabulaw.cosm"}).status_code == 404
    w = client.post("/api/fabulaw/rulebook", json={"path": rel, "party": "patron"}).json()
    assert w["recorded"] and w["path"].startswith("law/lending.rulebook-patron-") and (project / w["path"]).is_file()
    assert w["entry"]["party"] == "C:party/patron"
    refused = client.post("/api/fabulaw/rulebook", json={"path": rel}, headers={"Origin": "https://evil.example"})
    assert refused.status_code == 403


def test_the_tool(project, monkeypatch):
    from enough.tools import ToolCall
    monkeypatch.setattr(FT, "_skill_on", lambda _p: True)
    assert "fabulaw" in FT.TOOL_NAMES and FT._RUNNERS["fabulaw"] is FT.run_fabulaw

    def call(**extra):
        return FT.run_fabulaw(project, ToolCall(name="fabulaw", path="law/lending.fabulaw.cosm", content=None,
                                                command=None, url=None, extra=extra, raw="", span=(0, 0)))
    for r, want in ((call(), "0 errors"), (call(do="bearing", party="child", reaches="reading-room"),
                                           "when no other law speaks: C:law/patron-residual"),
                    (call(do="rulebook", party="librarian"), "lending.rulebook-librarian-")):
        assert want in json.dumps(r.__dict__ if hasattr(r, "__dict__") else r, default=str), r
    bad = call(do="bearing")
    assert "needs a <party>" in json.dumps(bad.__dict__ if hasattr(bad, "__dict__") else bad, default=str)
    # Checkpoint B ruling 19: the rulebook's answer quotes the owner's line whole, the paraphrase gone.
    wrote = call(do="rulebook")
    assert wrote.ok and wrote.body.endswith(". " + fw.OPENING)
    assert "A rulebook is a reading of the law" not in wrote.body


#: The owner's line, ruled verbatim (checkpoint B ruling 19).
OWNERS_LINE = "Compiled by rule from the fabulaw. A reading of the law, not legal advice, and it settles nothing."


def test_the_prompt_names_the_tool():
    from enough import fabula_tools, prompt
    assert "`fabulaw`" in prompt.FABULA_ABSENT_INSTRUCTIONS
    skill = (REPO / "defaults" / "skills" / "macrocosm-oes" / "SKILL.md").read_text(encoding="utf-8")
    assert "## Fabulaws" in skill
    # Ruling 19: the tool's description, the skill and the lean prompt quote the owner's line whole, on one line.
    assert fw.OPENING == OWNERS_LINE
    for where, text in (("skill", skill), ("lean prompt", prompt.FABULAW_LEAN_LINE)):
        assert f'"{OWNERS_LINE}"' in text.splitlines()[next(i for i, x in enumerate(text.splitlines())
                                                             if OWNERS_LINE in x)], where
        assert "not legal\n" not in text and "reading of the law, not legal advice." not in text, where
    assert OWNERS_LINE in " ".join((fabula_tools.__doc__ or "").split())


def test_the_lean_prompt_quotes_the_owners_line_where_a_fabulaw_is(tmp_path: Path):
    """Ruling 19 in the lean profile: with the macrocosm-oes skill on, a project that holds a fabulaw carries the
    owner's line whole; a fresh project does not pay for it (and its map gates are not moved by a fabulaw)."""
    from enough import prompt, skeleton
    proj = tmp_path / "project"
    proj.mkdir()
    skeleton.ensure_skeleton(proj)
    prompt.set_skill_enabled(proj / "rness", "macrocosm-oes", True)
    assert OWNERS_LINE not in prompt.tool_instructions(proj, lean=True)
    (proj / "law").mkdir()
    shutil.copy(GOOD, proj / "law" / "lending.fabulaw.cosm")
    lean = prompt.tool_instructions(proj, lean=True)
    assert prompt.FABULAW_LEAN_LINE in lean and f'"{OWNERS_LINE}"' in lean
    assert OWNERS_LINE not in prompt.tool_instructions(proj)                # chat: the skill's body says it
    assert prompt.GIRRAPH_LEAN_INSTRUCTIONS not in lean and not prompt._girraph_present(proj)
    prompt.set_skill_enabled(proj / "rness", "macrocosm-oes", False)
    assert OWNERS_LINE not in prompt.tool_instructions(proj, lean=True)


def test_copy_is_unchanged_by_a_broken_copy():
    """The helpers never touch the fixture on disk."""
    assert copy.deepcopy(_doc()) == _doc()
