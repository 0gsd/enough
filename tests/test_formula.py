"""The formula grammar shared by the fabulaw and Solution To Problem (0.9.4, lane FG): `enough/formula.py`.

The grammar piece by piece, each error sentence, `settle` (order-free, the missing-name and cycle sentences), `check`,
the module's promises (standard library only, no eval), the worked problem of the STP trial, and the recorded corpus
of the two trial fabulaws' formula strings (tests/fixtures/formula/, written by its record.py), so a change to the
grammar shows what it gained or lost.
"""

from __future__ import annotations

import ast
import itertools
import json
import sys
from pathlib import Path

import pytest

from enough import formula as F

REPO = Path(__file__).resolve().parent.parent
FIX = REPO / "tests" / "fixtures" / "formula"


def value(text: str, **env):
    return F.evaluate(text, env)


def ran(text: str, **env):
    return F.run(text, dict(env))


def error(fn, *args) -> str:
    with pytest.raises(F.FormulaError) as e:
        fn(*args)
    return str(e.value)


# ---- the grammar, piece by piece

@pytest.mark.parametrize("text, want", [
    ("1 + 2 * 3", 7), ("(1 + 2) * 3", 9), ("10 - 4 - 3", 3), ("2 ^ 3 ^ 2", 512), ("-2 ^ 2", -4), ("2 ^ -1", 0.5),
    ("7 % 3", 1), ("7 / 2", 3.5), ("1 < 2", True), ("2 <= 1", False), ("3 == 3.0", True), ("3 != 4", True),
    ("1 < 2 and 2 < 1", False), ("1 < 2 or 2 < 1", True), ("1 < 2 ? 10 : 20", 10), ("1 > 2 ? 10 : 1 > 0 ? 30 : 40", 30),
    ("|3 - 5| * 2", 4), ("{3: 2, 4: 3, 5: 3}[4]", 3), ("{-1: 7, 0: 8}[0 - 1]", 7),
])
def test_expressions(text, want):
    got = value(text)
    assert got == want and type(got) is type(want)


@pytest.mark.parametrize("text, want", [
    ("min(3, 1, 2)", 1), ("max(4)", 4), ("clamp(12, 0, 10)", 10), ("clamp(-1, 0, 10)", 0), ("abs(-2.5)", 2.5),
    ("floor(2.7)", 2), ("ceiling(2.1)", 3), ("round(2.5)", 3), ("round(-2.5)", -2), ("round(2.49)", 2),
    ("sqrt(9)", 3.0), ("log2(8)", 3.0), ("exp(0)", 1.0),
    ("step(50.39, 16, 32, 48, 64, 78)", 3), ("step(10, 16, 32)", 0),
])
def test_functions(text, want):
    got = value(text)
    assert got == want and type(got) is type(want)


def test_whole_numbers_stay_whole_and_division_gives_a_decimal():
    assert type(value("2 + 3 * 4")) is int and type(value("6 / 3")) is float and type(value("2 ^ 10")) is int
    assert type(value("2 + 0.5")) is float and type(value("2 ^ 0.5")) is float and type(value("floor(7 / 2)")) is int


def test_statements_assign_change_and_hold():
    env = ran("a = 2; b = a * 3; b += 1; b -= 2; b *= 10; a = 1", a=0)
    assert env == {"a": 1, "b": 50}
    assert ran("a + b = 100", a=40, b=60) == {"a": 40, "b": 60}  # a constraint that two sides are equal
    assert ran("x <= 60", x=60) == {"x": 60}
    assert ran("x = 1;; ; y = 2;") == {"x": 1, "y": 2}


def test_if_else_and_the_bare_else_value():
    text = "if heat > threshold: p = (heat - threshold) / 10; else 0"
    assert ran(text, heat=70, threshold=65)["p"] == 0.5
    assert ran(text, heat=60, threshold=65)["p"] == 0
    assert ran("if a > 0: x = 1", a=0) == {"a": 0}
    chain = "if a > 1: x = 1; else if a > 0: x = 2; else x = 3"
    assert [ran(chain, a=a)["x"] for a in (2, 1, 0)] == [1, 2, 3]
    tree = F.parse(chain)
    assert len(tree.statements) == 1 and tree.statements[0].text == chain


