"""The agent's Solution To Problem tools (lane ST, 0.9.4): the names lane PM gates, every tool, the person's yes on
removing and settling, the write_file refusal, the change signal, and the bakery problem carried from a confirmed map
to solved through the tools alone, linting clean after every step, to the fixture's own model and run figures.

Each test copies the fixture (tests/fixtures/stp/bakery.*) into a temporary project; the clock is held at the
fixture's day.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pytest

from enough import change_signal, girraph, sipmath, stp, stp_ops, stp_tools, tools

FIX = Path(__file__).parent / "fixtures" / "stp"
REL = "plans/bakery.stp.cosm"
NAMES = ("read_stp", "add_option", "update_option", "set_quantity", "set_estimate", "link_quantities",
         "set_passmark", "run_stp", "record_decision", "settle_decision", "remove_stp_item")

#: The bakery problem, from its confirmed map to solved, as tool calls (name, parameters). The order is the one a
#: careful agent keeps: the baseline first, quantities before the options' sets name them, a derived quantity marked
#: derived once an option sets it.
BAKERY: list[tuple[str, dict[str, str]]] = [
    ("add_option", dict(confirmed="yes", by="the baker", id="as-it-is", name="As it is",
                        summary="Bake what the one oven bakes now, before six.", baseline="yes", takes="p1",
                        leaves="a2")),
    ("add_option", dict(id="second-batch", name="Bake a second batch at nine",
                        summary="A baker on a later shift bakes a second batch while the oven is free.", takes="p2",
                        leaves="a4")),
    ("add_option", dict(id="bigger-oven", name="Buy a bigger oven",
                        summary="One bake makes enough for the day; the oven is kept eight years.", takes="map#p3",
                        leaves="map#a6")),
    ("set_quantity", dict(symbol="demand", name="Loaves people would buy in a day if there were enough", unit="count",
                          answers="q2")),
    ("set_quantity", dict(symbol="capacity", name="Loaves the oven bakes in a day now", unit="count", value="200")),
    ("set_quantity", dict(symbol="price", name="Price of a loaf", unit="USD", value="4.5")),
    ("set_quantity", dict(symbol="margin", name="Share of a loaf's price kept after flour, power and wrapping",
                          unit="share", value="0.4")),
    ("set_quantity", dict(symbol="extra", name="Loaves an option adds to a day's baking", unit="count", answers="q3")),
    ("set_quantity", dict(symbol="wages", name="A second baker's wages for the year", unit="USD")),
    ("set_quantity", dict(symbol="oven_price", name="Price of the bigger oven", unit="USD")),
    ("set_quantity", dict(symbol="oven_power", name="Extra power the bigger oven uses in a year", unit="USD")),
    ("set_quantity", dict(symbol="cost", name="What the option costs in the year", unit="USD",
                          says="Each option sets it; as it is, it is zero.")),
    ("set_quantity", dict(symbol="sold", name="Loaves sold in a day", unit="count",
                          formula="sold = min(demand, capacity + extra)")),
    ("set_quantity", dict(symbol="turned_away", name="People turned away without bread in a day", unit="count",
                          outcome="yes", formula="turned_away = demand - sold")),
    ("set_quantity", dict(symbol="gain", name="Gain over leaving it as it is, in the year", unit="USD", outcome="yes",
                          says="The bakery opens 360 days a year.",
                          formula="gain = (sold - min(demand, capacity)) * price * margin * 360 - cost")),
    ("update_option", dict(id="as-it-is", sets="extra = 0; cost = 0")),
    ("update_option", dict(id="second-batch", sets="cost = wages")),
    ("update_option", dict(id="bigger-oven", sets="cost = oven_price / 8 + oven_power")),
    ("set_quantity", dict(id="cost", stance="derived")),
    ("set_estimate", dict(of="demand", low="190", mid="250", high="340", floor="0", by="the baker")),
    ("set_estimate", dict(of="extra", under="second-batch", id="extra-second", low="50", mid="80", high="100",
                          floor="0", ceiling="120", by="the baker")),
    ("set_estimate", dict(of="extra", under="bigger-oven", id="extra-oven", low="90", mid="130", high="160",
                          floor="0", ceiling="200", by="the baker")),
    ("set_estimate", dict(of="wages", under="second-batch", id="wages", low="14,000", mid="18000", high="24000",
                          floor="0", stance="assumed")),
    ("set_estimate", dict(of="oven_price", under="bigger-oven", id="oven-price", low="18000", mid="25000",
                          high="40000", floor="0", by="the baker")),
    ("set_estimate", dict(of="oven_power", under="bigger-oven", id="oven-power", low="700", mid="1200", high="2000",
                          floor="0", by="the baker")),
    ("link_quantities", dict(between="oven-price, oven-power", strength="medium", id="oven-price-and-power",
                             says="A bigger oven costs more to buy and more to run.")),
    ("set_passmark", dict(id="pays", name="The option pays for itself within the year", of="gain",
                          test="gain >= 0")),
    ("set_passmark", dict(id="few-away", name="No more than twenty people a day go away without bread",
                          of="turned_away", test="turned_away <= 20")),
    ("run_stp", {}),
    ("record_decision", dict(chose="second-batch", name="Bake a second batch", by="the baker", review="2027-03",
                             because="The bigger oven is likelier to pass both marks (81% and 91%), but it is a large "
                                     "sum to find now. A second batch keeps the people turned away to twenty or fewer "
                                     "about 8 in 10 days and pays for itself 66% of the time, and it can stop after a "
                                     "month if it does not work.",
                             would_change="wages: The wages are a proposal nobody has checked; ask what a later "
                                          "shift pays.\nE:quantity/demand: Count the people who leave without bread "
                                          "for two weeks first.")),
    ("settle_decision", dict(confirmed="yes", by="the baker")),
]


def call(tool_name: str, path: str | None = None, /, **extra: str) -> tools.ToolCall:
    return tools.ToolCall(name=tool_name, path=path, content=None, command=None, url=None, extra=extra, raw="",
                          span=(0, 0))


def tool(project: Path, tool_name: str, rel: str = REL, /, **extra: str) -> tools.ToolResult:
    return tools._DISPATCH[tool_name](project, call(tool_name, rel, **extra))


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(stp_ops, "_clock", lambda: datetime(2026, 12, 17, 18, 30, tzinfo=timezone.utc))


def make(tmp_path: Path, *, whole: bool = True) -> Path:
    """A project holding the bakery's map, and (whole) its problem and library."""
    (tmp_path / "plans").mkdir()
    for name in ("bakery.girraph",) + (("bakery.stp.cosm", "bakery.SIPmath") if whole else ()):
        shutil.copy(FIX / name, tmp_path / "plans" / name)
    return tmp_path


