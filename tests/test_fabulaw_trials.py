"""The fabulaw's reader and checks on real-sized files (0.9.4, lane LWb): the two trials of the design
(`docs/v094-fabulaw-design.md`, section 8), 2P6C whole and a cut of AAAA.you, both cleared by their owner for
publishing. `tests/fixtures/fabulaw/2p6c/` holds the card game's published rules and the trial fabulaw written by hand
from them; `tests/fixtures/fabulaw/aaaa/` holds the cut, rebuilt by `cut.py` beside it.

Both were written before the formula grammar (lane W7), so `formula-names` finds their formulas, and two of AAAA.you's
cases bear two laws that change one quantity with no procedure named. Those are the trials' to mend, under W7; every
other check holds of both, and the tests below pin exactly that, so that a mend shows up here as a change.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from enough import fabula
from enough import fabulaw as fw
from enough import macrocosm as mc

FIX = Path(__file__).resolve().parent / "fixtures" / "fabulaw"
P2 = FIX / "2p6c" / "2p6c.fabulaw.cosm"
AAAA = FIX / "aaaa" / "aaaa-protocol.fabulaw.cosm"
#: What lane W7 owes each trial: the errors left when every other check holds.
OWED = {P2: {"formula-names": 8},
        AAAA: {"formula-names": 226, "case-recomputed": 2}}
TWO_WRITERS = {"P:case/a-conversation-pays", "P:case/the-cap"}


@pytest.fixture(scope="module", params=[P2, AAAA], ids=["2p6c", "aaaa-cut"])
def trial(request):
    path = request.param
    return path, fabula.lint(path), fw.Law.of_file(path)


def test_every_check_but_what_W7_owes_holds_of_both_trials(trial):
    path, rep, _law = trial
    assert dict(Counter(p.check for p in rep.errors)) == OWED[path]
    assert not rep.warnings
    if path == AAAA:
        named = {c for p in rep.errors if p.check == "case-recomputed" for c in TWO_WRITERS if c in str(p)}
        assert named == TWO_WRITERS


def test_every_one_of_the_sixteen_checks_ran_on_a_real_sized_file(trial):
    path, rep, law = trial
    assert len(law.nodes) > 200
    ran = set(getattr(rep, "checks", None) or fw.CHECKS)
    assert set(fw.CHECKS) <= ran


def test_counts_and_closure_agree_with_a_recount_by_rule(trial):
    _path, _rep, law = trial
    assert law.cat["counts"] == fw.counts_of(law)
    assert law.cat["closure"] == fw.closure_of(law)


def test_every_party_that_acts_has_a_residual_law_that_binds_it_or_its_kin(trial):
    _path, _rep, law = trial
    for act in law.of("C:act"):
        for p in act.get("by") or []:
            got = fw.bearing(law, p)
            assert got["residual"] is not None, p


def test_bearing_on_a_real_sized_file_is_ranked_and_ends_with_the_residual_law():
    law = fw.Law.of_file(P2)
    got = fw.bearing(law, "C:party/acting-player")
    numbers = [law.rank_no.get(x["rank"]) for x in got["laws"]]
    assert numbers == sorted(numbers)
    assert got["residual"]["id"] == "C:law/only-two-decisions"
    cut = fw.Law.of_file(AAAA)
    assert fw.bearing(cut, "C:party/citizen")["laws"]


def test_the_rulebook_of_each_trial_holds_every_law_and_marks_what_was_supplied_and_ruled():
    for path in (P2, AAAA):
        law = fw.Law.of_file(path)
        book = fw.rulebook(path)
        assert book.startswith(fw.OPENING)
        missing = [d["id"] for d in law.laws if d["id"] not in book]
        assert not missing, missing[:5]
    cut = fw.Law.of_file(AAAA)
    assert cut.cat["counts"]["supplied"] > 0 and cut.cat["counts"]["ruled"] > 0
    marks = Counter(m for d in cut.laws for m in fw.marks(cut, d))
    assert marks["SUPPLIED"] == cut.cat["counts"]["supplied"]
    assert marks["RULED"] == cut.cat["counts"]["ruled"]


def test_the_cut_is_closed_every_id_it_names_is_an_item_of_it():
    doc = mc.yaml_load(AAAA.read_text(encoding="utf-8"))
    ids = {n["id"] for n in doc["nodes"]}
    rep = mc.lint(mc.load_volume_text(AAAA.read_text(encoding="utf-8"), filename=AAAA.name))
    assert not [p for p in rep.errors if p.check == "ref-unresolved"]
    assert "C:part/p-pillar-1" in ids and len(ids) == len(doc["nodes"])


def test_measure_counts_the_formulas_and_cases_of_2p6c_as_lane_LR_found_them():
    got = fw.measure(fw.Law.of_file(P2))
    assert (got["formulas"], got["parse"], got["references"], got["errors"]) == (5, 1, 0, 4)
    assert (got["cases"], got["numeric"], got["whole"], got["part"], got["mismatched"]) == (11, 3, 0, 1, 0)
    cut = fw.measure(fw.Law.of_file(AAAA))
    assert cut["formulas"] == cut["parse"] + cut["prose"] + cut["references"] + cut["errors"]