def test_parse_gives_an_immutable_tree():
    tree = F.parse("x = a + 1")
    assert isinstance(tree, tuple) and tree.text == "x = a + 1"
    st = tree.statements[0]
    assert (st.name, st.op, st.expr.op, st.expr.left.name, st.expr.right.value) == ("x", "=", "+", "a", 1)
    with pytest.raises(AttributeError):
        st.name = "y"  # type: ignore[misc]


def test_reads_and_writes():
    tree = F.parse("itemPrestige = 31 * (1 - exp(-items / 10)); R = clamp(0.85 * juice + itemPrestige, 0, 100)")
    assert F.reads(tree) == {"items", "juice"} and F.writes(tree) == {"itemPrestige", "R"}
    assert F.reads("juice += base * S") == {"juice", "base", "S"} and F.writes("juice += base * S") == {"juice"}
    assert F.reads("heat = max(0, heat - 3)") == {"heat"}
    assert F.reads("if a > b: x = c; else d") == {"a", "b", "c", "d"} and F.writes("if a > b: x = c; else d") == {"x"}
    assert F.reads(F.parse("n >= 0").statements[0].expr) == {"n"}


# ---- every error is one sentence that says where

@pytest.mark.parametrize("text, says", [
    ("", "The formula is empty."),
    (" ; ", "The formula is empty."),
    ('x = "a"', 'the character """ at character 5 is not part of the formula grammar'),
    ("x = (1 + 2", 'the "(" is never closed with ")" at character 5'),
    ("tick = floor(simulated seconds / 14.4)", '"simulated seconds" sets two words side by side'),
    ("a < b < c", 'comparisons do not chain; join two with "and" at character 7'),
    ("else 1", '"else" follows no "if" at character 1'),
    ("if a > 0: x += 1; else 2", '"else" with a bare value needs the "if" before it to set a name with "="'),
    ("x = foo(1)", '"foo" is not a function of the grammar'),
    ("x = clamp(1, 2)", '"clamp" takes 3 values, and is given 2 at character 5'),
    ("x = sqrt(1, 2)", '"sqrt" takes 1 value, and is given 2'),
    ("x = {1: 2, 1: 3}[k]", "the table has two rows for 1"),
    ("x = 1 +", "the statement ends where a value should follow at character 8"),
    ("x = 1 2", '"1 2" sets two words side by side'),
    ("if x: ", "the statement ends where a statement should follow"),
])
def test_parse_errors(text, says):
    msg = error(F.parse, text)
    assert says in msg and msg.endswith(".")
    if text.strip(" ;"):
        assert msg.startswith(f'In "{" ".join(text.split())}"') and "character" in msg


@pytest.mark.parametrize("text, env, says", [
    ("x = y + 1", {}, 'In "x = y + 1": "y" has no value.'),
    ("x = 1 / y", {"y": 0}, '"1 / y" divides by zero ("y" is 0)'),
    ("x = 5 % y", {"y": 0}, '"5 % y" takes a remainder by zero'),
    ("x = sqrt(y)", {"y": -1}, "the square root of -1, a negative number, has no value"),
    ("x = log2(0)", {}, "log2 of 0 has no value"),
    ("x = 0 ^ -1", {}, "raises zero to a negative power"),
    ("x = (0 - 8) ^ 0.5", {}, "raises a negative number to a fractional power"),
    ("x = 10.0 ^ 400", {}, "is too large to compute"),
    ("x = 2 ^ 5000", {}, "is too large to compute"),
    ("x = exp(1000)", {}, '"exp(1000)" is too large to compute'),
    ("x = t + 1", {"t": True}, '"t" is true, where a number is needed'),
    ("x = n ? 1 : 2", {"n": 3}, '"n" is 3, where a condition (true or false) is needed'),
    ("x = t == 1", {"t": True}, "compares true or false with a number"),
    ("x <= 60", {"x": 70}, 'the condition "x <= 60" does not hold (x is 70)'),
    ("3 + 4", {}, '"3 + 4" is 7: a statement must set a name or state a condition'),
    ("x = s", {"s": "words"}, '"s" holds str, which is not a number or true or false'),
    ("x = clamp(1, 5, 2)", {}, "clamp's low end 5 is above its high end 2"),
    ("x = step(1, 5, 2)", {}, "step's bounds must rise from left to right"),
    ("x += 1", {}, '"x" has no value for "+=" to change'),
    ("x = {3: 2, 4: 3}[beats]", {"beats": 6}, '"beats" is 6, and the table has no row for it (its rows are 3, 4)'),
])
def test_run_errors(text, env, says):
    msg = error(F.run, text, dict(env))
    assert msg.startswith(f'In "{text}": ') and says in msg and msg.endswith(".")