def lint(project: Path, rel: str = REL) -> stp.Report:
    return stp.lint(stp.load(project / rel))


def carry(project: Path, steps=BAKERY) -> list[tools.ToolResult]:
    out = []
    for name, params in steps:
        r = tool(project, name, **params)
        assert r.ok, (name, params, r.body)
        rep = lint(project)
        assert rep.errors == [], (name, [str(f) for f in rep.errors])
        out.append(r)
    return out


# ---------------------------------------------------------------------------------------------------- the names

def test_the_names_lane_pm_gates_are_pinned_and_every_one_is_dispatched():
    assert stp_tools.STP_TOOL_NAMES == NAMES
    for name in NAMES:
        assert tools._DISPATCH[name] is stp_tools._RUNNERS[name], name
        assert tools._TRACE_TOGGLE[name] == "trace_log_enabled", name
    # Every tool but the open patch declares its parameters for Gemma's native form, as the girraph ops do.
    assert set(NAMES) - set(tools._NATIVE_PARAMS) == {"update_option"}
    assert tools._NATIVE_PARAMS["remove_stp_item"] == frozenset({"path", "id", "into", "wins", "confirmed"})
    stp_tools.register()                                       # idempotent
    assert tools._DISPATCH["read_stp"] is stp_tools.run_read_stp


def test_the_guide_for_the_prompt_names_every_tool_in_calls_the_parser_reads():
    import re
    calls = tools.parse_tool_calls(stp_tools.GUIDE)
    assert [c.name for c in calls] == list(NAMES)
    for m in re.finditer(r'<tool name="([a-z_]+)">(.*?)</tool>', stp_tools.GUIDE, re.DOTALL):
        tags = set(re.findall(r"<([a-zA-Z_][\w-]*)>", m.group(2)))
        if m.group(1) in tools._NATIVE_PARAMS:
            assert tags <= tools._NATIVE_PARAMS[m.group(1)], (m.group(1), tags)


def test_a_native_call_reaches_the_tool(tmp_path: Path):
    calls = tools.parse_tool_calls("<|tool_call>call:read_stp{path:plans/bakery.stp.cosm,stage:run}<tool_call|>")
    assert [(c.name, c.path, c.extra) for c in calls] == [("read_stp", REL, {"stage": "run"})]


# ---------------------------------------------------------------------------------------------------- reading

def test_read_stp_short_by_stage_and_one_item(tmp_path: Path):
    p = make(tmp_path)
    r = tool(p, "read_stp")
    assert r.ok and r.body.startswith(f"{REL}: Selling out of bread by ten — stage solved, solution "
                                      f"O:option/second-batch")
    assert "confirmed 2026-12-17T18:00:00Z by the baker" in r.body
    assert "O:option/as-it-is [baseline]  As it is" in r.body
    assert "E:estimate/wages  of E:quantity/wages under O:option/second-batch: 14000 / 18000 / 24000 (10/50/90), " \
           "floor 0 — assumed by probability-manager, stream 4" in r.body
    assert "lint: 0 errors, 0 warnings" in r.body
    run = tool(p, "read_stp", stage="run").body
    assert "R:run/1  2026-12-17T18:30:00Z, 1000 trials — current" in run
    assert "O:option/second-batch: pays 66%, few-away 76%" in run         # shown as on screen: 0.656, 0.765
    assert "options (" not in run and "quantitys" not in run
    one = tool(p, "read_stp", item="E:link/oven-price-and-power").body
    assert one.startswith("- id: E:link/oven-price-and-power\n  type: link\n")
    assert not tool(p, "read_stp", stage="later").ok
    assert not tool(p, "read_stp", item="E:link/none").ok
    assert "not a .stp.cosm problem" in tool(p, "read_stp", "plans/bakery.girraph").body
    assert "error" in tool(p, "read_stp", "plans/none.stp.cosm").body


def test_write_file_refuses_a_problem_and_its_library(tmp_path: Path):
    p = make(tmp_path)
    before = (p / REL).read_bytes()
    for rel in (REL, "plans/bakery.SIPmath", "plans/new.stp.cosm"):
        r = tools.run_write_file(p, tools.ToolCall("write_file", rel, "clobber", None, None, {}, "", (0, 0)))
        assert not r.ok and r.body == stp_tools.WRITE_REFUSAL, rel
    assert (p / REL).read_bytes() == before and not (p / "plans/new.stp.cosm").exists()


# ---------------------------------------------------------------------------------------------------- the whole way

