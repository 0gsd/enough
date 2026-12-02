"""The fabulam's own checks over the volume alone (docs/v090-fabulam-design.md, 2.A; enough/fabulam.py), and the
0.9.2 revision's (docs/v092-fabulam-design.md, 2.1, 2.3, 2.7 to 2.9: the hinge, counts, whole fields, followed).

The hand-written fixture passes every check with no error. Then, for each check, the fixture is broken in the one way
that check exists to catch, and exactly that check fails. Each new check also has a case that passes it, and the
names a move writes a second time are held equal to this module's.
"""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml

from enough import fabula
from enough import fabulam as FM
from enough import macrocosm as M

FIXTURE = Path(__file__).parent / "fixtures" / "fabula" / "fabulam" / "hand-primes-congruent-one.fabulam.cosm"
STMT = "C:statement/Nat.infinite_setOfPred_prime_modEq_one"
SPINE = "C:lemma/Nat.exists_prime_gt_modEq_one"
BOOK = "C:lemma/Nat.frequently_atTop_modEq_one"
YIELD = "P:yield/what-the-proof-delivers"
CASE = "P:case/k-three-n-two"
RED = "C:part/what-must-be-found"
MAIN = "C:part/a-number-built-to-have-the-right-factor"
CLOSE = "C:part/from-one-to-many"


def _doc() -> dict:
    return yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))


def _node(doc: dict, iid: str) -> dict:
    return next(n for n in doc["nodes"] if n["id"] == iid)


def _lint(doc: dict, tmp_path: Path) -> M.Report:
    p = tmp_path / "broken.fabulam.cosm"
    p.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return fabula.lint(p)


def _errors(rep: M.Report) -> set[str]:
    return {p.check for p in rep.problems() if p.severity == "error"}


def _warnings(rep: M.Report) -> set[str]:
    return {p.check for p in rep.problems() if p.severity == "warning"}


def test_the_fixture_passes_every_check():
    rep = fabula.lint(FIXTURE)
    assert rep.errors == [], [str(p) for p in rep.errors]
    assert set(FM.CHECKS) <= set(rep.checks) and not set(FM.CHECKS) & set(rep.not_run)
    # the one warning the design expects (4.2): the rule's only candidate was judged bookkeeping
    warns = [p for p in rep.problems() if p.severity == "warning"]
    assert [(p.check, p.item) for p in warns] == [("spine-rule-differs", BOOK)], [str(p) for p in warns]


def test_the_fixture_round_trips_through_yaml_and_still_passes(tmp_path):
    rep = _lint(_doc(), tmp_path)
    assert rep.errors == [], [str(p) for p in rep.errors]


def _drop(doc, iid):
    doc["nodes"] = [n for n in doc["nodes"] if n["id"] != iid]


def _set(iid, **kw):
    def f(doc):
        _node(doc, iid).update(kw)
    return f


def _pop(iid, key):
    def f(doc):
        _node(doc, iid).pop(key)
    return f


def _two_yields(doc):
    y = copy.deepcopy(_node(doc, YIELD))
    y["id"] = "P:yield/a-second"
    doc["nodes"].append(y)


def _wording_without_fit(doc):
    doc["source"]["wording"] = "wording.md"
    doc["nodes"].append({"id": "E:work/wording", "type": "work", "name": "the wording", "summary": "A wording.",
                         "stance": "hearsay", "provenance": {"mode": "manual", "sources": ["wording.md"],
                                                             "confidence": 1}})


def _fit_without_wording(doc):
    if not any(n["id"] == "E:work/wording" for n in doc["nodes"]):
        doc["nodes"].append({"id": "E:work/wording", "type": "work", "name": "a wording", "summary": "A wording.",
                             "stance": "hearsay", "provenance": {"mode": "manual", "sources": ["w"], "confidence": 1}})
    doc["nodes"].append({"id": "P:fit/against-the-wording", "type": "fit", "name": "fit", "summary": "A fit.",
                         "of": STMT, "against": "E:work/wording", "how": "same", "differences": [],
                         "confidence": "high", "stance": "opinion",
                         "provenance": {"mode": "manual", "sources": ["x"], "confidence": 0.5}})


