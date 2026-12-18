"""stp/1 (Solution To Problem): the reader, the writer, the helpers and every check (lane SF, 0.9.4).

The fixture is a made-up problem with no company (tests/fixtures/stp/bakery.*): a map, the .stp.cosm carried through
every stage to solved, and its library made by enough/sipmath.py. Each check has a test that the good file passes and
a file broken in exactly that one way fails.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from enough import macrocosm as mc
from enough import sipmath, stp, stp_ops

HERE = Path(__file__).parent / "fixtures" / "stp"
BAKERY = HERE / "bakery.stp.cosm"
MAP = (HERE / "bakery.girraph").read_bytes()
LIB = (HERE / "bakery.SIPmath").read_bytes()


def fresh() -> stp.Stp:
    return stp.load(BAKERY)


def node(st: stp.Stp, iid: str) -> dict:
    n = st.item(iid)
    assert n is not None, iid
    return n


def lint(st: stp.Stp, **kw) -> stp.Report:
    return stp.lint(st, **kw)


# ---------------------------------------------------------------------------------------------------- the manifest

def test_the_manifest_and_the_reader_agree():
    reg = mc.Registry()
    assert reg.problems == []
    m = reg.get("stp")
    assert m is not None and m.version == 1 and m.core and "stp/1" in reg.known()
    assert m.modules() == ["O", "E", "R", "S", "D"]
    for letter, kinds in stp.KINDS.items():
        assert list(m.kinds(letter)) == list(kinds)
        for k in kinds:
            if letter != "D":
                assert tuple(m.required_fields(letter, k)) == stp.REQUIRED[k], k
                assert tuple(m.kind(letter, k)["refs"]) == stp.REFS[k], k
    assert tuple(m.own_checks()) == stp.OWN_CHECKS
    assert {k for k, v in m.data["checks"]["severity"].items() if v == "warning"} == stp.WARNINGS
    assert tuple(m.data["checks"]["envelope"]) == stp.ENVELOPE_CHECKS
    assert tuple(m.data["catalog"]["stage"]) == stp.STAGES
    assert tuple(m.data["catalog"]["keys"]) == stp.HEADER_KEYS
    assert tuple(m.data["closed-lists"]["stance"]) == stp.STANCES


def test_the_generic_reader_reads_the_fixture_clean_and_lists_the_own_checks_as_not_run():
    v = mc.load_volume(BAKERY)
    assert v.refused is None and v.manifest.name == "stp" and len(v.items) == 26
    rep = mc.lint(v)
    assert rep.problems() == []
    assert rep.not_run == list(stp.OWN_CHECKS)


# ---------------------------------------------------------------------------------------------------- the good file

def test_the_good_file_passes_every_check():
    rep = lint(fresh())
    assert rep.findings == [] and rep.not_run == []
    st = fresh()
    assert st.header["stage"] == "solved" == stp.stage_held(st)
    assert st.header["solution"] == node(st, "S:decision/1")["chose"]


def test_without_the_map_and_the_library_the_checks_that_need_them_say_not_run():
    rep = lint(fresh(), beside=False)
    assert rep.findings == []
    assert any("option-takes" in n for n in rep.not_run) and any("run-recomputes" in n for n in rep.not_run)


def test_the_cli(capsys):
    assert stp.main(["lint", str(BAKERY)]) == 0
    assert "0 errors, 0 warnings" in capsys.readouterr().out
    assert stp.main(["nonsense"]) == 2


# ---------------------------------------------------------------------------------------------------- round trip

def test_read_and_written_back_is_the_same_bytes():
    text = BAKERY.read_text(encoding="utf-8")
    assert stp.dumps(stp.loads(text)) == text
    crlf = "﻿" + text.replace("\n", "\r\n")
    assert stp.dumps(stp.loads(crlf)) == crlf


def test_a_changed_item_is_written_again_and_nothing_else_moves():
    text = BAKERY.read_text(encoding="utf-8")
    st = stp.loads(text)
    node(st, "E:estimate/demand")["high"] = 350
    out = stp.dumps(st)
    assert out != text
    before, after = text.split("- {id: E:estimate/demand"), out.split("- id: E:estimate/demand")
    assert after[0] == before[0]                                         # everything above, byte for byte
    assert after[1].split("- {id: E:estimate/extra-second", 1)[1] == before[1].split("- {id: E:estimate/extra-second", 1)[1]
    back = stp.loads(out)
    assert node(back, "E:estimate/demand")["high"] == 350 and stp.dumps(back) == out


def test_new_items_and_header_keys_land_in_their_places():
    st = fresh()
    st.header["sample"] = True
    st.nodes.append({"id": "E:quantity/new", "type": "quantity", "name": "A new one", "symbol": "new_one"})
    out = stp.dumps(st)
    assert out.index("sample: true") < out.index("\nnodes:") and out.endswith("  symbol: new_one\n")
    back = stp.loads(out)
    assert back.header["sample"] is True and back.nodes[-1]["symbol"] == "new_one"
    del back.header["sample"]
    back.nodes.pop()
    assert stp.dumps(back) == BAKERY.read_text(encoding="utf-8")


def test_a_file_made_from_nothing_reads_back_to_the_same_values():
    st = fresh()
    made = stp.Stp(copy.deepcopy(st.header), copy.deepcopy(st.nodes))
    text = stp.dumps(made)
    back = stp.loads(text)
    assert stp._same(back.header, st.header) and stp._same(back.nodes, st.nodes)
    assert stp.dumps(back) == text


@pytest.mark.parametrize("value", [
    "plain", "with: a colon", "it's", "#hash", "- dash", "yes", "on", "No", "null", "~", "007", "1e3", "1.5",
    "2026-12-17", "2026-12-17T18:00:00Z", "a  double  space", " lead", "trail ", "tab\there", "line\nbreak\n",
    "two\n\nparas", " sep", "𝒳", "emoji 🍞", "", "{braces}", "[list]", "a, b", "x #y", "' quote", '"dq"',
    "ends:", "E:quantity/demand", "ref:atom/meadow//P:service/bank-sync", "word " * 40,
    1, -2, 0, 3.25, -0.0, 1e-05, 1e+16, float("inf"), True, False, None, [], {}, [1, "a", [2]],
    {"a": {"b": {"c": [1, {"d": "e"}]}}}, ["- x", {"k": "line\nbreak"}],
])
def test_the_writer_writes_what_the_reader_reads(value):
    st = stp.Stp({"oes": "stp/1", "v": value, "w": {"inner": value}, "l": [value, value]}, [{"id": "x", "v": value}])
    back = stp.loads(stp.dumps(st))
    assert stp._same(back.header["v"], value) and stp._same(back.nodes[0]["v"], value)
    assert stp._same(back.header["w"]["inner"], value) and stp._same(back.header["l"], [value, value])


def test_the_reader_reads_what_cosm_files_hold():
    text = """oes: stp/1   # the declaration