def test_the_bakery_from_a_confirmed_map_to_solved_through_the_tools_alone(tmp_path: Path):
    p = make(tmp_path, whole=False)
    results = carry(p)
    assert "made bakery.stp.cosm and confirmed the map" in results[0].body
    st = stp.load(p / REL)
    fx = stp.load(FIX / "bakery.stp.cosm")
    assert st.header["stage"] == "solved" and st.header["solution"] == "O:option/second-batch"
    assert st.header["map"]["confirmed"]["sha256"] == fx.header["map"]["confirmed"]["sha256"]
    # The same model as the fixture's, item for item, so the same library figures and the same run.
    assert stp.model_digest(st) == stp.model_digest(fx)
    assert st.item("R:run/1")["results"] == fx.item("R:run/1")["results"]
    # The fixture pinned the legacy form (names counted); a run made now pins the form without names (C21).
    assert fx.item("R:run/1")["read"]["model"] == stp.model_digest(fx, legacy=True)
    assert st.item("R:run/1")["read"]["model"] == stp.model_digest(st)
    assert st.item("R:run/1")["assumed"] == ["E:estimate/wages"]
    import json
    assert json.loads((p / "plans/bakery.SIPmath").read_text())["sips"] == \
        json.loads((FIX / "bakery.SIPmath").read_text())["sips"]
    d = st.item("S:decision/1")
    assert d["over"] == ["O:option/as-it-is", "O:option/bigger-oven"] and d["run"] == "R:run/1"
    assert [w["quantity"] for w in d["would-change"]] == ["E:quantity/wages", "E:quantity/demand"]
    assert d["settled"] == {"by": "the baker", "at": "2026-12-17T18:30:00Z"}
    # Worth asking next: read from the trials, its method named in the record.
    wa = st.item("R:run/1")["worth-asking"]
    assert wa["method"] == stp_ops.WORTH_METHOD and set(wa["passmarks"]) == {"E:passmark/pays", "E:passmark/few-away"}
    # The bigger oven passes at least as often as any other option in every tenth of every estimate: nothing is
    # worth asking (a tie in a tenth is not a change of leader).
    assert wa == {"method": "tenths 1", "passmarks": {"E:passmark/pays": [], "E:passmark/few-away": []}}
    assert "the trials took" in results[-3].body
    # Every write sent the change signal, with the sha256 of the bytes it wrote.
    last = results[-1].side_effects[change_signal.EVENT]
    assert last == {"path": REL, "kind": "stp", "source": "agent",
                    "sha256": stp_ops.sha((p / REL).read_bytes())}
    assert all(change_signal.EVENT in r.side_effects for r in results)
    assert stp.lint(st).findings == []


# ---------------------------------------------------------------------------------------------------- the doors

def test_options_open_only_with_the_persons_yes_on_the_map(tmp_path: Path):
    p = make(tmp_path, whole=False)
    r = tool(p, "add_option", name="As it is", summary="As now.", baseline="yes")
    assert not r.ok and "confirmed the map" in r.body and not (p / REL).exists()
    # The first option is "as it is", the baseline: the lint's own sentence refuses another, and nothing is made.
    r = tool(p, "add_option", confirmed="yes", name="Buy a bigger oven", summary="One bake.")
    assert not r.ok and 'The options need "as it is", the one that keeps things as they are, marked baseline: true.' in r.body
    assert not (p / REL).exists()
    # A position not on the map is refused by the map's own check.
    r = tool(p, "add_option", confirmed="yes", name="As it is", summary="As now.", baseline="yes", takes="p9")
    assert not r.ok and "map#p9, which is not a position of the map" in r.body
    r = tool(p, "add_option", confirmed="yes", name="As it is", summary="As now.", baseline="yes", takes="p1")
    assert r.ok, r.body
    assert stp.load(p / REL).header["map"]["confirmed"]["by"] == "the person"
    r = tool(p, "add_option", name="Both at once", summary="Two positions.", takes="p2, p3")
    assert not r.ok and "Two positions on one issue are two options." in r.body


def test_a_map_changed_since_it_was_confirmed_is_confirmed_again_on_the_persons_yes(tmp_path: Path):
    p = make(tmp_path)
    m = p / "plans/bakery.girraph"
    with girraph.path_lock(m):
        g = girraph.load(m)
        girraph.add_node(g, type="note", label="The baker's sister could help", parent="p2")
        girraph.save(m, g)
    assert "map-moved" in lint(p).checks()
    r = tool(p, "update_option", id="second-batch", summary="A baker on a later shift bakes a second batch.",
             confirmed="yes", by="the baker")
    assert r.ok, r.body
    assert "map-moved" not in lint(p).checks()
    assert stp.load(p / REL).header["map"]["confirmed"]["sha256"] == stp_ops.sha(m.read_bytes())


def test_removing_and_settling_ask_for_the_persons_yes(tmp_path: Path):
    p = make(tmp_path)
    before = (p / REL).read_bytes()
    r = tool(p, "remove_stp_item", id="E:link/oven-price-and-power")
    assert not r.ok and "<confirmed>yes</confirmed>" in r.body
    r = tool(p, "settle_decision", id="S:decision/1")
    assert not r.ok and "the person's own yes" in r.body
    assert (p / REL).read_bytes() == before
    r = tool(p, "remove_stp_item", id="E:link/oven-price-and-power", confirmed="yes")
    assert r.ok and "removed E:link/oven-price-and-power" in r.body and "its id is not reused" in r.body
    # The library was made again without the link, and the run it pinned is now out of date (a warning).
    assert "links" not in (p / "plans/bakery.SIPmath").read_text()
    assert {"run-current", "decision-current"} <= lint(p).checks() and not lint(p).errors


def test_a_removal_that_leaves_an_item_naming_it_is_refused(tmp_path: Path):
    p = make(tmp_path)
    r = tool(p, "remove_stp_item", id="O:option/bigger-oven", confirmed="yes")
    assert not r.ok and "-> O:option/bigger-oven does not exist" in r.body
    r = tool(p, "remove_stp_item", id="E:quantity/sold", confirmed="yes")
    assert not r.ok and "error:" in r.body
    assert stp.load(p / REL).item("O:option/bigger-oven") is not None


def test_a_settled_decision_removed_takes_the_solution_with_it(tmp_path: Path):
    p = make(tmp_path)
    assert tool(p, "remove_stp_item", id="S:decision/1", confirmed="yes").ok
    st = stp.load(p / REL)
    assert "solution" not in st.header and st.header["stage"] == "run"
    # Nothing names S:decision/1 now, so a new decision may take its number; it rests on the latest run.
    r = tool(p, "record_decision", chose="bigger-oven", because="It is likelier to pass both marks (81% and 91%).")
    assert r.ok, r.body
    st = stp.load(p / REL)
    assert st.header["stage"] == "decision" and st.item("S:decision/1")["by"] == "the person"
    assert tool(p, "settle_decision", confirmed="yes").ok
    st = stp.load(p / REL)
    assert st.header["solution"] == "O:option/bigger-oven" and st.header["stage"] == "solved"


# ---------------------------------------------------------------------------------------------------- estimates