def _spine_out_of_stages(doc):
    _node(doc, MAIN)["steps"] = [s for s in _node(doc, MAIN)["steps"] if s != SPINE]


def _two_reductions(doc):
    _node(doc, CLOSE)["stage"] = "reduction"
    _node(doc, CLOSE)["obvious"] = "none: the file's way is the obvious one"
    doc["teaching"] = [RED, CLOSE, MAIN]


def _teaching_reversed(doc):
    doc["teaching"] = list(reversed(doc["teaching"]))


def _row_unnamed_claim(doc):
    doc["audit"][1] = {"lines": "10-15", "kind": "module-note", "on": "", "verdict": "agrees"}


def _claim_partial_bare(doc):
    _node(doc, "P:claim/module-note-infinitely-many")["checked"] = "partial"


def _checking_says_verified(doc):
    _node(doc, "P:claim/checking")["says"] = "The file was verified by Lean."


def _case_without_numbers(doc):
    _node(doc, CASE).update(given="small numbers", expect="a prime of the right kind")


def _up_to(doc):
    _node(doc, YIELD)["says"] = "The proof delivers primes up to a bound it names."


def _plain_symbol(doc):
    _node(doc, CLOSE)["plain"] = "If p > n always holds for some p, there is no last one."


def _judgement(doc):
    _wording_without_fit(doc)
    _fit_without_wording(doc)
    _node(doc, "P:fit/against-the-wording")["differences"] = ["The wording leaves out the obvious case k = 0."]


def _size(doc):
    _node(doc, YIELD)["says"] = "The prime it finds grows with n at a rate set by the point."


def _spine_far_down(doc):
    n = _node(doc, SPINE)
    n.update(depth=3, carries=0)


def _reliance_part_disagrees(doc, tmp_path):
    return doc


# ---------------------------------------------------------------- 0.9.2: the hinge, counts, followed, whole fields
# (docs/v092-fabulam-design.md, 2.1, 2.3, 2.7, 2.8, 2.9)

HINGE_ID = "P:hinge/how-far-out-the-point-sits"
STEP_ROOT = "C:step/b-is-a-root-mod-p"
STEP_SIZE = "C:step/the-value-exceeds-one"


def _hinge_item() -> dict:
    """A hinge written over the hand fixture's items for the checks' tests. It is not a reading of the file, which
    makes no such trade; the own Balance fixture (lane FM) holds a real one."""
    return {"id": HINGE_ID, "type": "hinge", "name": "how far out the point sits",
            "summary": "A trade made for the checks' tests.",
            "of": [STMT], "quantity": "the size of the point the polynomial is evaluated at",
            "where": ["C:constant/the-point"],
            "says": "A larger point pushes every prime factor past n, and a larger point is harder to keep the value "
                    "of above one in size.",
            "plain": "Starting further out puts the prime past the bound, and costs more to show the number is not "
                     "one. The proof starts just far enough.",
            "sides": [
                {"what": "the factorial in the point", "wants": "more", "gives": "a prime factor larger than n",
                 "grounds": [{"of": STEP_ROOT, "lines": "43-50"}]},
                {"what": "the bound on the value", "wants": "less", "gives": "a value larger than one in size",
                 "grounds": [{"of": STEP_SIZE, "lines": "34-42"}]}],
            "meets": "At k times n factorial both hold at once, which is the point the proof takes.",
            "grounds": [{"of": SPINE, "lines": "33"}],
            "regime": {"as": "n grows without bound", "fixed": "k"},
            "confidence": "medium", "stance": "opinion",
            "provenance": {"mode": "manual", "sources": ["the checks' tests"], "confidence": 0.35}}


def _hinge(doc: dict) -> dict:
    """The doc's hinge, added the first time it is asked for."""
    if not any(n["id"] == HINGE_ID for n in doc["nodes"]):
        doc["nodes"].append(_hinge_item())
    return _node(doc, HINGE_ID)


def _on_hinge(**kw):
    def f(doc):
        _hinge(doc).update(kw)
    return f


def _on_side(i: int, **kw):
    def f(doc):
        _hinge(doc)["sides"][i].update(kw)
    return f


def _one_ground_for_both(doc):
    _hinge(doc)["sides"][1]["grounds"] = [{"of": STEP_ROOT, "lines": "44-45"}]