'on': '2026-12-17'
folded: >-
  one
  two

  three
literal: |
  a: b
    c # not a comment
plain: a long value
  that goes on
quoted: "a \\
  b \\u00e9"
single: 'it''s
  two lines'
flow: {a: [1, 2,
  3], 'b c': x, d}
list:
- a
-   - nested
    - more
- k: v
  k2: [x]
...
"""
    st = stp.loads(text)
    h = st.header
    assert h["on"] == "2026-12-17" and h["folded"] == "one two\nthree" and h["literal"] == "a: b\n  c # not a comment\n"
    assert h["plain"] == "a long value that goes on" and h["quoted"] == "a b é" and h["single"] == "it's two lines"
    assert h["flow"] == {"a": [1, 2, 3], "b c": "x", "d": None}
    assert h["list"] == ["a", ["nested", "more"], {"k": "v", "k2": ["x"]}]
    assert stp.dumps(st) == text


@pytest.mark.parametrize("text, said", [
    ("oes: fabula/1\n", "not an stp/1 file"),
    ("name: x\n", "first key must be oes"),
    ("oes: stp/1\na: &x 1\n", "anchors, aliases and tags"),
    ("oes: stp/1\na:\n\t- 1\n", "tab"),
    ("oes: stp/1\na: 1\na: 2\n", "given twice"),
    ("oes: stp/1\na: {b: 1\n", "never closed"),
    ("oes: stp/1\na: b: c\n", "holds ': '"),
    ("oes: stp/1\nnodes: 3\n", "nodes holds a list"),
    ("oes: stp/1\n  b: 1\n", "holds ': '"),
    ("oes: stp/1\na:\n  b:\n    c: 1\n   d: 2\n", "indented more"),
])
def test_the_reader_refuses_in_a_sentence(text, said):
    with pytest.raises(stp.StpError, match=said):
        stp.loads(text)


# ---------------------------------------------------------------------------------------------------- the helpers

def test_the_helpers():
    st = fresh()
    assert [o["id"] for o in stp.options(st)] == ["O:option/as-it-is", "O:option/second-batch",
                                                  "O:option/bigger-oven"]
    assert stp.baseline(st)["id"] == "O:option/as-it-is"
    order = stp.order(st, "O:option/bigger-oven")
    assert order.index("E:quantity/sold") > order.index("E:quantity/demand")
    assert order.index("E:quantity/gain") > max(order.index("E:quantity/sold"), order.index("E:quantity/cost"))
    assert order.index("E:quantity/cost") > order.index("E:quantity/oven-price")
    assert {q: e["id"] for q, e in stp.estimates_for(st, "O:option/second-batch").items()} == {
        "E:quantity/demand": "E:estimate/demand", "E:quantity/extra": "E:estimate/extra-second",
        "E:quantity/wages": "E:estimate/wages"}
    assert list(stp.estimates_for(st, "O:option/as-it-is")) == ["E:quantity/demand"]
    assert stp.streams(st) == {"E:estimate/demand": 1, "E:estimate/extra-second": 2, "E:estimate/extra-oven": 3,
                               "E:estimate/wages": 4, "E:estimate/oven-price": 5, "E:estimate/oven-power": 6}
    assert stp.next_stream(st) == 7
    st.header["next-var"] = 3
    assert stp.next_stream(st) == 7                      # never below one past every stream
    run = node(st, "R:run/1")
    assert stp.pinned(run)["model"] == stp.model_digest(fresh(), legacy=True)   # pinned before C21
    assert stp.model_current(fresh(), stp.pinned(run)["model"])
    assert stp.pinned(run)["library"]["sha256"] == hashlib.sha256(LIB).hexdigest()
    assert stp.fixed_under_baseline(st) == {"E:passmark/pays"}
    assert stp.sip_name("E:estimate/extra-second") == "extra_second"
    assert stp.shown(0.712, "share") == "71%"
    # A count is shown as given when it is not whole (the mend after checkpoint B: 1.5, 2.2, 3.5 were shown as 2, 2,
    # 4), by the rule every other figure keeps; a whole count stays whole.
    assert [stp.shown(v, "count") for v in (1.5, 2.2, 3.5, 20.5, -2.5)] == ["1.5", "2.2", "3.5", "20.5", "-2.5"]
    assert [stp.shown(v, "count") for v in (200, 200.0, 0, -3.0, 12000)] == ["200", "200", "0", "-3", "12,000"]
    assert stp.shown(52.6323, "count") == "52.6323" == stp.shown(52.6323, "people")
    assert stp.shown(1234.5678, "count") == stp.shown(1234.5678, "USD") == "1,234.57"
    assert stp.shown(2_500_000.5, "count") == "2,500,000" and stp.shown(2_500_000, "count") == "2,500,000"
    assert stp.shown(1234.5678, "USD") == "1,234.57"


def test_the_stage_held_follows_the_pipeline():
    st = fresh()
    assert stp.stage_held(st) == "solved"
    del node(st, "S:decision/1")["settled"]
    del st.header["solution"]
    assert stp.stage_held(st) == "decision"
    st.nodes = [n for n in st.nodes if n["type"] != "decision"]
    assert stp.stage_held(st) == "run"
    st.nodes = [n for n in st.nodes if n["type"] != "run"]
    assert stp.stage_held(st) == "estimates"
    st.nodes = [n for n in st.nodes if n["type"] == "option"]
    assert stp.stage_held(st) == "options"
    st.nodes = []
    assert stp.stage_held(st) == "map"


def test_a_run_recomputes_to_its_recorded_figures():
    st = fresh()
    assert stp.recompute(st, LIB) == node(st, "R:run/1")["results"]
    sips, links = stp.library_sips(st)
    lib = sipmath.write_library("bakery", sips, provenance="bakery.stp.cosm, made for enough's tests",
                                date="2026-12-17", links=links)
    assert json.dumps(lib, indent=1) + "\n" == LIB.decode("utf-8")      # the library is derived from the file


def test_an_estimate_from_data():
    st = fresh()
    e = node(st, "E:estimate/demand")
    for k in ("low", "mid", "high"):
        del e[k]
    e["data"] = [205, 230, 244, 251, 260, 268, 281, 300, 322]
    rep = lint(st, beside=False)
    assert not [f for f in rep.findings if f.check.startswith("estimate")]
    e["data"] = [205, 230]
    assert "estimate-range" in lint(st, beside=False).checks()


# ---------------------------------------------------------------------------------------------------- each check, broken

def _set(path: str, value):
    def go(st: stp.Stp):
        iid, fld = path.split("#")
        n = node(st, iid) if iid else st.header
        keys = fld.split(".")
        for k in keys[:-1]:
            n = n[k]
        if value is _DEL:
            del n[keys[-1]]
        else:
            n[keys[-1]] = value
    return go


_DEL = object()


def _add(item: dict):
    return lambda st: st.nodes.append(item)


def _many(*fs):
    def go(st):
        for f in fs:
            f(st)
    return go


BROKEN = {
    # the envelope
    "duplicate-id": _add({"id": "E:quantity/demand", "type": "quantity", "name": "again", "symbol": "again"}),
    "id-grammar": _add({"id": "quantity-demand", "type": "quantity"}),
    "id-module": _add({"id": "Q:quantity/x", "type": "quantity"}),
    "type": _add({"id": "E:thing/x", "type": "thing"}),
    "type-prefix": _set("E:quantity/price#type", "estimate"),
    "identity-min": _set("E:quantity/price#symbol", _DEL),
    "ref-grammar": _set("E:estimate/demand#under", "second batch"),
    "ref-unresolved": _set("E:estimate/demand#question", "D:question/nobody"),
    "closed-list": _set("E:quantity/price#stance", "guessed"),
    "pending-shape": _set("E:quantity/price#says", {"pending": ""}),
    "catalog-key": _set("#stage", "thinking"),
    # the header and the stage
    "header-shape": _set("#next-var", "seven"),
    "stage-agrees": _set("#stage", "run"),
    # quantities and formulas
    "symbol-unique": _set("E:quantity/price#symbol", "demand"),
    "formula-names": _set("E:quantity/sold#formula", "sold = min(demand, capacity + extra + spare)"),
    "sets-declared": _set("O:option/second-batch#sets", "cost = wages; tip = 1"),
    "one-source": _set("E:quantity/demand#value", 250),
    "no-cycle": _set("E:quantity/sold#formula", "sold = min(demand, capacity + extra) + 0 * turned_away"),
    "derived-shown": _set("E:quantity/wages#stance", "derived"),
    "count-unrounded": _set("E:quantity/sold#formula", "sold = round(min(demand, capacity + extra))"),
    "figure-cited": _set("E:quantity/price#from", {"guess": "the baker"}),
    "company-ref": _many(_set("E:quantity/price#from", {"ref": "atom/village-bakery", "field": "price"}),
                         _set("E:quantity/price#read", {"value": 4.5, "etag": "0123", "at": "2026-12-17"}),
                         _set("E:quantity/price#value", _DEL)),
    # options and the map
    "option-baseline": _set("O:option/as-it-is#baseline", _DEL),
    "option-takes": _set("O:option/second-batch#takes", ["map#p2", "map#p3"]),
    "map-confirmed": _set("#map.confirmed", _DEL),
    # estimates, streams and links
    "estimate-of": _set("E:estimate/wages#under", "E:quantity/wages"),
    "estimate-range": _set("E:estimate/demand#low", 260),
    "estimate-fits": _set("E:estimate/demand#mid", 192),
    "stream-unique": _set("E:estimate/wages#var", 2),
    "link-shape": _set("E:link/oven-price-and-power#strength", "huge"),
    # passmarks
    "passmark-of": _set("E:passmark/pays#test", "sold >= 0"),
    "passmark-baseline": lambda st: node(st, "R:run/1")["results"][0]["chances"].update({"E:passmark/pays": 1.0}),
    # runs
    "run-pinned": _set("R:run/1#read.model", _DEL),
    "run-same-trials": _set("R:run/1#same-trials", False),
    "run-current": _set("E:estimate/wages#high", 25000),
    "run-recomputes": lambda st: node(st, "R:run/1")["results"][1]["chances"].update({"E:passmark/pays": 0.5}),
    # the decision and the solution
    "decision-shape": _set("S:decision/1#chose", "E:quantity/demand"),
    "because-from-run": _set("S:decision/1#because", "It pays for itself 70% of the time."),
    "would-change-quantity": lambda st: node(st, "S:decision/1")["would-change"][0].update(
        {"quantity": "E:estimate/wages"}),
    "would-change-moved": lambda st: node(st, "S:decision/1")["would-change"][0].update(
        {"quantity": "E:quantity/price"}),
    "decision-current": _set("E:estimate/wages#high", 25000),
    "solution-settled": _set("#solution", "O:option/bigger-oven"),
}


@pytest.mark.parametrize("check", sorted(BROKEN))
def test_each_check_fails_a_file_broken_that_way(check):
    good = lint(fresh())
    assert check not in good.checks()
    st = fresh()
    BROKEN[check](st)
    rep = lint(st)
    found = [f for f in rep.findings if f.check == check]
    assert found, [str(f) for f in rep.findings]
    for f in found:
        assert f.message and f.severity == ("warning" if check in stp.WARNINGS else
                                            "note" if check == "catalog-key" and "kept, ignored" in f.message
                                            else "error" if check != "pending-shape" else "warning")


def test_every_own_check_has_a_broken_file():
    beside = {"map-moved", "library-derived"}             # broken through the file beside it: the next two tests
    assert set(stp.OWN_CHECKS) - set(BROKEN) == beside
    assert set(stp.ENVELOPE_CHECKS) - set(BROKEN) == {"status", "visibility"}


def test_map_moved_when_the_map_changed_since_it_was_confirmed():
    rep = lint(fresh(), map_text=MAP + b"q4 ? A new question < q1\n")
    assert [f.check for f in rep.findings if f.check == "map-moved"] == ["map-moved"]
    assert "run-current" in rep.checks()                  # the run pinned the old map too


def test_library_derived_when_the_library_does_not_match_the_estimates():
    lib = json.loads(LIB)
    lib["sips"][0]["arguments"]["aCoefficients"][0] += 1.0
    rep = lint(fresh(), library_text=json.dumps(lib))
    assert "library-derived" in rep.checks()
    assert any("does not match its figures" in f.message for f in rep.findings)


@pytest.mark.parametrize("key, value", [("status", "lost"), ("visibility", "everyone")])
def test_status_and_visibility_are_closed(key, value):
    st = fresh()
    node(st, "E:quantity/price")[key] = value
    assert key in lint(st).checks()


def test_the_lopsided_range_says_what_to_do():
    st = fresh()
    node(st, "E:estimate/demand")["mid"] = 192
    msg = next(f.message for f in lint(st).findings if f.check == "estimate-fits")
    assert msg.startswith("E:estimate/demand: The middle figure sits too close to the low one") and \
        msg.endswith("Give a floor, or move a figure.")


def test_a_stream_pinned_by_a_run_is_never_reused():
    st = fresh()
    st.nodes = [n for n in st.nodes if n["id"] != "E:estimate/wages"]
    st.nodes.append({"id": "E:estimate/wages-again", "type": "estimate", "of": "E:quantity/wages",
                     "under": "O:option/second-batch", "var": 4, "low": 14000, "mid": 18000, "high": 24000,
                     "floor": 0, "stance": "given"})
    msgs = [f.message for f in lint(st).findings if f.check == "stream-unique"]
    assert msgs == ["E:estimate/wages-again draws from stream 4, which R:run/1 pinned for E:estimate/wages: a stream "
                    "is never reused; take next-var."]


def test_a_settled_decision_needs_the_solution():
    st = fresh()
    del st.header["solution"]
    msgs = [f.message for f in lint(st).findings if f.check == "solution-settled"]
    assert msgs == ["S:decision/1 is settled, so the header needs solution: O:option/second-batch."]
    st = fresh()
    del node(st, "S:decision/1")["settled"]
    assert "solution-settled" in lint(st).checks()        # a solution with no settled decision behind it


def test_one_source_asks_for_a_value_only_where_a_run_reads_it():
    st = fresh()
    st.nodes.append({"id": "E:quantity/unused", "type": "quantity", "name": "Read by nothing", "symbol": "unused"})
    assert "one-source" not in lint(st, beside=False).checks()
    node(st, "E:quantity/gain")["formula"] = "gain = (sold - min(demand, capacity)) * price * margin * 360 - cost - unused"
    found = [f.message for f in lint(st, beside=False).findings if f.check == "one-source"]
    assert "Under O:option/as-it-is, nothing gives E:quantity/unused a value: give it a value, a formula in " \
           "arithmetic, a cited figure or an estimate." in found


# ---------------------------------------------------------------------------------------------------- checkpoint B
# The owner's rulings of 2026-12-17 that the code already kept (lane RB pins them here).

def test_checkpoint_b_the_module_letter_the_stances_and_digits_only_in_because():
    st = fresh()
    # 1. The decision's module is S, "Solution".
    assert stp.KINDS["S"] == ("decision",) and node(st, "S:decision/1")["type"] == "decision"
    assert mc.Registry().get("stp").data["modules"]["S"]["name"] == "Solution"
    # 2. The four stances.
    assert stp.STANCES == ("observed", "given", "assumed", "derived")
    # 3. Only figures written in digits are checked against the run: words are prose, and there is no cites list.
    d = node(st, "S:decision/1")
    d["because"] = "It pays for itself ninety-nine times in a hundred, says the baker."
    assert "because-from-run" not in lint(st).checks()
    d["because"] = "It pays for itself 99% of the time."
    assert "because-from-run" in lint(st).checks()
    assert "cites" not in stp.REQUIRED["decision"] and "cites" not in mc.Registry().get("stp").kind("S", "decision")[
        "checked"]


# ---------------------------------------------------------------------------------------------------- lane XQ
# Two rules of 18.9 the tools kept and the lint did not: `observed` on an estimate, and the decision's dates.

def test_an_observed_estimate_is_fitted_from_cited_data_or_the_lint_says_what_to_do():
    st = fresh()
    e = node(st, "E:estimate/demand")
    e["stance"] = "observed"                                # a range the person gave, marked observed
    found = [f for f in lint(st, beside=False).findings if f.check == "figure-cited"]
    assert [(f.severity, f.item, f.field, f.message) for f in found] == [
        ("warning", "E:estimate/demand", "stance", "E:estimate/demand is marked observed, but its figures are a range, "
         "not fitted from data: mark it given, or cite the data it is fitted from.")]
    for k in ("low", "mid", "high"):
        del e[k]
    e["data"] = [205, 230, 244, 251, 260, 268, 281, 300, 322]
    found = [f for f in lint(st, beside=False).findings if f.check == "figure-cited"]
    assert [f.message for f in found] == ["E:estimate/demand is marked observed, but it cites no data (from: "
                                          "{source, where}): mark it given, or cite the data it is fitted from."]
    assert found[0].severity == "warning"
    e["from"] = {"source": "the till rolls, 2026", "where": "nine Saturdays"}
    assert "figure-cited" not in lint(st, beside=False).checks()
    e["from"] = {"source": "the till rolls, 2026"}          # a source without where is not a citation
    assert "figure-cited" in lint(st, beside=False).checks()
    e["stance"] = "given"                                   # data the person gives is given, and needs no citation
    del e["from"]
    assert "figure-cited" not in lint(st, beside=False).checks()


def test_an_estimates_from_in_neither_form_is_an_error():
    """Lane XR: an estimate cites its data as a quantity cites a figure; a `from` in neither form is an error, whatever
    the stance (the tools refuse it with the same sentence)."""
    st = fresh()
    e = node(st, "E:estimate/demand")
    e["from"] = {"guess": "the baker"}
    found = [f for f in lint(st, beside=False).findings if f.check == "figure-cited"]
    assert [(f.severity, f.item, f.field, f.message) for f in found] == [
        ("error", "E:estimate/demand", "from", "An estimate cites the data it is fitted from as {source, where} or "
         "{ref, field}; E:estimate/demand's from is neither.")]
    for good in ({"source": "the till rolls, 2026", "where": "nine Saturdays"},
                 {"ref": "ref:atom/bakery//till", "field": "loaves"}):
        e["from"] = good
        assert stp.cites(good) and "figure-cited" not in lint(st, beside=False).checks()
    assert not stp.cites({"source": " ", "where": "p. 4"}) and not stp.cites("the till")


@pytest.mark.parametrize("on, at, said", [
    ("2026-12-17", "2026-12-17T19:00:00Z", []),
    ("2017-10", "2017-11-02", []),                          # a month, and a day settled after it
    ("2017-10", "2017-10", []),
    ("2017-10", "2017-10-05", []),                          # inside the month it was made: not before it
    ("2017-10-05", "2017-10", []),
    ("2017-13", "2017-11-02", [("error", "on", "S:decision/1's on is a date, written YYYY-MM-DD (or YYYY-MM when only "
                                               "the month is known); '2017-13' is not.")]),
    ("2017-02-30", "2017-11-02", [("error", "on", "S:decision/1's on is a date, written YYYY-MM-DD (or YYYY-MM when "
                                                  "only the month is known); '2017-02-30' is not.")]),
    ("2026-12-17T19:00:00Z", "2026-12-17T19:00:00Z", [("error", "on", "S:decision/1's on is a date, written YYYY-MM-DD "
                                                                      "(or YYYY-MM when only the month is known); "
                                                                      "'2026-12-17T19:00:00Z' is not.")]),
    ("2017-10-05", "last week", [("error", "settled.at", "S:decision/1's settled.at is the clock's "
                                                         "YYYY-MM-DDTHH:MM:SSZ, or YYYY-MM-DD (or YYYY-MM when only "
                                                         "the month is known); 'last week' is not.")]),
    ("2017-10-05", "2017-09-30", [("error", "settled.at", "S:decision/1 is settled at 2017-09-30, before it was made "
                                                          "(2017-10-05).")]),
    ("2017-10", "2017-09", [("error", "settled.at", "S:decision/1 is settled at 2017-09, before it was made "
                                                    "(2017-10).")]),
    ("2099-01-02", "2099-01-03T08:00:00Z", [
        ("warning", "on", "S:decision/1's on is 2099-01-02, which is after today (2026-12-18): a decision is dated "
                          "when it was made."),
        ("warning", "settled.at", "S:decision/1's settled.at is 2099-01-03T08:00:00Z, which is after now "
                                  "(2026-12-18T02:00:00Z): a settling is dated when it was made.")]),
    ("2026-12", "2026-12-18", []),                          # this month, and today: not after today
])
def test_the_lint_holds_a_decisions_dates_as_the_tools_do(monkeypatch, on, at, said):
    monkeypatch.setattr(stp, "_now", lambda: "2026-12-18T02:00:00Z")
    st = fresh()
    d = node(st, "S:decision/1")
    d["on"], d["settled"]["at"] = on, at
    found = [(f.severity, f.field, f.message) for f in lint(st).findings if f.check == "decision-shape"]
    assert found == said
    # what the lint refuses as an error, the tools refuse too (lane XP's past_date), in the same words
    at_ = stp_ops.Beside("bakery.stp.cosm", now="2026-12-18T02:00:00Z")
    for sev, fld, msg in said:
        if sev == "error" and fld == "on":
            with pytest.raises(stp.StpError, match="is a date, written YYYY-MM-DD"):
                stp_ops.past_date(on, at_, "The decision's date (on)")


def test_a_date_written_unquoted_is_read_as_the_date_it_is():
    text = BAKERY.read_text(encoding="utf-8")
    assert "  'on': '2026-12-17'\n" in text
    st = stp.loads(text.replace("  'on': '2026-12-17'\n", "  'on': 2026-12-17\n"))
    assert "decision-shape" not in lint(st).checks()


# ---------------------------------------------------------------------------------------------------- lane XS

_CITED = {"ref": "ref:atom/meadow//M:pricebook/ledger", "field": "rates.0.value"}
_READ = {"value": 4.5, "etag": "0123456789abcdef", "at": "2026-12-17T18:00:00Z"}


def _cite_the_price(st, at):
    st.header["company"] = {"atom": "atom/meadow", "holotype": "holotype/meadow"}
    return stp_ops.set_quantity(st, at, ref="price", from_=dict(_CITED), read=dict(_READ), stance="given")


def test_citing_a_company_figure_on_a_problem_with_a_run_writes_with_the_out_of_date_warnings(tmp_path):
    """Lane XS (Comprise's lane CR, item 5): a run made before a figure was cited is out of date, not unpinned. The
    citation writes, and the lint says only that the run and the decision on it are out of date."""
    for f in HERE.glob("bakery.*"):
        (tmp_path / f.name).write_bytes(f.read_bytes())
    p = tmp_path / "bakery.stp.cosm"
    stp_ops.apply(p, _cite_the_price)                     # refused before: "R:run/1 must pin E:quantity/price's ..."
    rep = lint(stp.load(p))
    assert [(f.severity, f.check, f.item) for f in rep.findings] == [
        ("warning", "run-current", "R:run/1"), ("warning", "decision-current", "S:decision/1")]
    assert (tmp_path / "bakery.SIPmath").read_bytes() == LIB     # a cited quantity leaves the library as it was
    assert (tmp_path / "bakery.girraph").read_bytes() == MAP


def test_a_current_run_must_pin_each_company_figure():
    st = fresh()
    st.header["company"] = {"atom": "atom/meadow", "holotype": "holotype/meadow"}
    q = node(st, "E:quantity/price")
    q.pop("value", None)
    q.update({"from": dict(_CITED), "read": dict(_READ)})
    r = node(st, "R:run/1")
    r["read"]["model"] = stp.model_digest(st)               # a run made after the citation, without its pin
    found = [f for f in lint(st).findings if f.check == "run-pinned"]
    assert [(f.severity, f.item, f.field, f.message) for f in found] == [
        ("error", "R:run/1", "read.company.E:quantity/price", "R:run/1 must pin E:quantity/price's value and etag: "
         "read.company.E:quantity/price.")]
    r["read"]["company"] = {"E:quantity/price": dict(_READ)}
    assert "run-pinned" not in lint(st).checks()
    r["read"]["model"] = "0" * 64                           # out of date: the other pins still hold, the company's not
    del r["read"]["company"]
    rep = lint(st)
    assert "run-current" in rep.checks() and "run-pinned" not in rep.checks()
    del r["read"]["library"]                                # a pin every run was made with is held on an old run too
    assert [f.field for f in lint(st).findings if f.check == "run-pinned"] == ["read.library"]


@pytest.mark.parametrize("header, ref, said", [
    (None, "ref:atom/meadow//till", "E:estimate/demand cites the company, but the header names none."),
    ({"atom": "atom/meadow"}, "ref:atom/orchard//till", "ref:atom/orchard//till cites atom/orchard, but the header's "
                                                        "company is atom/meadow."),
    ({"atom": "atom/meadow"}, "atom/meadow//till", "atom/meadow//till is not a company reference: write "
                                                   "ref:atom/<slug>//<id>."),
    ({"atom": "atom/meadow"}, "ref:atom/meadow//till", None),
])
def test_an_estimates_company_reference_is_held_as_a_quantitys_is(header, ref, said):
    st = fresh()
    if header is not None:
        st.header["company"] = header
    e = node(st, "E:estimate/demand")
    for k in ("low", "mid", "high"):
        del e[k]
    e["data"] = [205, 230, 244, 251, 260, 268, 281, 300, 322]
    e["from"] = {"ref": ref, "field": "loaves"}
    found = [f for f in lint(st, beside=False).findings if f.check == "company-ref"]
    assert [(f.severity, f.item, f.field, f.message) for f in found] == (
        [] if said is None else [("error", "E:estimate/demand", "from.ref", said)])


# ---------------------------------------------------------------------------------------------------- lane X4

_AROUND = {"ref": "ref:atom/meadow//M:pricebook/ledger", "field": "loaves.0.value",
           "read": {"value": 250, "etag": "fedcba9876543210", "at": "2026-12-18T09:00:00Z"}}


def _copy(tmp_path: Path) -> Path:
    for f in HERE.glob("bakery.*"):
        (tmp_path / f.name).write_bytes(f.read_bytes())
    return tmp_path / "bakery.stp.cosm"


def _propose_around(st, at, around=None, **kw):
    st.header["company"] = {"atom": "atom/meadow", "holotype": "holotype/meadow"}
    return stp_ops.set_estimate(st, at, of="demand", low=200, mid=250, high=300, floor=0,
                                around=copy.deepcopy(_AROUND) if around is None else around, **kw)


def test_a_range_proposed_around_one_figure_cites_it_and_stays_assumed_until_accepted(tmp_path):
    """C22: `around` names the one figure a range is proposed around; with no stance the range is assumed, and
    accepting it (stance given) keeps the citation. The file lints with no error."""
    p = _copy(tmp_path)
    stp_ops.apply(p, _propose_around)
    e = node(stp.load(p), "E:estimate/demand")
    assert e["around"] == _AROUND and e["stance"] == "assumed" and "from" not in e
    assert e["given"]["by"] == stp_ops.PROPOSER
    assert stp_ops.unread(stp.load(p)) == []
    stp_ops.apply(p, lambda st, at: stp_ops.set_estimate(st, at, of="demand", stance="given", by="the baker"))
    st = stp.load(p)
    e = node(st, "E:estimate/demand")
    assert e["stance"] == "given" and e["around"] == _AROUND
    assert lint(st).errors == []
    # a published figure: {source, where} with its value
    stp_ops.apply(p, lambda st, at: _propose_around(st, at, around={"source": "Bakers' survey 2025",
                                                                     "where": "table 3", "value": 250}))
    assert lint(stp.load(p)).errors == []


@pytest.mark.parametrize("kw, said", [
    (dict(stance="observed"), stp.around_observed("E:estimate/demand")),
    (dict(around={"field": "loaves"}), stp.around_neither("E:estimate/demand")),
])
def test_around_is_refused_when_observed_or_in_neither_form(tmp_path, kw, said):
    p = _copy(tmp_path)
    with pytest.raises(stp.StpError) as e:
        stp_ops.apply(p, lambda st, at: _propose_around(st, at, **kw))
    assert str(e.value) == said
    assert p.read_bytes() == (HERE / "bakery.stp.cosm").read_bytes()


def test_around_is_refused_with_data_and_with_from(tmp_path):
    p = _copy(tmp_path)

    def data(st, at, **kw):
        st.header["company"] = {"atom": "atom/meadow"}
        return stp_ops.set_estimate(st, at, of="demand", data=[205, 230, 244, 251, 260], **kw)
    with pytest.raises(stp.StpError, match="fitted from data, and around goes with a range"):
        stp_ops.apply(p, lambda st, at: data(st, at, around=copy.deepcopy(_AROUND)))
    with pytest.raises(stp.StpError, match="has both from and around"):
        stp_ops.apply(p, lambda st, at: data(st, at, around=copy.deepcopy(_AROUND),
                                             from_={"source": "till", "where": "2025"}))
    stp_ops.apply(p, lambda st, at: data(st, at, from_={"source": "till", "where": "2025"}))
    with pytest.raises(stp.StpError, match="fitted from data, and around goes with a range"):
        stp_ops.apply(p, lambda st, at: stp_ops.set_estimate(st, at, of="demand", around=copy.deepcopy(_AROUND)))
    # a range proposed around the figure in place of the data drops the data and their from
    stp_ops.apply(p, _propose_around)
    e = node(stp.load(p), "E:estimate/demand")
    assert "data" not in e and "from" not in e and e["around"] == _AROUND
    # data given in place of the range drop around
    stp_ops.apply(p, lambda st, at: data(st, at))
    assert "around" not in node(stp.load(p), "E:estimate/demand")


def test_the_lint_holds_around_as_the_operations_do():
    st = fresh()
    st.header["company"] = {"atom": "atom/meadow"}
    e = node(st, "E:estimate/demand")
    e["around"] = copy.deepcopy(_AROUND)
    e["stance"] = "assumed"
    assert [f for f in lint(st, beside=False).findings if f.check in ("figure-cited", "company-ref")] == []
    e["stance"] = "observed"
    assert [(f.severity, f.field, f.message) for f in lint(st, beside=False).findings if f.check == "figure-cited"] \
        == [("error", "stance", stp.around_observed("E:estimate/demand"))]
    e["stance"] = "given"
    e["from"] = {"source": "till", "where": "2025"}
    assert stp.around_with_from("E:estimate/demand") in [f.message for f in lint(st, beside=False).errors]
    del e["from"]
    del e["around"]["read"]
    assert [(f.check, f.field) for f in lint(st, beside=False).errors] == [("company-ref", "around.read")]
    e["around"] = {"ref": "ref:atom/orchard//till", "field": "x", "read": dict(_AROUND["read"])}
    assert [(f.check, f.field) for f in lint(st, beside=False).errors] == [("company-ref", "around.ref")]
    e["around"] = {"source": "survey", "where": "table 3"}
    assert [(f.check, f.field) for f in lint(st, beside=False).errors] == [("figure-cited", "around.value")]
    for k in ("low", "mid", "high"):
        del e[k]
    e["data"] = [205, 230, 244, 251, 260]
    e["around"]["value"] = 250
    assert [f.message for f in lint(st, beside=False).errors] == [stp.around_with_data("E:estimate/demand")]


def test_a_run_pins_the_figure_a_range_is_around_and_goes_out_of_date_when_it_moves(tmp_path):
    """C22: the figure is read again on each run: the run pins it as it pins a quantity's company figure, and a
    figure read again as another value leaves the run out of date."""
    p = _copy(tmp_path)
    stp_ops.apply(p, _propose_around)
    stp_ops.apply(p, lambda st, at: stp_ops.run_stp(st, at))
    st = stp.load(p)
    r = node(st, "R:run/2")
    assert r["read"]["company"] == {"E:estimate/demand": _AROUND["read"]}
    assert stp.run_stale(st, r) == []
    assert "R:run/2" not in {f.item for f in lint(st).findings}
    moved = copy.deepcopy(_AROUND)
    moved["read"].update(value=260, etag="0000000000000001")
    stp_ops.apply(p, lambda st, at: _propose_around(st, at, around=moved))
    st = stp.load(p)
    assert "the company figure of E:estimate/demand" in stp.run_stale(st, node(st, "R:run/2"))
    # a current run without the pin is refused by run-pinned, as a quantity's is
    st = stp.load(p)
    r = node(st, "R:run/2")
    r["read"]["model"] = stp.model_digest(st)
    r["read"]["company"] = {}
    assert [(f.check, f.field) for f in lint(st).errors] == [("run-pinned", "read.company.E:estimate/demand")]


def test_renaming_an_option_leaves_the_run_current_and_anything_else_does_not(tmp_path):
    """C21: an option's name and short are not part of what a run pins. A run pinned in the legacy form (names
    counted) is pinned again in the new form by the rename, so the fixture's run stays current; its results are
    keyed by the option's id and still agree with the trials."""
    p = _copy(tmp_path)
    before = stp.load(p)
    assert stp.run_stale(before, node(before, "R:run/1")) == []
    stp_ops.apply(p, lambda st, at: stp_ops.update_option(st, at, id="second-batch", name="Bake again at nine",
                                                          short="Second batch"))
    st = stp.load(p)
    r = node(st, "R:run/1")
    assert r["read"]["model"] == stp.model_digest(st) == stp.model_digest(before)
    assert r["results"] == node(before, "R:run/1")["results"]
    rep = lint(st)
    assert rep.findings == [] and "run-recomputes" not in rep.not_run, [str(f) for f in rep.findings]
    assert stp.run_stale(st, r) == []
    stp_ops.apply(p, lambda st, at: stp_ops.update_option(st, at, id="second-batch", short=""))
    assert stp.run_stale(stp.load(p), node(stp.load(p), "R:run/1")) == []
    stp_ops.apply(p, lambda st, at: stp_ops.update_option(st, at, id="second-batch", summary="A later shift."))
    st = stp.load(p)
    assert stp.run_stale(st, node(st, "R:run/1")) == ["an option, quantity, estimate, link or passmark changed"]