def test_a_lopsided_range_is_refused_with_the_fits_own_sentence(tmp_path: Path):
    p = make(tmp_path)
    before = (p / REL).read_bytes()
    r = tool(p, "set_estimate", of="demand", low="100", mid="105", high="300")
    with pytest.raises(sipmath.Refused) as fit:
        sipmath.fit_three(100, 105, 300, lower=0)              # the fixture's floor stays
    assert not r.ok and r.body == f"error: {fit.value}"
    assert "The middle figure sits too close to the low one for this range" in r.body
    r = tool(p, "set_estimate", of="demand", low="300", mid="250", high="340")
    assert not r.ok and "must rise" in r.body
    assert (p / REL).read_bytes() == before


def test_a_proposal_is_assumed_and_the_persons_acceptance_makes_it_given(tmp_path: Path):
    p = make(tmp_path)
    r = tool(p, "set_estimate", of="wages", under="second-batch", stance="given", by="the baker", low="14000",
             mid="18000", high="24000")
    assert r.ok, r.body
    e = stp.load(p / REL).item("E:estimate/wages")
    assert e["stance"] == "given" and e["given"] == {"by": "the baker", "on": "2026-12-17"} and e["var"] == 4
    r = tool(p, "set_estimate", of="demand", stance="assumed", low="180", mid="240", high="330")
    e = stp.load(p / REL).item("E:estimate/demand")
    assert e["given"]["by"] == stp_ops.PROPOSER and e["low"] == 180 and e["floor"] == 0
    assert r.ok and any("out of date" in f.message for f in lint(p).warnings)


def test_streams_are_never_reused(tmp_path: Path):
    p = make(tmp_path)
    assert tool(p, "remove_stp_item", id="R:run/1", confirmed="no").ok is False
    for iid in ("S:decision/1", "R:run/1", "E:link/oven-price-and-power", "E:estimate/oven-power"):
        assert tool(p, "remove_stp_item", id=iid, confirmed="yes").ok, iid
    st = stp.load(p / REL)
    assert st.header["next-var"] == 7
    r = tool(p, "set_estimate", of="oven_power", under="bigger-oven", low="600", mid="1100", high="1900", floor="0")
    assert r.ok, r.body
    st = stp.load(p / REL)
    e = st.item("E:estimate/oven-power-bigger-oven")
    assert e["var"] == 7 and st.header["next-var"] == 8
    assert not lint(p).errors


def test_a_link_the_links_cannot_all_hold_is_refused(tmp_path: Path):
    p = make(tmp_path)
    assert tool(p, "link_quantities", between="extra-oven, oven-price", strength="weak").ok
    r = tool(p, "link_quantities", between="extra-oven, oven-power", strength="0.9", moves="apart")
    assert not r.ok and "The links cannot all hold together; the weakest is" in r.body
    r = tool(p, "link_quantities", between="extra-oven, oven-power", strength="1.5")
    assert not r.ok and "between 0 and 1" in r.body
    r = tool(p, "link_quantities", between="extra, oven-price", strength="strong")
    assert not r.ok and "has estimates under several options" in r.body
    r = tool(p, "link_quantities", between="demand, demand", strength="weak")
    assert not r.ok and "two different estimates" in r.body


# ---------------------------------------------------------------------------------------------------- runs and decisions

def test_a_change_makes_the_run_out_of_date_and_a_new_run_is_current(tmp_path: Path):
    p = make(tmp_path)
    assert tool(p, "set_quantity", id="price", value="5").ok
    rep = lint(p)
    assert not rep.errors and {"run-current", "decision-current"} <= rep.checks()
    assert "out of date: an option, quantity, estimate, link or passmark changed" in tool(p, "read_stp",
                                                                                          stage="run").body
    r = tool(p, "run_stp", trials="500")
    assert r.ok and "ran R:run/2: 500 trials, 3 options" in r.body
    st = stp.load(p / REL)
    assert st.item("R:run/2")["trials"] == 500 and st.item("R:run/2")["read"]["streams"]["E:estimate/demand"] == 1
    assert "R:run/2" not in [f.item for f in lint(p).warnings]


def _made_elsewhere(p: Path, shift: float) -> bytes:
    """The bakery's library as another system (or an older writer) left it: every computed figure off by `shift`,
    relative, with the run pinning those bytes, as the run made there did."""
    lib = json.loads((p / "plans/bakery.SIPmath").read_text())
    for sip in lib["sips"]:
        args = sip["arguments"]
        args["aCoefficients"] = [c * (1 + shift) for c in args["aCoefficients"]]
        sip["metadata"] = {k: v * (1 + shift) if isinstance(v, float) else v for k, v in sip["metadata"].items()}
    data = (json.dumps(lib, indent=1) + "\n").encode()
    (p / "plans/bakery.SIPmath").write_bytes(data)
    cosm = p / REL
    cosm.write_text(cosm.read_text().replace(stp_ops.sha((FIX / "bakery.SIPmath").read_bytes()), stp_ops.sha(data)))
    return data


def _nothing(st: stp.Stp | None, at: stp_ops.Beside) -> stp_ops.Change:
    assert st is not None
    return stp_ops.Change(st, "nothing")


@pytest.mark.parametrize("shift", [3e-15, -3e-15, 5e-12, -1e-11])
def test_a_library_from_another_system_is_kept_and_the_run_and_decision_stay_current(tmp_path: Path, shift: float):
    p = make(tmp_path)
    data = _made_elsewhere(p, shift)
    assert not {"run-current", "decision-current"} & lint(p).checks()
    res = stp_ops.apply(p / REL, _nothing)
    assert not res.library_written and (p / "plans/bakery.SIPmath").read_bytes() == data
    assert not {"run-current", "decision-current"} & lint(p).checks()
    r = tool(p, "set_quantity", id="price", value="5")
    assert r.ok and (p / "plans/bakery.SIPmath").read_bytes() == data      # a change elsewhere keeps it too


def test_a_library_whose_figures_moved_beyond_the_last_digits_is_made_again(tmp_path: Path):
    p = make(tmp_path)
    data = _made_elsewhere(p, 1e-9)
    stp_ops.apply(p / REL, _nothing)
    assert (p / "plans/bakery.SIPmath").read_bytes() == (FIX / "bakery.SIPmath").read_bytes().replace(
        b"made for enough's tests", b"made by enough") != data
    assert {"run-current", "decision-current"} <= lint(p).checks()