def _counts(doc: dict) -> dict:
    return FM.counts_of(doc, doc["nodes"])


def _counts_off_by_one(doc):
    doc["counts"] = _counts(doc)
    doc["counts"]["spine"] += 1


def _counts_short_of_a_key(doc):
    doc["counts"] = _counts(doc)
    doc["counts"].pop("contradicted")


def _followed_with_no_step(doc):
    _node(doc, BOOK).update(automation=["simp"], followed="partial")


BREAKS_092 = [
    ("hinge-whole", _on_hinge(quantity="")),
    ("hinge-whole", _on_hinge(where=[])),
    ("hinge-whole", _on_hinge(of=[SPINE])),
    ("hinge-whole", _on_hinge(meets="")),
    ("hinge-whole", lambda d: _hinge(d)["sides"].pop()),
    ("hinge-whole", _on_side(1, wants="more")),
    ("hinge-whole", _on_side(0, gives="")),
    ("hinge-whole", _one_ground_for_both),
    ("hinge-whole", _on_hinge(confidence="high")),         # its ground SPINE carries automation and is not followed
    ("fields-whole", _set(SPINE, method="It takes the least prime factor of the cyclotomic value, and then…")),
    ("fields-whole", lambda d: d["atem"].update(pull="past any number the proof builds one more...")),
    ("fields-whole", _set(CLOSE, says="Having one such prime beyond every n, the set is infinite (and so...)")),
    ("fields-whole", _on_side(0, gives="a prime factor larger than n, and…”")),
    ("counts-agree", _counts_off_by_one),
    ("counts-agree", _counts_short_of_a_key),
    ("counts-agree", lambda d: d.update(counts=dict(_counts(d), read=True))),
    ("grounds-given", _on_side(1, grounds=[{"of": STEP_SIZE, "lines": "42-34"}])),
    ("grounds-given", _on_hinge(grounds=[])),
    ("grounds-given", _set(BOOK, followed="no")),            # it carries no automation
    ("grounds-given", _followed_with_no_step),
    ("stance-fits", _on_hinge(stance="observed")),
    ("no-up-to", _on_hinge(meets="It balances for every point up to the factorial.")),
    ("no-up-to", _set(CLOSE, job="It counts the primes up to the bound.")),
]


BREAKS = [
    # check, how it is broken
    ("declared-once", _set(SPINE, lean="")),
    ("declared-once", _set(BOOK, lean="Nat.exists_prime_gt_modEq_one")),
    ("declared-once", _set("C:constant/the-point", lean="Nat.factorial")),
    ("statement-whole", lambda d: d["source"].update(target=["Nat.some_other_theorem"])),
    ("statement-whole", _set(STMT, quantifiers=[{"kind": "for-some", "what": "k"}])),
    ("yield-stated", _two_yields),
    ("yield-stated", _pop(YIELD, "as-statement")),
    ("yield-stated", _set(YIELD, trivial=[])),
    ("fit-stated", _wording_without_fit),
    ("fit-stated", _fit_without_wording),
    ("spine-told", _pop(SPINE, "why")),
    ("spine-told", _spine_out_of_stages),
    ("spine-told", _set(BOOK, reached="perhaps")),
    ("stages-whole", _set(CLOSE, number=4)),
    ("stages-whole", _two_reductions),
    ("stages-whole", _teaching_reversed),
    ("stages-whole", _pop(RED, "obvious")),
    ("grounds-given", _set(YIELD, grounds=[])),
    ("grounds-given", _set("C:step/order-k-divides-p-minus-one",
                           span={"file": "PrimesCongruentOne.lean", "lines": "61-65"})),
    ("audit-whole", _row_unnamed_claim),
    ("audit-whole", _claim_partial_bare),
    ("audit-whole", lambda d: d["audit"][0].update(verdict="fine")),
    ("stance-fits", _set(SPINE, stance="opinion")),
    ("stance-fits", _set("C:constant/the-point", stance="assumed")),
    ("checking-said", _checking_says_verified),
    ("checking-said", lambda d: d["source"]["checking"].update({"built-here": "yes"})),
    ("checking-said", lambda d: _drop(d, "P:claim/checking")),
    ("example-worked", _case_without_numbers),
    ("no-up-to", _up_to),
] + BREAKS_092