def test_a_lenient_tree_still_refuses_an_unknown_function_when_run():
    tree, _ = F._parse("x = foo(1) + clamp(1, 2)", strict=False)
    assert error(F.run, tree, {}) == 'In "x = foo(1) + clamp(1, 2)": "foo" is not a function of the grammar.'
    assert "is not a number" in error(F.run, "x = y", {"y": float("nan")})


def test_evaluate_errors_and_single_expressions():
    assert error(F.evaluate, "a / b", {"a": 1, "b": 0}) == 'In "a / b": "a / b" divides by zero ("b" is 0).'
    assert "is not a single expression" in error(F.evaluate, "x = 1", {})
    assert F.evaluate(F.parse("net >= 0").statements[0].expr, {"net": 5}) is True


# ---- settle: order-free, and its two sentences

def test_settle_does_not_care_about_order():
    lines = ["customers = round(subscriptions / 3 / price)", "leavers = customers * churn * (1 - cut)",
             "saved = customers * churn * cut * price * 6", "net = saved - cost", "cost = fee * customers", "net <= 0"]
    results = set()
    for order in itertools.permutations(lines):
        env = F.settle(list(order), {"subscriptions": 150000, "price": 49, "churn": 0.05, "cut": 0.5, "fee": 12})
        results.add(tuple(sorted(env.items())))
    assert len(results) == 1


def test_settle_reads_a_name_only_once_its_writer_has_run():
    env = F.settle(["p = heat / 100", "heat = heat + 10"], {"heat": 40})
    assert env == {"heat": 50, "p": 0.5}


def test_settle_names_what_nothing_gives():
    msg = error(F.settle, ["a = b + 1", "c = a + d"], {})
    assert msg == 'Nothing gives a value to "b", which "a = b + 1" reads; "d", which "c = a + d" reads.'


def test_settle_names_a_cycle():
    msg = error(F.settle, "a = b + 1; b = a * 2", {})
    assert msg == ('These statements wait on one another, so none can run first: "a = b + 1" waits for b; '
                   '"b = a * 2" waits for a.')


def test_settle_refuses_two_writers_of_one_name():
    msg = error(F.settle, ["juice += 1", "juice = min(200, juice)"], {"juice": 3})
    assert msg.startswith('"juice" is written by two statements, "juice += 1" and "juice = min(200, juice)"')


def test_settle_can_skip_what_cannot_be_known():
    env = F.settle(["a = 1", "b = unknown + 1", "c = b * 2", "d = a + 1"], {}, skip_unknown=True)
    assert env == {"a": 1, "d": 2}


# ---- check

def test_check_findings():
    assert F.check("x = a + 1", ["a"]) == []
    assert F.check("x = a + 1; y = x * 2", ["a"]) == []
    found = F.check("x = b + foo(1) + clamp(1, 2); 3 + 4", ["a"])
    assert len(found) == 4
    assert '"foo" is not a function of the grammar' in found[0]
    assert '"clamp" takes 3 values, and is given 2' in found[1]
    assert found[2] == ('In "x = b + foo(1) + clamp(1, 2); 3 + 4", "b" is not a known name, '
                        'and the formula does not set it.')
    assert '"3 + 4" neither sets a name nor states a condition' in found[3]
    assert F.check("x = (1", []) == ['In "x = (1", the "(" is never closed with ")" at character 5.']


def test_formula_field_rule():
    assert F.formula_field({"prose": "the order of the night"}) == ("prose", "the order of the night")
    assert F.formula_field("C:law/base-yields", ["C:law/base-yields"]) == ("reference", "C:law/base-yields")
    kind, tree = F.formula_field("x = 1")
    assert kind == "formula" and F.writes(tree) == {"x"}
    assert error(F.formula_field, "150 to 200 ticks").endswith("write it as {prose: …}.")
    assert error(F.formula_field, 3) == "A formula is text, or {prose: …} for a reading in words."


# ---- the module's promises

def test_standard_library_only_and_no_eval():
    path = REPO / "enough" / "formula.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "no relative import"
            imported.add((node.module or "").split(".")[0])
    assert imported - {"__future__"} <= set(sys.stdlib_module_names), imported
    assert "enough" not in imported
    called = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert not called & {"eval", "exec", "compile", "__import__", "getattr", "open"}