#: Ranges whose coefficients differ much in size (lane XR). The bakery's coefficients are alike, so the bakery alone
#: passed a library check that compared the written coefficients with the unrounded fit at 1e-9.
UNALIKE = [
    dict(low="130,000", mid="137,000", high="144,000", floor="0"),          # 11.8, 0.023, -0.0015: the one found
    dict(low="999.9", mid="1000", high="1000.1", floor="0"),                # a very narrow spread on a floor
    dict(low="2,100,000", mid="2,500,000", high="3,400,000", floor="0"),    # millions, on a floor
    dict(low="2100000", mid="2500000", high="3400000"),                     # millions, no floor
    dict(low="0.000001", mid="0.000002", high="0.000005", floor="0"),       # near zero, on a floor
    dict(low="-0.001", mid="0.0001", high="0.002", floor="-1"),             # around zero
]


@pytest.mark.parametrize("figures", UNALIKE)
def test_a_range_with_unalike_coefficients_is_written_run_and_recomputed(tmp_path: Path, figures: dict):
    p = make(tmp_path)
    assert tool(p, "set_quantity", symbol="visitors", name="People who come in a year").ok
    r = tool(p, "set_estimate", of="visitors", by="the baker", **figures)
    assert r.ok, r.body                                      # was refused: "...does not match its figures"
    assert tool(p, "set_quantity", id="visitors", outcome="yes").ok          # so a run gives its range
    assert "library-derived" not in lint(p).checks()
    r = tool(p, "run_stp")
    assert r.ok, r.body
    st, lib = stp.load(p / REL), (p / "plans/bakery.SIPmath").read_bytes()
    assert stp.recompute(st, lib) == st.item("R:run/2")["results"]
    rep = lint(p)
    assert rep.errors == [] and not {"library-derived", "run-recomputes"} & rep.checks()
    assert "R:run/2" not in [f.item for f in rep.warnings]                  # the new run is current (R:run/1 is not)
    # Written again with nothing changed, the library is the same bytes.
    stp_ops.apply(p / REL, _nothing)
    assert (p / "plans/bakery.SIPmath").read_bytes() == lib


def test_a_run_needs_a_passmark_and_values_for_what_it_reads(tmp_path: Path):
    p = make(tmp_path, whole=False)
    carry(p, BAKERY[:3])
    r = tool(p, "run_stp")
    assert not r.ok and "no passmark cannot be run" in r.body
    carry(p, BAKERY[3:19] + BAKERY[26:28])        # quantities, sets and passmarks, but no estimate yet
    r = tool(p, "run_stp")
    assert not r.ok and "It cannot be run yet: Under O:option/as-it-is, nothing gives E:quantity/demand a " \
                        "value" in r.body


def test_a_decision_because_says_only_what_its_run_shows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(stp_ops, "_clock", lambda: datetime(2026, 12, 17, 20, 0, tzinfo=timezone.utc))
    p = make(tmp_path)
    r = tool(p, "record_decision", chose="bigger-oven", because="It passes 95% of the time.")
    assert not r.ok and "S:decision/2's because says 95%, which its run does not show." in r.body
    r = tool(p, "record_decision", chose="bigger-oven", because="Likelier to pass.", would_change="flour: if it rose")
    assert not r.ok and "flour is not a quantity" in r.body
    r = tool(p, "record_decision", chose="bigger-oven", because="It passes 91% of the time.",
             would_change="demand: if fewer came")
    assert r.ok, r.body
    assert tool(p, "settle_decision", id="S:decision/2", confirmed="yes", by="the baker").ok
    st = stp.load(p / REL)
    assert st.header["solution"] == "O:option/bigger-oven"


# ---------------------------------------------------------------------------------------------------- the file

def test_a_write_that_would_add_an_error_is_refused_and_nothing_is_written(tmp_path: Path):
    p = make(tmp_path)
    before, lib = (p / REL).read_bytes(), (p / "plans/bakery.SIPmath").read_bytes()
    r = tool(p, "set_quantity", symbol="loss", name="Loss", formula="loss = flour * 2")
    assert not r.ok and "flour" in r.body
    r = tool(p, "set_quantity", symbol="gain", name="Another gain")
    assert r.ok                                   # the same symbol names the quantity that has it: a change
    assert stp.load(p / REL).item("E:quantity/gain")["name"] == "Another gain"
    r = tool(p, "set_passmark", name="Never", of="gain", test="price >= 0")
    assert not r.ok and "does not read gain" in r.body
    assert (p / "plans/bakery.SIPmath").read_bytes() == lib
    assert (p / REL).read_bytes() != before


def test_only_the_changed_item_is_written_again(tmp_path: Path):
    p = make(tmp_path)
    before = (p / REL).read_text(encoding="utf-8")
    assert tool(p, "set_passmark", id="few-away", test="turned_away <= 25").ok
    after = (p / REL).read_text(encoding="utf-8")
    # Every byte but the changed item's stays; the item is written again whole (block style, the canonical form).
    head, tail = "- {id: E:passmark/few-away,", "- id: R:run/1\n"
    assert after[:after.index("- id: E:passmark/few-away")] == before[:before.index(head)]
    assert after[after.index(tail):] == before[before.index(tail):]
    assert "  test: turned_away <= 25\n" in after
    # A library whose figures did not change is not written again (its date and provenance stay).
    assert (p / "plans/bakery.SIPmath").read_bytes() == (FIX / "bakery.SIPmath").read_bytes()


def test_what_the_reader_does_not_understand_is_kept_and_named(tmp_path: Path):
    p = make(tmp_path)
    text = (p / REL).read_text(encoding="utf-8").replace("   baseline: true,", "   baseline: true, colour: grey,")
    assert "colour: grey" in text
    (p / REL).write_text(text, encoding="utf-8")
    r = tool(p, "update_option", id="as-it-is", says="It costs nothing to keep.")
    assert r.ok and "O:option/as-it-is has colour, which stp/1 does not read: kept as it is." in r.body
    assert "  colour: grey\n" in (p / REL).read_text(encoding="utf-8")