@pytest.mark.parametrize("check,breaker", BREAKS, ids=[f"{c}-{i}" for i, (c, _b) in enumerate(BREAKS)])
def test_each_error_check_catches_its_break(check, breaker, tmp_path):
    doc = _doc()
    breaker(doc)
    errs = _errors(_lint(doc, tmp_path))
    assert errs == {check}, errs


WARN_BREAKS = [
    ("plain-words", _plain_symbol),
    ("no-judgement", _judgement),
    ("regime-named", _size),
    ("spine-rule-differs", _spine_far_down),
    ("plain-words", _on_hinge(plain="Starting further out puts the prime past n, and costs more.")),
    ("plain-words", _set(CLOSE, job="It turns one prime > n into infinitely many.")),
    ("regime-named", lambda d: _hinge(d).pop("regime")),
]


@pytest.mark.parametrize("check,breaker", WARN_BREAKS, ids=[f"{c}-{i}" for i, (c, _b) in enumerate(WARN_BREAKS)])
def test_each_warning_check_catches_its_break(check, breaker, tmp_path):
    doc = _doc()
    breaker(doc)
    rep = _lint(doc, tmp_path)
    assert _errors(rep) == set(), [str(p) for p in rep.errors]
    got = {p.check for p in rep.problems() if p.severity == "warning" and p.check != "spine-rule-differs"
           or (p.check == "spine-rule-differs" and p.item != BOOK)}
    assert got == {check}, got


def test_every_check_is_broken_by_a_test():
    covered = {c for c, _b in BREAKS} | {c for c, _b in WARN_BREAKS} | {"parts-resolve", "statements-agree"}
    assert covered == set(FM.CHECKS)


# ---------------------------------------------------------------- 0.9.2: what passes

def _clean(rep: M.Report) -> None:
    assert rep.errors == [], [str(p) for p in rep.errors]
    warns = [(p.check, p.item) for p in rep.problems() if p.severity == "warning"]
    assert warns == [("spine-rule-differs", BOOK)], warns


def test_a_whole_hinge_passes_every_check(tmp_path):
    doc = _doc()
    _hinge(doc)
    _clean(_lint(doc, tmp_path))


def test_a_hinge_may_be_high_once_every_automated_ground_is_followed(tmp_path):
    doc = _doc()
    _hinge(doc)["confidence"] = "high"
    assert _errors(_lint(doc, tmp_path)) == {"hinge-whole"}
    _node(doc, SPINE)["followed"] = "yes"                  # three steps inside it write the steps down
    _clean(_lint(doc, tmp_path))
    _node(doc, SPINE)["followed"] = "partial"
    assert _errors(_lint(doc, tmp_path)) == {"hinge-whole"}


def test_a_hinge_may_join_stages_and_more_than_two_sides_may_pull(tmp_path):
    doc = _doc()
    h = _hinge(doc)
    h["of"] = [MAIN, CLOSE]
    h["sides"].append({"what": "the order of the root", "wants": "more", "gives": "a prime one more than a multiple",
                       "grounds": [{"of": "C:step/order-k-divides-p-minus-one", "lines": "53-59"}]})
    _clean(_lint(doc, tmp_path))


def test_followed_needs_automation_and_with_yes_or_partial_a_step_inside(tmp_path):
    doc = _doc()
    for word in ("yes", "partial", "no"):
        _node(doc, SPINE)["followed"] = word
        _clean(_lint(doc, tmp_path))
    _node(doc, BOOK).update(automation=["simp"], followed="no")      # "no" asks for no step
    _clean(_lint(doc, tmp_path))
    _node(doc, SPINE)["followed"] = "traced"
    assert _errors(_lint(doc, tmp_path)) == {"closed-list"}          # the manifest's closed list holds the word
    _node(doc, SPINE)["followed"] = {"pending": "was the simp step followed?"}
    _clean(_lint(doc, tmp_path))


def test_followed_is_held_on_a_statement_too(tmp_path):
    doc = _doc()
    _node(doc, STMT)["followed"] = "yes"
    assert _errors(_lint(doc, tmp_path)) == {"grounds-given"}       # the statement's proof is a term
    _node(doc, STMT)["automation"] = ["simp"]
    assert _errors(_lint(doc, tmp_path)) == {"grounds-given"}       # and no step lies inside it
    _node(doc, STMT)["followed"] = "no"
    _clean(_lint(doc, tmp_path))