def test_a_legacy_pin_still_marks_a_rename_made_outside_the_operations():
    st = fresh()
    r = node(st, "R:run/1")
    assert r["read"]["model"] == stp.model_digest(st, legacy=True) != stp.model_digest(st)
    node(st, "O:option/second-batch")["name"] = "Renamed by hand"
    assert stp.run_stale(st, r)                              # the legacy form counted names
    r["read"]["model"] = stp.model_digest(st)
    node(st, "O:option/second-batch")["name"] = "Renamed again"
    assert stp.run_stale(st, r) == []


def _options_only(tmp_path: Path) -> Path:
    (tmp_path / "bakery.girraph").write_bytes(MAP)
    p = tmp_path / "bakery.stp.cosm"
    stp_ops.apply(p, lambda st, at: stp_ops.add_option(stp_ops.confirm_map(st, at).st, at, id="as-it-is",
                                                       name="As it is", summary="Bake as now.", baseline=True,
                                                       takes="p1"), map_name="bakery.girraph")
    stp_ops.apply(p, lambda st, at: stp_ops.add_option(st, at, id="second-batch", name="Second batch",
                                                       summary="A later shift.", takes="p2", leaves="a4, q2"))
    stp_ops.apply(p, lambda st, at: stp_ops.add_option(st, at, id="bigger-oven", name="Bigger oven",
                                                       summary="One big bake.", takes="p3", leaves="a6"))
    return p