def test_ids_are_not_reused_while_anything_names_them(tmp_path: Path):
    st = stp.load(FIX / "bakery.stp.cosm")
    used = stp_ops.taken(st)
    assert {"O:option/bigger-oven", "E:estimate/wages", "R:run/1", "S:decision/1"} <= used
    p = make(tmp_path)
    r = tool(p, "add_option", id="bigger-oven", name="Another oven", summary="Again.")
    assert not r.ok and "O:option/bigger-oven is taken" in r.body
    r = tool(p, "add_option", name="Buy a bigger oven", summary="The same name again.")
    assert r.ok and "O:option/buy-a-bigger-oven" in r.body


def test_an_option_added_after_a_run_is_written_and_waits_for_its_values(tmp_path: Path):
    """The lint asks for a value under every option from the run stage on; an option no run has run yet gets its
    values one call at a time, so its missing ones are said back, not refused, and the run waits for them."""
    p = make(tmp_path)
    r = tool(p, "add_option", name="Sell rolls after ten", summary="Bake rolls instead of a second batch.",
             sets="cost = 0")
    assert r.ok and "Not run yet: Under O:option/sell-rolls-after-ten, nothing gives E:quantity/extra a value" in r.body
    # Ruling 7: the check says it as a warning for such an option, not an error, and the option is shown so.
    rep = lint(p)
    assert not rep.errors
    assert [f.message.startswith("Not run yet: Under O:option/sell-rolls-after-ten") for f in rep.warnings
            if f.check == "one-source"] == [True]
    assert stp.not_run_yet(stp.load(p / REL)) == ["O:option/sell-rolls-after-ten"]
    assert "  O:option/sell-rolls-after-ten: Not run yet" in tool(p, "read_stp", stage="run").body
    r = tool(p, "run_stp")
    assert not r.ok and "It cannot be run yet: Under O:option/sell-rolls-after-ten, nothing gives" in r.body
    assert "Not run yet" not in r.body.split("It cannot be run yet:", 1)[1]
    assert tool(p, "set_estimate", of="extra", under="sell-rolls-after-ten", low="10", mid="25", high="40",
                floor="0").ok
    r = tool(p, "run_stp")
    assert r.ok, r.body
    assert not lint(p).errors and stp.not_run_yet(stp.load(p / REL)) == []
    # ...but a value taken away under an option the latest run ran is refused, as any new error is.
    r = tool(p, "remove_stp_item", id="E:estimate/demand", confirmed="yes")
    assert not r.ok and "nothing gives E:quantity/demand a value" in r.body


def test_an_option_may_carry_a_short_name(tmp_path: Path):
    """Ruling 5: an optional short name for screens; with none, a screen cuts the full name (`stp.short_name`)."""
    p = make(tmp_path)
    r = tool(p, "add_option", id="rolls", name="Bake rolls after ten instead of a second batch of loaves",
             short="Rolls after ten", summary="Rolls take an hour and sell to the late crowd.", sets="cost = 0")
    assert r.ok, r.body
    st = stp.load(p / REL)
    o = st.item("O:option/rolls")
    assert o["short"] == "Rolls after ten" and list(o)[:4] == ["id", "type", "name", "short"]
    assert stp.short_name(o) == "Rolls after ten" and stp.short_name(st.item("O:option/as-it-is")) == "As it is"
    assert "(short: Rolls after ten)" in tool(p, "read_stp", stage="options").body
    assert "short" not in " ".join(stp_ops.unread(st))
    # A short no shorter than the name, or on two lines, is refused by the check's own sentence.
    r = tool(p, "update_option", id="second-batch", short="Bake a second batch at nine, with a baker")
    assert not r.ok and "O:option/second-batch's short is a shorter name for screens" in r.body
    assert tool(p, "update_option", id="second-batch", short="Second batch").ok
    assert stp.load(p / REL).item("O:option/second-batch")["short"] == "Second batch"
    assert tool(p, "update_option", id="second-batch", short="").ok           # an empty tag clears it
    assert "short" not in stp.load(p / REL).item("O:option/second-batch")
    bad = stp.load(p / REL)
    bad.item("O:option/bigger-oven")["short"] = "Oven\nbig"
    assert "identity-min" in stp.lint(bad).checks()
    assert "short" in stp_tools.NATIVE_PARAMS["add_option"].split()


# ---------------------------------------------------------------------------------------------------- the girraph's signal

def test_the_girraph_tools_send_the_change_signal_too(tmp_path: Path):
    rel = "plans/new.girraph"
    r = tools.run_girraph_add_node(tmp_path, call("add_node", rel, type="issue", label="Why?"))
    sig = r.side_effects[change_signal.EVENT]
    assert sig == {"path": rel, "kind": "girraph", "source": "agent",
                   "sha256": stp_ops.sha((tmp_path / rel).read_bytes())}
    for name, extra in (("update_node", {"id": "q1", "label": "Why not?"}),
                        ("remove_node", {"id": "q1", "confirmed": "yes"})):
        r = tools._DISPATCH[name](tmp_path, call(name, rel, **extra))
        assert r.ok and r.side_effects[change_signal.EVENT]["kind"] == "girraph", name


# ---------------------------------------------------------------------------------------------------- checkpoint B