def test_false_as_written_takes_perhaps_and_nothing_else(tmp_path):
    doc = _doc()
    _node(doc, "P:claim/module-note-infinitely-many").update(
        checked="partial", **{"short-of": "whether k may be 0", "mismatch": "hypothesis",
                              "false-as-written": "perhaps"})
    _clean(_lint(doc, tmp_path))
    _node(doc, "P:claim/module-note-infinitely-many")["false-as-written"] = "unsure"
    assert _errors(_lint(doc, tmp_path)) == {"audit-whole", "closed-list"}


def test_an_ellipsis_inside_a_field_stands_and_names_and_lines_are_not_read(tmp_path):
    doc = _doc()
    _node(doc, SPINE)["method"] = "It takes 1, 2, … , n and multiplies them. Then it takes a prime factor."
    _node(doc, "C:file/PrimesCongruentOne-lean")["limits"] = ["The notation was not expanded… nor elaborated."]
    _node(doc, "C:reliance/exists-infinite-primes")["lean"] = ["exists_infinite_primes", "Nat.foo..."]
    _node(doc, BOOK)["says"] = {"pending": "what does it say…"}
    _clean(_lint(doc, tmp_path))


def test_a_stage_may_say_its_job_in_plain_words(tmp_path):
    doc = _doc()
    _node(doc, CLOSE)["job"] = "It turns one such prime beyond every bound into endlessly many."
    _clean(_lint(doc, tmp_path))


# ---------------------------------------------------------------- 0.9.2: counts

def test_counts_of_a_file_counts_by_rule_in_the_keys_order():
    doc = _doc()
    got = FM.counts_of(doc, doc["nodes"])
    assert list(got) == list(FM.COUNT_KEYS)
    # 1 file, read; the statement, two lemmas and the alias are its own, three reached, one spine; four comments
    assert list(got.values()) == [1, 1, 4, 3, 1, 4, 2, 1, 1, 0]
    claim = _node(doc, "P:claim/module-note-infinitely-many")
    claim.update(checked="contradicted", mismatch="hypothesis")
    assert FM.counts_of(doc, doc["nodes"])["contradicted"] == 1
    _node(doc, SPINE)["says"] = {"pending": "what does it state, in words?"}
    assert FM.counts_of(doc, doc["nodes"])["read"] == 0              # a reached declaration not read yet
    assert FM.counts_of({}, [])["read"] == 0 and FM.counts_of({}, [])["files"] == 1


def test_counts_of_a_head_sums_its_components():
    comp = {"type": "component", "name": "c", "summary": "c", "stance": "deduced"}
    nodes = [dict(comp, id="C:component/a", completeness="full",
                  counts={"declarations": 4, "reached": 3, "spine": 1, "comments": 4, "agrees": 3, "claim": 1,
                          "nothing": 0, "contradicted": 0}),
             dict(comp, id="C:component/b", completeness="outline",
                  counts={"declarations": 7, "reached": 2, "spine": 0}),            # a part of 0.9.0: three keys
             dict(comp, id="C:component/c", completeness="full", counts={"pending": "not surveyed"}),
             {"id": "C:lemma/x", "type": "lemma", "lean": "x", "reached": "yes", "role": "spine"}]  # not counted
    got = FM.counts_of({"parts": [], "audit": [{"lines": "1", "verdict": "agrees"}]}, nodes)
    assert got == {"files": 3, "read": 2, "declarations": 11, "reached": 5, "spine": 1, "comments": 4, "agrees": 3,
                   "claim": 1, "nothing": 0, "contradicted": 0}


def test_counts_written_by_rule_pass_and_a_fabulam_without_counts_is_asked_nothing(tmp_path):
    doc = _doc()
    assert "counts" not in doc
    _clean(_lint(doc, tmp_path))
    doc["counts"] = _counts(doc)
    _clean(_lint(doc, tmp_path))
    doc["counts"] = {"pending": "the host writes it at the landing"}
    _clean(_lint(doc, tmp_path))
    doc["counts"] = [1, 1]
    assert _errors(_lint(doc, tmp_path)) == {"counts-agree"}