def test_a_merge_of_options_that_disagree_names_each_issue_and_waits_for_the_winner(tmp_path):
    """C20: a merge of two options that take different positions on one issue is refused until the caller says
    which position wins there; the refusal names the issue and both positions, in words and as data."""
    p = _options_only(tmp_path)
    before = p.read_bytes()
    with pytest.raises(stp_ops.MergeRefused) as e:
        stp_ops.apply(p, lambda st, at: stp_ops.merge_options(st, at, id="bigger-oven", into="second-batch"))
    assert e.value.disagree == [{"issue": "map#q1", "positions": {"O:option/second-batch": "map#p2",
                                                                 "O:option/bigger-oven": "map#p3"}}]
    assert str(e.value) == ("O:option/second-batch and O:option/bigger-oven disagree: on map#q1, O:option/second-batch "
                            "takes map#p2 and O:option/bigger-oven takes map#p3. Say which position the merged option "
                            "takes on each (wins, as q1: p2).")
    assert p.read_bytes() == before
    for wins, said in (({"q2": "p3"}, "map#q2 is not an issue"), ({"q1": "p1"}, "map#p1 is neither")):
        with pytest.raises(stp.StpError, match=said):
            stp_ops.apply(p, lambda st, at: stp_ops.merge_options(st, at, id="bigger-oven", into="second-batch",
                                                                  wins=wins))
    with pytest.raises(stp.StpError, match="is the baseline"):
        stp_ops.apply(p, lambda st, at: stp_ops.merge_options(st, at, id="as-it-is", into="second-batch"))
    r = stp_ops.apply(p, lambda st, at: stp_ops.merge_options(st, at, id="bigger-oven", into="second-batch",
                                                              wins="q1: p3"))
    st = stp.load(p)
    assert st.item("O:option/bigger-oven") is None and r.change.removed == ["O:option/bigger-oven"]
    o = node(st, "O:option/second-batch")
    assert o["takes"] == ["map#p3"] and o["leaves"] == ["map#a4", "map#q2", "map#a6"]
    assert lint(st).errors == []


def test_a_merge_that_agrees_needs_no_winner_and_drops_an_issue_it_now_answers(tmp_path):
    p = _options_only(tmp_path)
    stp_ops.apply(p, lambda st, at: stp_ops.update_option(st, at, id="bigger-oven", takes="", leaves="q1, a6"))
    stp_ops.apply(p, lambda st, at: stp_ops.merge_options(st, at, id="bigger-oven", into="second-batch"))
    o = node(stp.load(p), "O:option/second-batch")
    assert o["takes"] == ["map#p2"] and o["leaves"] == ["map#a4", "map#q2", "map#a6"]     # q1 it answers, with p2