# ---- the STP trial's worked problem

def stp_items():
    return json.loads((FIX / "meadow-feeds.stp.formulas.json").read_text(encoding="utf-8"))["items"]


def test_every_stp_string_parses():
    items = stp_items()
    symbols = {it["symbol"] for it in items if "symbol" in it}
    strings = [it[k] for it in items for k in ("sets", "formula", "test") if k in it]
    assert len(strings) == 10
    # `cost` is set by every option and is no quantity of the trial: a finding for the format (lane FG's note).
    set_by_options = set().union(*(F.writes(it["sets"]) for it in items if "sets" in it))
    assert set_by_options - symbols == {"cost"}
    for s in strings:
        tree = F.parse(s)
        assert F.check(s, symbols | set_by_options) == [], s
        assert F.reads(tree) <= symbols | set_by_options


def test_the_worked_problem_recomputes_for_one_trial():
    items = stp_items()
    fixed = {it["symbol"]: it["value"] for it in items if "value" in it}
    derived = [it["formula"] for it in items if it.get("type") == "quantity" and "formula" in it]
    sets = {it["id"]: it["sets"] for it in items if it["type"] == "option"}
    tests = {it["id"]: it["test"] for it in items if it["type"] == "target"}
    # One trial, by hand: 150,000 / 3 / 49 = 1,020.4 customers, rounded to 1,020.
    trial = {"feed_churn": 0.05, "cut": 0.6, "connections": 2.2, "second_fee": 1.0}
    env = F.settle([sets["O:option/second-aggregator"], *derived], {**fixed, **trial})
    assert env["customers"] == 1020
    assert env["cost"] == pytest.approx(1.0 * 2.2 * 1020 * 12)            # 26,928
    assert env["leavers"] == pytest.approx(1020 * 0.05 * 0.4)              # 20.4
    assert env["saved"] == pytest.approx(1020 * 0.05 * 0.6 * 49 * 6)       # 8,996.4
    assert env["net"] == pytest.approx(8996.4 - 26928)                    # -17,931.6
    assert [F.evaluate(tests[t], env) for t in ("E:target/pays-back", "E:target/few-leave")] == [False, True]
    base = F.settle([sets["O:option/change-nothing"], *derived], {**fixed, "feed_churn": 0.05})
    assert (base["leavers"], base["net"]) == (pytest.approx(51.0), 0)
    assert [F.evaluate(tests[t], base) for t in ("E:target/pays-back", "E:target/few-leave")] == [True, False]


# ---- the recorded corpus: the two trial fabulaws' formula strings as they stand

AAAA_PARSES = {
    "audit-probability", "audit-threshold", "blunder-rolls", "boredom-curve", "clear-head", "conversation-juice",
    "decoy-cost", "evidence-shredder", "feeling-taken", "heat-accumulation", "injunction", "item-faucet", "juice-cap",
    "juice-gain", "juice-kept-reading", "juice-overnight", "key-and-sore", "lateness", "loadout-fit", "need",
    "phase-3-length", "poise", "posture-weights", "potlatch", "red-zone-drag", "rival-countersuit", "rival-suit-odds",
    "sleep-restores", "slots-by-tier", "status-index", "surprise-multiplier", "synergy-size", "tier5-streak",
    "tube-grace", "win-probability",
}
TWO_P_SIX_C_PARSES = {"board-shape"}


@pytest.mark.parametrize("name, want, strings, references", [
    ("aaaa.fabulaw.formulas.json", AAAA_PARSES, 72, 10),
    ("2p6c.fabulaw.formulas.json", TWO_P_SIX_C_PARSES, 5, 0),
])
def test_recorded_corpus(name, want, strings, references):
    items = json.loads((FIX / name).read_text(encoding="utf-8"))["items"]
    ids = {it["id"] for it in items}
    kinds: dict[str, list[str]] = {"formula": [], "reference": [], "fails": []}
    for it in items:
        try:
            kind, _ = F.formula_field(it["formula"], ids)
        except F.FormulaError:
            kind = "fails"
        kinds[kind].append(it["id"].split("/", 1)[1])
    assert len(kinds["reference"]) == references
    assert len(kinds["formula"]) + len(kinds["fails"]) == strings
    assert set(kinds["formula"]) == want