def test_counts_agree_on_a_head(tmp_path):
    head, _part = _head_and_part(tmp_path)
    doc = yaml.safe_load(head.read_text(encoding="utf-8"))
    comp = _node(doc, "C:component/primes-congruent-one")
    comp.update(completeness="full", counts={"declarations": 4, "reached": 3, "spine": 1, "comments": 4,
                                              "agrees": 2, "claim": 1, "nothing": 1, "contradicted": 0})
    doc["counts"] = {"files": 1, "read": 1, "declarations": 4, "reached": 3, "spine": 1, "comments": 4, "agrees": 2,
                     "claim": 1, "nothing": 1, "contradicted": 0}
    _write(head, doc)
    assert fabula.lint(head).errors == []
    doc["counts"]["agrees"] = 3
    _write(head, doc)
    assert _errors(fabula.lint(head)) == {"counts-agree"}


# ---------------------------------------------------------------- 0.9.2: the names written twice

#: The closed lists and field lists a move writes again (a move imports only enough.thym and enough.macrocosm).
WRITTEN_TWICE = ("HINGE_FIELDS", "SIDE_FIELDS", "WANTS", "COUNT_KEYS", "FOLLOWED", "FALSE_AS_WRITTEN", "LINKED")


@pytest.mark.parametrize("name", WRITTEN_TWICE)
def test_each_name_written_twice_is_the_same_in_proof_py(name):
    from enough.thym.moves import proof as P
    if not hasattr(P, name):
        pytest.skip(f"enough/thym/moves/proof.py has no {name} yet: lane FM writes its copy "
                    "(docs/v092-fabulam-design.md, section 1)")
    assert tuple(getattr(P, name)) == tuple(getattr(FM, name)), name


# ---------------------------------------------------------------- a head and its part