def test_checkpoint_b_worth_asking_per_estimate_the_map_in_the_option_tools_and_the_person(tmp_path: Path):
    """Rulings 8, 9 and 10, as built by lane ST: worth-asking is worked per estimate, its method `tenths 1` named
    in the run's record; confirming the map rides inside the option tools (the tools stay eleven); `by` is "the
    person" in the file when nobody is named."""
    # 8
    p = make(tmp_path)
    assert stp_ops.WORTH_METHOD == "tenths 1"
    # an oven that adds fewer loaves than the baker hoped: now another option leads in some tenths
    assert tool(p, "set_estimate", id="extra-oven", of="extra", under="bigger-oven", low="10", mid="40", high="90",
                floor="0").ok and tool(p, "run_stp").ok
    wa = stp.load(p / REL).item("R:run/2")["worth-asking"]
    assert wa["method"] == "tenths 1"
    assert wa["passmarks"]["E:passmark/few-away"] == [{"estimate": "E:estimate/extra-oven", "share": 0.2}]
    rows = [r for rs in wa["passmarks"].values() for r in rs]
    assert rows and all(set(r) == {"estimate", "share"} and r["estimate"].startswith("E:estimate/") for r in rows)
    # 9
    assert len(stp_tools.STP_TOOL_NAMES) == 11 and "confirm_map" not in stp_tools.STP_TOOL_NAMES
    assert {"confirmed", "map", "by"} <= set(stp_tools.NATIVE_PARAMS["add_option"].split())
    # 10
    (tmp_path / "q").mkdir()
    q = make(tmp_path / "q", whole=False)
    assert tool(q, "add_option", confirmed="yes", name="As it is", summary="As now.", baseline="yes", takes="p1").ok
    st = stp.load(q / REL)
    assert st.header["map"]["confirmed"]["by"] == stp_ops.PERSON == "the person"


# ---------------------------------------------------------------------------------------------------- the samples' faults

def test_a_decision_and_its_settling_made_earlier_keep_their_dates(tmp_path: Path):
    p = make(tmp_path)
    r = tool(p, "record_decision", chose="bigger-oven", because="One bake is enough.", on="2026-12")
    assert r.ok, r.body
    r = tool(p, "settle_decision", id="S:decision/2", confirmed="yes", at="2026-12-10")
    assert r.ok, r.body
    st = stp.load(p / REL)
    d = st.item("S:decision/2")
    assert d["on"] == "2026-12" and d["settled"]["at"] == "2026-12-10"
    assert st.header["solution"] == "O:option/second-batch"         # S:decision/1, settled later, still gives it
    assert not lint(p).errors
    r = tool(p, "record_decision", chose="bigger-oven", because="One bake is enough.", on="2026-12-05")
    assert r.ok and stp.load(p / REL).item("S:decision/3")["on"] == "2026-12-05"
    r = tool(p, "settle_decision", id="S:decision/3", confirmed="yes", at="2026-11-30")
    assert not r.ok and "before S:decision/3 was made (2026-12-05)" in r.body
    r = tool(p, "settle_decision", id="S:decision/3", confirmed="yes", at="2026-12-06T09:00:00Z")
    assert r.ok and stp.load(p / REL).item("S:decision/3")["settled"]["at"] == "2026-12-06T09:00:00Z"


@pytest.mark.parametrize("on, words", [
    ("2026-12-18", "after today (2026-12-17)"),
    ("2027-01", "after today"),
    ("2017-13", "is a date, written YYYY-MM-DD"),
    ("2017-02-30", "is a date, written YYYY-MM-DD"),
    ("last spring", "is a date, written YYYY-MM-DD"),
    ("2017-10-05T09:00:00Z", "is a date, written YYYY-MM-DD"),    # a decision's day is a day, not a moment
])
def test_a_decision_date_that_is_not_one_or_is_after_today_is_refused(tmp_path: Path, on: str, words: str):
    p = make(tmp_path)
    before = (p / REL).read_bytes()
    r = tool(p, "record_decision", chose="bigger-oven", because="One bake is enough.", on=on)
    assert not r.ok and words in r.body, r.body
    assert (p / REL).read_bytes() == before


def test_without_a_date_the_clock_dates_them(tmp_path: Path):
    p = make(tmp_path)
    assert tool(p, "record_decision", chose="bigger-oven", because="One bake is enough.").ok
    assert tool(p, "settle_decision", id="S:decision/2", confirmed="yes").ok
    d = stp.load(p / REL).item("S:decision/2")
    assert d["on"] == "2026-12-17" and d["settled"]["at"] == "2026-12-17T18:30:00Z"


def test_moved_by_names_only_what_the_outcome_is_computed_from(tmp_path: Path):
    """A quantity estimated under no option, read by one option's sets alone and linked strongly with demand: it
    moves with demand on every trial, but only the option that reads it is moved by it."""
    p = make(tmp_path)
    for name, params in [
            ("set_quantity", dict(symbol="rent", name="Rent for the later shift's room", unit="USD")),
            ("set_estimate", dict(of="rent", low="1000", mid="2000", high="3000", floor="0")),
            ("update_option", dict(id="second-batch", sets="cost = wages + rent")),
            ("link_quantities", dict(between="demand, rent", strength="strong")),
            ("run_stp", {})]:
        r = tool(p, name, **params)
        assert r.ok, (name, r.body)
    st = stp.load(p / REL)
    assert "rent" in stp.reads_under(st, st.item("O:option/second-batch"), "gain")
    assert "rent" not in stp.reads_under(st, st.item("O:option/bigger-oven"), "gain")
    assert "demand" in stp.reads_under(st, st.item("O:option/bigger-oven"), "gain")
    res = {r["option"]: r["moved-by"] for r in st.item("R:run/2")["results"]}
    for oid in ("O:option/as-it-is", "O:option/bigger-oven"):
        for measure, moved in res[oid].items():
            assert "E:quantity/rent" not in [m["quantity"] for m in moved], (oid, measure)
    assert "E:quantity/demand" in [m["quantity"] for m in res["O:option/bigger-oven"]["E:quantity/gain"]]