def _write(p: Path, doc: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _head_and_part(tmp_path: Path, *, part_head: str = "oes:fabula/archive", gives: str | None = None):
    part = _doc()
    part["id"] = "fabula/archive--Mathlib-NumberTheory-PrimesCongruentOne"
    part["head"] = part_head
    lem = _node(part, SPINE)
    lem["digest"] = "0123456789abcdef"
    head = {"oes": "fabula/1", "flavour": "fabulam", "id": "fabula/archive", "name": "archive",
            "source": {"path": "src/", "kind": "folder", "language": "lean", "files": 1, "licence": "Apache-2.0",
                       "target": ["Nat.infinite_setOfPred_prime_modEq_one"], "target-by": "rule",
                       "checking": {"sorry": 0, "axioms": 0, "native-decide": 0, "built-here": "no"}},
            "parts": [{"uri": "oes:fabula/archive--Mathlib-NumberTheory-PrimesCongruentOne",
                       "path": "archive.fabulam.parts/PrimesCongruentOne.fabulam.cosm"}],
            "nodes": [
                {"id": "C:component/primes-congruent-one", "type": "component", "name": "PrimesCongruentOne",
                 "summary": "The one part.", "told-in": "oes:fabula/archive--Mathlib-NumberTheory-PrimesCongruentOne",
                 "stance": "deduced", "provenance": {"mode": "derived", "sources": ["parts"], "confidence": 1}},
                {"id": SPINE, "type": "lemma", "name": "the crossing lemma", "summary": "Told in the part.",
                 "lean": "Nat.exists_prime_gt_modEq_one", "says": lem["says"], "digest": "0123456789abcdef",
                 "told-in": "oes:fabula/archive--Mathlib-NumberTheory-PrimesCongruentOne/C/lemma/"
                            "Nat.exists_prime_gt_modEq_one",
                 "stance": "deduced", "provenance": {"mode": "derived", "sources": ["parts"], "confidence": 1}},
                {"id": STMT, "type": "statement", "name": "the target", "summary": "Told in the part.",
                 "lean": "Nat.infinite_setOfPred_prime_modEq_one", "says": _node(part, STMT)["says"],
                 "quantifiers": _node(part, STMT)["quantifiers"],
                 "told-in": "oes:fabula/archive--Mathlib-NumberTheory-PrimesCongruentOne/C/statement/"
                            "Nat.infinite_setOfPred_prime_modEq_one",
                 "stance": "deduced", "provenance": {"mode": "derived", "sources": ["parts"], "confidence": 1}},
                {"id": "P:claim/checking", "type": "claim", "name": "checking", "summary": "What is known.",
                 "says": "Nothing was built or run here.", "stance": "observed",
                 "provenance": {"mode": "derived", "sources": ["source.checking"], "confidence": 1}},
                {"id": "R:licence/apache-2-0", "type": "licence", "name": "Apache-2.0", "summary": "The licence.",
                 "identifier": "Apache-2.0", "stance": "observed",
                 "provenance": {"mode": "manual", "sources": ["x"], "confidence": 1}},
            ]}
    # a reliance in the part on the head's own statement of the crossing lemma (as a neighbour would hold it)
    part["nodes"].append({"id": "C:reliance/the-crossing-lemma", "type": "reliance", "name": "the crossing lemma",
                          "summary": "As the head states it.", "on": "part", "lean": ["Nat.exists_prime_gt_modEq_one"],
                          "stated-in": f"oes:fabula/archive/C/lemma/Nat.exists_prime_gt_modEq_one",
                          "digest": "0123456789abcdef", "gives": gives if gives is not None else lem["says"],
                          "stance": "deduced",
                          "provenance": {"mode": "derived", "sources": ["head"], "confidence": 1}})
    _write(tmp_path / "archive.fabulam.cosm", head)
    _write(tmp_path / "archive.fabulam.parts" / "PrimesCongruentOne.fabulam.cosm", part)
    return tmp_path / "archive.fabulam.cosm", tmp_path / "archive.fabulam.parts" / "PrimesCongruentOne.fabulam.cosm"


def test_a_head_and_its_part_resolve_and_agree(tmp_path):
    head, part = _head_and_part(tmp_path)
    for p in (head, part):
        rep = fabula.lint(p)
        assert rep.errors == [], (p.name, [str(x) for x in rep.errors])


def test_parts_resolve_catches_a_part_that_names_another_head(tmp_path):
    head, part = _head_and_part(tmp_path, part_head="oes:fabula/elsewhere")
    assert _errors(fabula.lint(head)) == {"parts-resolve"}


def test_a_part_that_holds_no_target_needs_no_statement(tmp_path):
    """The conductor's ruling on 2.A against 4.1: a part whose file declares none of the targets holds no statement,
    its atem names one of its own declarations, and the yield, fit and worked example hold of no statement."""
    head, part = _head_and_part(tmp_path)
    doc = yaml.safe_load(part.read_text(encoding="utf-8"))
    doc["source"]["target"] = ["Nat.a_theorem_of_another_part"]
    doc["nodes"] = [n for n in doc["nodes"] if n["id"] not in (STMT, YIELD, CASE)
                    and not n["id"].startswith("C:definition/")]
    for n in doc["nodes"]:
        for f in ("uses", "used-by", "steps"):
            if isinstance(n.get(f), list):
                n[f] = [x for x in n[f] if x != STMT]
        if n["id"] == "P:claim/module-note-infinitely-many":
            n["about"], n["by"] = SPINE, [SPINE]
    doc["atem"]["of"] = SPINE
    _write(part, doc)
    rep = fabula.lint(part)
    assert rep.errors == [], [str(p) for p in rep.errors]
    doc["atem"]["of"] = "C:reliance/exists-infinite-primes"
    _write(part, doc)
    assert _errors(fabula.lint(part)) == {"statement-whole"}


def test_a_part_must_state_a_target_its_own_file_declares(tmp_path):
    head, part = _head_and_part(tmp_path)
    doc = yaml.safe_load(part.read_text(encoding="utf-8"))
    doc["source"]["target"] = ["Nat.infinite_setOfPred_prime_modEq_one", "Nat.exists_prime_gt_modEq_one"]
    _write(part, doc)
    assert _errors(fabula.lint(part)) == {"statement-whole"}


def test_statements_agree_catches_a_neighbour_restated_differently(tmp_path):
    head, part = _head_and_part(tmp_path, gives="Something else than the head states.")
    assert _errors(fabula.lint(part)) == {"statements-agree"}
    assert fabula.lint(head).errors == []