def test_worth_asking_does_not_count_a_tie_as_a_change_of_leader(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Bigger-oven (the later option) passes every trial; second-batch passes every trial in the lower seven tenths
    of each estimate and none above. Bigger-oven leads; in the seven tenths both pass every trial: a tie, which the
    earlier option used to win, and is not a change of leader (the Census sample's 0.7)."""
    st = stp.load(FIX / "bakery.stp.cosm")
    n, pid = 100, "E:passmark/pays"
    draws = {stp.sip_name(e["id"]): [float(i) for i in range(n)] for e in st.items("estimate")}
    passes = {"O:option/as-it-is": {pid: [False] * n},
              "O:option/second-batch": {pid: [i < 70 for i in range(n)]},
              "O:option/bigger-oven": {pid: [True] * n}}
    monkeypatch.setattr(stp_ops, "_passes", lambda st, lib, n: (draws, passes))
    results = [{"option": "O:option/second-batch", "chances": {pid: 0.7}},
               {"option": "O:option/bigger-oven", "chances": {pid: 1.0}}]
    assert stp_ops.worth_asking(st, {}, n, results)["passmarks"][pid] == []
    # where the other option does pass more often, that is still a change of leader
    passes["O:option/bigger-oven"][pid] = [i >= 20 for i in range(n)]
    results[1]["chances"][pid] = 0.8
    got = stp_ops.worth_asking(st, {}, n, results)["passmarks"][pid]
    assert got and all(row["share"] == 0.2 for row in got)


# ---------------------------------------------------------------------------------------------------- lane XR

DAYS = "205, 230, 244, 251, 260, 268, 281, 300, 322"


def test_an_estimate_cites_its_data_and_reads_it_back(tmp_path: Path):
    p = make(tmp_path)
    r = tool(p, "set_estimate", of="demand", data=DAYS, source="the till rolls, 2026", where="nine Saturdays")
    assert r.ok, r.body
    e = stp.load(p / REL).item("E:estimate/demand")
    assert e["from"] == {"source": "the till rolls, 2026", "where": "nine Saturdays"}
    assert e["stance"] == "observed"                         # data cited, no stance given
    assert list(e).index("from") == list(e).index("terms" if "terms" in e else "data") + 1
    assert "figure-cited" not in lint(p).checks()            # an honest observed: no warning
    r = tool(p, "read_stp", item="E:estimate/demand")
    assert r.ok and "the till rolls, 2026" in r.body and "nine Saturdays" in r.body
    # A stance given wins; the citation stays when the data are given again without one.
    assert tool(p, "set_estimate", of="demand", data=DAYS + ", 330", stance="given").ok
    e = stp.load(p / REL).item("E:estimate/demand")
    assert e["stance"] == "given" and e["from"]["where"] == "nine Saturdays"
    # Empty tags clear it; a range in place of the data drops it.
    assert tool(p, "set_estimate", of="demand", source="", where="").ok
    assert "from" not in stp.load(p / REL).item("E:estimate/demand")
    assert tool(p, "set_estimate", of="demand", source="the till rolls", where="Saturdays").ok
    assert tool(p, "set_estimate", of="demand", low="190", mid="250", high="340", stance="given").ok
    assert "from" not in stp.load(p / REL).item("E:estimate/demand")


def test_an_estimates_citation_is_refused_when_malformed_or_beside_a_range(tmp_path: Path):
    p = make(tmp_path)
    before = (p / REL).read_bytes()
    r = tool(p, "set_estimate", of="demand", data=DAYS, source="the till rolls, 2026")
    assert not r.ok and ("An estimate cites the data it is fitted from as {source, where} or {ref, field}; "
                         "E:estimate/demand's from is neither.") in r.body
    r = tool(p, "set_estimate", of="demand", low="190", mid="250", high="340", source="the till", where="Saturdays")
    assert not r.ok and "give it with data, not with low, mid and high" in r.body
    r = tool(p, "set_estimate", of="demand", source="the till", where="Saturdays")      # the demand is a range now
    assert not r.ok and "give it with data" in r.body
    assert (p / REL).read_bytes() == before
    assert {"source", "where"} <= tools._NATIVE_PARAMS["set_estimate"]


def test_a_settled_decision_is_not_settled_again(tmp_path: Path):
    p = make(tmp_path)
    before = (p / REL).read_bytes()
    r = tool(p, "settle_decision", id="S:decision/1", confirmed="yes", at="2026-12-17")
    assert not r.ok and ("S:decision/1 is already settled (at 2026-12-17T19:00:00Z, by the baker): a settled "
                         "decision is not settled again.") in r.body
    assert (p / REL).read_bytes() == before
    with pytest.raises(stp.StpError, match="already settled"):
        stp_ops.settle_decision(stp.load(p / REL), stp_ops.Beside("bakery.stp.cosm", now="2026-12-17T18:30:00Z"),
                                id="S:decision/1")
    # Without an id, a settled decision is not the one waiting.
    r = tool(p, "settle_decision", confirmed="yes")
    assert not r.ok and "there is none waiting" in r.body


# ---------------------------------------------------------------------------------------------------- lane X4

def test_remove_stp_item_with_into_merges_an_option_on_the_persons_yes(tmp_path: Path):
    """C20 through the tool (the tools stay eleven): into merges, wins says which position the merged option takes
    where the two disagree; without wins the tool says which issues disagree and how to answer."""
    p = make(tmp_path, whole=False)
    carry(p, BAKERY[:3])
    r = tool(p, "remove_stp_item", id="bigger-oven", into="second-batch")
    assert not r.ok and "Merging an option needs the person's own yes" in r.body
    r = tool(p, "remove_stp_item", id="bigger-oven", into="second-batch", confirmed="yes")
    assert not r.ok and "disagree: on map#q1" in r.body and "(wins, as q1: p2)" in r.body
    r = tool(p, "remove_stp_item", id="bigger-oven", into="second-batch", wins="q1: p3", confirmed="yes")
    assert r.ok, r.body
    st = stp.load(p / REL)
    assert st.item("O:option/bigger-oven") is None
    assert st.item("O:option/second-batch")["takes"] == ["map#p3"] and lint(p).errors == []


def test_set_estimate_takes_a_range_around_one_cited_figure(tmp_path: Path):
    """C22 through the tool: <around> is the figure's value, <source> and <where> cite it; the range is assumed."""
    p = make(tmp_path)
    r = tool(p, "set_estimate", of="demand", low="200", mid="250", high="300", around="250",
             source="Bakers' survey 2025", where="table 3")
    assert r.ok, r.body
    e = stp.load(p / REL).item("E:estimate/demand")
    assert e["around"] == {"source": "Bakers' survey 2025", "where": "table 3", "value": 250}
    assert e["stance"] == "assumed" and "from" not in e
    r = tool(p, "set_estimate", of="demand", around="")
    assert r.ok and "around" not in stp.load(p / REL).item("E:estimate/demand")
    r = tool(p, "set_estimate", of="demand", around="250", stance="observed", source="s", where="w")
    assert not r.ok and "never observed" in r.body
