"""The formula grammar shared by the fabulaw and Solution To Problem (`stp/1`), and its evaluator.

A fabulaw's laws and quantities and a problem's options, derived quantities and targets carry formulas: short lines of
arithmetic over plain names. This module reads them, says which names they read and set, runs them, and checks them.
It is standard library only, imports nothing else from enough, and never calls eval or exec, so another app can carry
it unmodified. It does not resolve ids: a caller gives each quantity a plain `symbol` and maps symbols to values.

The grammar (EBNF; `;` separates statements, and a statement may be empty):

    formula    = statement { ";" statement } ;
    statement  = "if" expr ":" statement            (* a following "; else statement" joins it *)
               | name ( "=" | "+=" | "-=" | "*=" ) expr
               | expr "=" expr                      (* a constraint that two sides are equal *)
               | expr ;                             (* a condition that must hold *)
    expr       = or [ "?" expr ":" expr ] ;
    or         = and { "or" and } ;          and = cmp { "and" cmp } ;
    cmp        = sum [ ( "<" | "<=" | ">" | ">=" | "==" | "!=" ) sum ] ;   (* comparisons do not chain *)
    sum        = term { ( "+" | "-" ) term } ;  term = unary { ( "*" | "/" | "%" ) unary } ;
    unary      = "-" unary | power ;         power = atom [ "^" unary ] ;   (* "^" groups to the right *)
    atom       = number | name | name "(" expr { "," expr } ")" | "(" expr ")"
               | "|" expr "|"                (* the absolute value; bars do not nest directly *)
               | "{" key ":" expr { "," key ":" expr } "}" "[" expr "]" ;  (* a table and the row it looks up *)
    key        = [ "-" ] number ;
    number     = digits [ "." digits ] ;     name = letter_or_underscore { letter_or_digit_or_underscore } ;

`if`, `else`, `and` and `or` are words, not names. An `else` followed by a bare value, after an `if` whose statement is
`name = …`, sets that same name: `if heat > threshold: p = (heat - threshold) / 10; else 0`.

Functions (a closed list): abs, ceiling, clamp(x, low, high), exp, floor, log2, max(…), min(…), round, sqrt, and
step(x, b1, b2, …), the count of the bounds (ascending) that x has reached.

Numbers. A number written without a point is whole (an int), with a point a decimal (a float). `+ - * %` keep whole
numbers whole; `/` always gives a decimal; `^` keeps a whole number whole when its exponent is whole and not negative.
floor, ceiling, round and step give whole numbers; exp, sqrt and log2 decimals; min, max, clamp and abs keep their
kind. `round` rounds half up (toward the larger number: round(2.5) is 3, round(-2.5) is -2). `==` compares values
exactly, so 3 == 3.0. Dividing by zero, a remainder by zero, a square root or log2 out of range, zero to a negative
power, a negative number to a fractional power, and a result too large to hold are each a sentence, never a crash.
True and false come only from comparisons and from the caller's values; they are not numbers, and a number is not a
condition. A value in `env` must be a whole number, a decimal, or true or false.

Every error is a `FormulaError` whose message is a plain sentence saying where in the text the trouble is.
"""

from __future__ import annotations

import math
import operator
import re
from typing import Any, Iterable, MutableMapping, NamedTuple, Union

__all__ = ["FormulaError", "Formula", "FUNCTIONS", "parse", "reads", "writes", "evaluate", "run", "settle", "check",
           "formula_field"]


class FormulaError(Exception):
    """A formula that cannot be read or run; the message is a plain sentence that says where."""


# ---- the tree: small immutable nodes; `at` is the character offset in the formula's text.

Num = NamedTuple("Num", [("value", Any), ("at", int)])
Name = NamedTuple("Name", [("name", str), ("at", int)])
Unary = NamedTuple("Unary", [("op", str), ("operand", Any), ("at", int)])
Binary = NamedTuple("Binary", [("op", str), ("left", Any), ("right", Any), ("at", int)])
Pick = NamedTuple("Pick", [("cond", Any), ("yes", Any), ("no", Any), ("at", int)])
Call = NamedTuple("Call", [("func", str), ("args", tuple), ("at", int)])
Table = NamedTuple("Table", [("rows", tuple), ("key", Any), ("at", int)])
Set = NamedTuple("Set", [("name", str), ("op", str), ("expr", Any), ("at", int), ("text", str)])
If = NamedTuple("If", [("cond", Any), ("then", Any), ("otherwise", Any), ("at", int), ("text", str)])
Check = NamedTuple("Check", [("expr", Any), ("at", int), ("text", str)])
Formula = NamedTuple("Formula", [("text", str), ("statements", tuple)])

Statement = Union[Set, If, Check]
_EXPR = (Num, Name, Unary, Binary, Pick, Call, Table)

WORDS = frozenset({"if", "else", "and", "or"})
ASSIGN = ("=", "+=", "-=", "*=")
COMPARE = ("<", "<=", ">", ">=", "==", "!=")
_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z_][A-Za-z0-9_]*)"
                    r"|(\+=|-=|\*=|==|!=|<=|>=|[-+*/^%()?:,<>=;{}\[\]|]))")


class _Trouble(Exception):
    """Raised inside evaluation; the public functions add where it happened."""


def _clip(text: str, n: int = 70) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _fmt(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:.6g}"
    return str(v)


# ---- functions

def _clamp(x, lo, hi):
    if lo > hi:
        raise _Trouble(f"clamp's low end {_fmt(lo)} is above its high end {_fmt(hi)}")
    return max(lo, min(hi, x))


def _sqrt(x):
    if x < 0:
        raise _Trouble(f"the square root of {_fmt(x)}, a negative number, has no value")
    return math.sqrt(x)


def _log2(x):
    if x <= 0:
        raise _Trouble(f"log2 of {_fmt(x)} has no value; it needs a number above 0")
    return math.log2(x)


def _step(x, *bounds):
    if any(b >= a for b, a in zip(bounds, bounds[1:])):
        raise _Trouble("step's bounds must rise from left to right")
    return sum(1 for b in bounds if x >= b)


FUNCTIONS = {  # name: (fewest values, most values or None for any number, what it does)
    "abs": (1, 1, abs),
    "ceiling": (1, 1, math.ceil),
    "clamp": (3, 3, _clamp),
    "exp": (1, 1, math.exp),
    "floor": (1, 1, math.floor),
    "log2": (1, 1, _log2),
    "max": (1, None, lambda *a: max(a)),
    "min": (1, None, lambda *a: min(a)),
    "round": (1, 1, lambda x: math.floor(x + 0.5)),
    "sqrt": (1, 1, _sqrt),
    "step": (2, None, _step),
}


def _arity(name: str, given: int) -> str | None:
    lo, hi, _ = FUNCTIONS[name]
    if lo <= given and (hi is None or given <= hi):
        return None
    want = f"{lo}" if lo == hi else f"at least {lo}"
    return f'"{name}" takes {want} value{"s" if lo != 1 or hi != 1 else ""}, and is given {given}'


# ---- reading

class _Tok(NamedTuple):
    kind: str  # num, name, word, op
    value: Any
    at: int


def _tokens(text: str) -> list[_Tok]:
    out, at = [], 0
    while at < len(text) and text[at:].strip():
        m = _TOKEN.match(text, at)
        if not m:
            where = at + len(text[at:]) - len(text[at:].lstrip())
            raise FormulaError(f'In "{_clip(text)}", the character "{text[where]}" at character {where + 1} is not '
                               "part of the formula grammar.")
        if m.group(1):
            n = m.group(1)
            out.append(_Tok("num", float(n) if "." in n else int(n), m.start(1)))
        elif m.group(2):
            w = m.group(2)
            out.append(_Tok("word" if w in WORDS else "name", w, m.start(2)))
        else:
            out.append(_Tok("op", m.group(3), m.start(3)))
        at = m.end()
    return out


class _Parser:
    def __init__(self, text: str, toks: list[_Tok], end: int, strict: bool, problems: list[str]):
        self.text, self.toks, self.end, self.strict, self.problems = text, toks, end, strict, problems
        self.i = 0

    def fail(self, at: int, msg: str):
        return FormulaError(f'In "{_clip(self.text)}", {msg} at character {at + 1}.')

    def peek(self, *ops: str) -> bool:
        if self.i >= len(self.toks):
            return False
        t = self.toks[self.i]
        return t.kind in ("op", "word") and t.value in ops

    def take(self, *ops: str) -> _Tok | None:
        if self.peek(*ops):
            self.i += 1
            return self.toks[self.i - 1]
        return None

    def need(self, op: str, opened: _Tok | None = None) -> _Tok:
        got = self.take(op)
        if got:
            return got
        if opened is not None and self.i >= len(self.toks):
            raise self.fail(opened.at, f'the "{opened.value}" is never closed with "{op}"')
        raise self.unexpected(f'"{op}"')

    def unexpected(self, wanted: str):
        if self.i >= len(self.toks):
            return self.fail(self.end, f"the statement ends where {wanted} should follow")
        t = self.toks[self.i]
        prev = self.toks[self.i - 1] if self.i else None
        if prev is not None and prev.kind in ("name", "num") and t.kind in ("name", "num"):
            return self.fail(t.at, f'"{prev.value} {t.value}" sets two words side by side, which a formula cannot say '
                                   "(a reading in words is written {prose: …})")
        return self.fail(t.at, f'"{t.value}" stands where {wanted} should be')

    def statement(self, text: str):
        start = self.toks[self.i].at if self.i < len(self.toks) else self.end
        if self.take("if"):
            cond = self.expr()
            self.need(":")
            if self.i >= len(self.toks):
                raise self.unexpected("a statement")
            return If(cond, self.statement(text), None, start, text)
        t = self.toks[self.i]
        nxt = self.toks[self.i + 1] if self.i + 1 < len(self.toks) else None
        if t.kind == "name" and nxt is not None and nxt.kind == "op" and nxt.value in ASSIGN:
            self.i += 2
            return Set(t.value, nxt.value, self.expr(), start, text)
        left = self.expr()
        eq = self.take("=")
        if eq:
            return Check(Binary("==", left, self.expr(), eq.at), start, text)
        return Check(left, start, text)

    def expr(self):
        cond = self.binary(0)
        q = self.take("?")
        if q:
            yes = self.expr()
            self.need(":")
            return Pick(cond, yes, self.expr(), q.at)
        return cond

    LEVELS = (("or",), ("and",), COMPARE, ("+", "-"), ("*", "/", "%"))

    def binary(self, level: int):
        if level == len(self.LEVELS):
            return self.unary()
        left = self.binary(level + 1)
        while True:
            op = self.take(*self.LEVELS[level])
            if not op:
                return left
            left = Binary(op.value, left, self.binary(level + 1), op.at)
            if level == 2:
                if self.peek(*COMPARE):
                    raise self.fail(self.toks[self.i].at, 'comparisons do not chain; join two with "and"')
                return left

    def unary(self):
        neg = self.take("-")
        if neg:
            return Unary("-", self.unary(), neg.at)
        base = self.atom()
        hat = self.take("^")
        return Binary("^", base, self.unary(), hat.at) if hat else base

    def atom(self):
        if self.i >= len(self.toks):
            raise self.unexpected("a value")
        t = self.toks[self.i]
        if t.kind == "num":
            self.i += 1
            return Num(t.value, t.at)
        if t.kind == "name":
            self.i += 1
            opened = self.take("(")
            if not opened:
                return Name(t.value, t.at)
            args = [self.expr()]
            while self.take(","):
                args.append(self.expr())
            self.need(")", opened)
            if t.value not in FUNCTIONS:
                msg = f'"{t.value}" is not a function of the grammar (they are {", ".join(sorted(FUNCTIONS))})'
            else:
                msg = _arity(t.value, len(args))
            if msg:
                if self.strict:
                    raise self.fail(t.at, msg)
                self.problems.append(f'In "{_clip(self.text)}", {msg} at character {t.at + 1}.')
            return Call(t.value, tuple(args), t.at)
        if self.take("("):
            inner = self.expr()
            self.need(")", t)
            return inner
        if self.take("|"):
            inner = self.expr()
            self.need("|", t)
            return Call("abs", (inner,), t.at)
        if self.take("{"):
            return self.table(t)
        raise self.unexpected("a value")

    def table(self, opened: _Tok):
        rows: list[tuple[Any, Any]] = []
        while True:
            minus = self.take("-")
            if self.i >= len(self.toks) or self.toks[self.i].kind != "num":
                raise self.unexpected("a number (a table's row key)")
            key = self.toks[self.i].value * (-1 if minus else 1)
            if any(k == key for k, _ in rows):
                raise self.fail(self.toks[self.i].at, f"the table has two rows for {_fmt(key)}")
            self.i += 1
            self.need(":")
            rows.append((key, self.expr()))
            if not self.take(","):
                break
        self.need("}", opened)
        bracket = self.need("[")
        key_expr = self.expr()
        self.need("]", bracket)
        return Table(tuple(rows), key_expr, opened.at)


def _attach_else(st, other):
    """Join an `else` to the innermost `if` of `st` that has none; None when there is no such `if`."""
    if not isinstance(st, If):
        return None
    if st.otherwise is not None:
        inner = _attach_else(st.otherwise, other)
        return inner if inner is None or inner is False else st._replace(otherwise=inner)
    if isinstance(other, Check):
        if not (isinstance(st.then, Set) and st.then.op == "="):
            return False
        other = Set(st.then.name, "=", other.expr, other.at, other.text)
    return st._replace(otherwise=other)


def _parse(text: str, strict: bool) -> tuple[Formula, list[str]]:
    if not isinstance(text, str):
        raise FormulaError("A formula must be text.")
    toks = _tokens(text)
    if not toks:
        raise FormulaError("The formula is empty.")
    parts, cur = [], []
    for t in toks:
        if t.kind == "op" and t.value == ";":
            parts.append((cur, t.at))
            cur = []
        else:
            cur.append(t)
    parts.append((cur, len(text)))
    problems: list[str] = []
    out: list[Any] = []
    for part, end in parts:
        if not part:
            continue
        p = _Parser(text, part, end, strict, problems)
        is_else = p.take("else")
        if is_else and p.i >= len(part):
            raise p.unexpected("a statement")
        start = part[p.i].at
        st = p.statement(text[start:end].strip())
        if p.i < len(part):
            raise p.unexpected('";" or the end of the formula')
        if is_else:
            joined = _attach_else(out[-1], st) if out else None
            if joined is None:
                raise p.fail(is_else.at, '"else" follows no "if"')
            if joined is False:
                raise p.fail(is_else.at, '"else" with a bare value needs the "if" before it to set a name with "="')
            out[-1] = joined._replace(text=text[out[-1].at:end].strip())
        else:
            out.append(st)
    if not out:
        raise FormulaError("The formula is empty.")
    return Formula(text, tuple(out)), problems


def parse(text: str) -> Formula:
    """Read a formula into a `Formula` (its text and a tuple of statements); a `FormulaError` says what is wrong."""
    return _parse(text, strict=True)[0]


def formula_field(value: Any, references: Iterable[str] = ()):
    """Read a `formula` field as a format holds it: ("formula", Formula), ("prose", text) or ("reference", id).

    The rule: a formula is either arithmetic that parses whole, or it says it is a reading in words
    (`{prose: …}`), or it is exactly one of `references` (the ids of items that give the formula, which the caller
    knows; this module resolves none). Text that is none of these is a `FormulaError`.
    """
    if isinstance(value, dict) and set(value) == {"prose"} and isinstance(value["prose"], str):
        return ("prose", value["prose"])
    if isinstance(value, str):
        if value.strip() in set(references):
            return ("reference", value.strip())
        try:
            return ("formula", parse(value))
        except FormulaError as e:
            hint = "If it is a reading in words and not arithmetic, write it as {prose: …}."
            raise FormulaError(f"{e} {hint}") from None
    raise FormulaError("A formula is text, or {prose: …} for a reading in words.")


# ---- what a formula reads and writes

def _expr_names(node, out: set):
    """Add every name an expression reads to `out` (a node is a tuple; so are a call's values and a table's rows)."""
    if isinstance(node, Name):
        out.add(node.name)
    elif isinstance(node, tuple):
        for part in node:
            _expr_names(part, out)
    return out


def _st_reads(st) -> set:
    if isinstance(st, Set):
        return _expr_names(st.expr, {st.name} if st.op != "=" else set())
    if isinstance(st, If):
        return _expr_names(st.cond, set()) | _st_reads(st.then) | (_st_reads(st.otherwise) if st.otherwise else set())
    if isinstance(st, Check):
        return _expr_names(st.expr, set())
    return _expr_names(st, set())


def _st_writes(st) -> set:
    if isinstance(st, Set):
        return {st.name}
    if isinstance(st, If):
        return _st_writes(st.then) | (_st_writes(st.otherwise) if st.otherwise else set())
    return set()


def _statements(arg) -> list:
    if isinstance(arg, str):
        return list(parse(arg).statements)
    if isinstance(arg, Formula):
        return list(arg.statements)
    if isinstance(arg, (Set, If, Check)):
        return [arg]
    out = []
    for a in arg:
        out.extend(_statements(a))
    return out


def reads(tree) -> frozenset:
    """The names a formula needs a value for from outside: every name a statement reads, except a name another
    statement of the same formula writes. A statement that changes a name (`x += 1`, `x = x * 2`) reads it."""
    if isinstance(tree, _EXPR):
        return frozenset(_expr_names(tree, set()))
    sts = _statements(tree)
    out = set()
    for st in sts:
        others = set().union(*(_st_writes(o) for o in sts if o is not st))
        out |= _st_reads(st) - others
    return frozenset(out)


def writes(tree) -> frozenset:
    """The names a formula sets, in any branch."""
    if isinstance(tree, _EXPR):
        return frozenset()
    return frozenset(set().union(*(_st_writes(s) for s in _statements(tree))))


# ---- showing a piece of the tree again, for sentences

_PREC = {"or": 1, "and": 2, **{c: 3 for c in COMPARE}, "+": 4, "-": 4, "*": 5, "/": 5, "%": 5, "^": 7}


def _show(node, outer: int = 0) -> str:
    if isinstance(node, Num):
        return _fmt(node.value)
    if isinstance(node, Name):
        return node.name
    if isinstance(node, Unary):
        s, prec = "-" + _show(node.operand, 6), 6
    elif isinstance(node, Binary):
        prec = _PREC[node.op]
        lp, rp = (prec + 1, prec) if node.op == "^" else (prec, prec + 1)
        s = f"{_show(node.left, lp)} {node.op} {_show(node.right, rp)}"
    elif isinstance(node, Pick):
        s, prec = f"{_show(node.cond, 1)} ? {_show(node.yes)} : {_show(node.no)}", 0
    elif isinstance(node, Call):
        return f"{node.func}({', '.join(_show(a) for a in node.args)})"
    elif isinstance(node, Table):
        rows = ", ".join(f"{_fmt(k)}: {_show(v)}" for k, v in node.rows)
        return f"{{{rows}}}[{_show(node.key)}]"
    else:
        return str(node)
    return f"({s})" if prec < outer else s


# ---- evaluating

def _number(v, node):
    if isinstance(v, bool):
        raise _Trouble(f'"{_show(node)}" is {_fmt(v)}, where a number is needed')
    return v


def _truth(v, node) -> bool:
    if not isinstance(v, bool):
        raise _Trouble(f'"{_show(node)}" is {_fmt(v)}, where a condition (true or false) is needed')
    return v


def _finite(v, node):
    if isinstance(v, float) and not math.isfinite(v):
        raise _Trouble(f'"{_show(node)}" is ' + ("too large to compute" if math.isinf(v) else "not a number"))
    return v


_ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv, "%": operator.mod}


def _arith(op: str, a, b, node):
    if op in ("/", "%") and b == 0:
        what = "divides" if op == "/" else "takes a remainder"
        zero = _show(node.right) if isinstance(node, Binary) else "it"
        raise _Trouble(f'"{_show(node)}" {what} by zero ("{zero}" is 0)')
    try:
        if op != "^":
            r = _ARITH[op](a, b)
        elif a == 0 and b < 0:
            raise _Trouble(f'"{_show(node)}" raises zero to a negative power')
        elif a < 0 and b != int(b):
            raise _Trouble(f'"{_show(node)}" raises a negative number to a fractional power, which has no value')
        else:
            r = float(a) ** b if isinstance(b, int) and b > 1024 else a ** b
    except OverflowError:
        raise _Trouble(f'"{_show(node)}" is too large to compute') from None
    return _finite(r, node)


def _eval(node, env):
    if isinstance(node, Num):
        return node.value
    if isinstance(node, Name):
        if node.name not in env:
            raise _Trouble(f'"{node.name}" has no value')
        v = env[node.name]
        if not isinstance(v, (bool, int, float)):
            raise _Trouble(f'"{node.name}" holds {type(v).__name__}, which is not a number or true or false')
        return _finite(v, node)
    if isinstance(node, Unary):
        return -_number(_eval(node.operand, env), node.operand)
    if isinstance(node, Pick):
        return _eval(node.yes if _truth(_eval(node.cond, env), node.cond) else node.no, env)
    if isinstance(node, Binary):
        op = node.op
        if op in ("and", "or"):
            left = _truth(_eval(node.left, env), node.left)
            if left == (op == "or"):
                return left
            return _truth(_eval(node.right, env), node.right)
        a, b = _eval(node.left, env), _eval(node.right, env)
        if op in ("==", "!="):
            if isinstance(a, bool) != isinstance(b, bool):
                raise _Trouble(f'"{_show(node)}" compares true or false with a number')
            return (a == b) == (op == "==")
        a, b = _number(a, node.left), _number(b, node.right)
        if op in COMPARE:
            return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]
        return _arith(op, a, b, node)
    if isinstance(node, Call):
        if node.func not in FUNCTIONS:
            raise _Trouble(f'"{node.func}" is not a function of the grammar')
        wrong = _arity(node.func, len(node.args))
        if wrong:
            raise _Trouble(wrong)
        fn = FUNCTIONS[node.func][2]
        args = [_number(_eval(a, env), a) for a in node.args]
        try:
            return _finite(fn(*args), node)
        except (OverflowError, ValueError):
            raise _Trouble(f'"{_show(node)}" is too large to compute') from None
    if isinstance(node, Table):
        key = _number(_eval(node.key, env), node.key)
        for k, v in node.rows:
            if k == key:
                return _eval(v, env)
        raise _Trouble(f'"{_show(node.key)}" is {_fmt(key)}, and the table has no row for it '
                       f'(its rows are {", ".join(_fmt(k) for k, _ in node.rows)})')
    raise _Trouble(f"{node!r} is not part of a formula")


def evaluate(expr, env) -> Any:
    """The value of one expression over `env` (names to numbers or true/false). `expr` is a node of a parsed tree,
    or text holding a single expression (a target's `test`, say)."""
    if isinstance(expr, str):
        f = parse(expr)
        if len(f.statements) != 1 or not isinstance(f.statements[0], Check):
            raise FormulaError(f'"{_clip(expr)}" is not a single expression.')
        expr = f.statements[0].expr
    try:
        return _eval(expr, env)
    except _Trouble as t:
        raise FormulaError(f'In "{_clip(_show(expr))}": {t}.') from None


def _exec(st, env):
    if isinstance(st, Set):
        v = _eval(st.expr, env)
        if st.op != "=":
            if st.name not in env:
                raise _Trouble(f'"{st.name}" has no value for "{st.op}" to change')
            node = Binary(st.op[0], Name(st.name, st.at), st.expr, st.at)
            v = _arith(st.op[0], _number(env[st.name], node.left), _number(v, st.expr), node)
        env[st.name] = v
    elif isinstance(st, If):
        if _truth(_eval(st.cond, env), st.cond):
            _exec(st.then, env)
        elif st.otherwise is not None:
            _exec(st.otherwise, env)
    else:
        v = _eval(st.expr, env)
        if not isinstance(v, bool):
            raise _Trouble(f'"{_show(st.expr)}" is {_fmt(v)}: a statement must set a name or state a condition')
        if not v:
            said = ", ".join(f"{n} is {_fmt(env[n])}" for n in sorted(_expr_names(st.expr, set())) if n in env)
            raise _Trouble(f'the condition "{_show(st.expr)}" does not hold' + (f" ({said})" if said else ""))


def run(statements, env: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
    """Run statements in the order given, changing `env` in place, and return it. `statements` is text, a
    `Formula`, a statement, or a list of any of these. A condition that does not hold is a `FormulaError`."""
    for st in _statements(statements):
        try:
            _exec(st, env)
        except _Trouble as t:
            raise FormulaError(f'In "{_clip(st.text)}": {t}.') from None
    return env


def settle(statements, env: MutableMapping[str, Any], skip_unknown: bool = False) -> MutableMapping[str, Any]:
    """Run each statement once, as soon as every name it reads has its final value, changing `env` in place.

    A name has its final value when it is in `env` and no other statement still to run writes it, so the order the
    statements are listed in does not matter. Because of that, each name may be written by one statement only; a
    name changed by several (`juice += …` in two laws) needs `run` in an order a procedure gives. A name that
    nothing gives a value, and statements that wait on one another, are each a `FormulaError` in a sentence. With
    `skip_unknown`, a statement that reads a name nothing gives is left out instead (and so is what waits on it), as
    a check that recomputes what it can wants; the names it would have set stay out of `env`.
    """
    pending = _statements(statements)
    writer: dict[str, Any] = {}
    for st in pending:
        for n in sorted(_st_writes(st)):
            if n in writer:
                raise FormulaError(f'"{n}" is written by two statements, "{_clip(writer[n].text, 50)}" and '
                                   f'"{_clip(st.text, 50)}"; settle needs one, so run them in a given order instead.')
            writer[n] = st

    def waits(st):
        return [n for n in sorted(_st_reads(st))
                if n not in env or (writer.get(n) is not st and writer.get(n) in pending)]

    while pending:
        ready = [st for st in pending if not waits(st)]
        if not ready:
            lacking = {n: st for st in pending for n in waits(st) if n not in env and writer.get(n) not in pending}
            if lacking and skip_unknown:
                pending = [st for st in pending if not any(n in lacking for n in waits(st))]
                continue
            if lacking:
                said = "; ".join(f'"{n}", which "{_clip(st.text, 50)}" reads' for n, st in sorted(lacking.items()))
                raise FormulaError(f"Nothing gives a value to {said}.")
            said = "; ".join(f'"{_clip(st.text, 50)}" waits for {", ".join(waits(st))}' for st in pending)
            raise FormulaError(f"These statements wait on one another, so none can run first: {said}.")
        for st in ready:
            run(st, env)
            pending.remove(st)
    return env


# ---- checking

def check(text: str, known_names: Iterable[str] = ()) -> list[str]:
    """Plain-sentence findings for one formula: it does not parse; a function the grammar does not have, or one given
    the wrong number of values; a name it reads that is neither in `known_names` nor set by the formula; a statement
    that neither sets a name nor states a condition. An empty list means none was found."""
    try:
        f, findings = _parse(text, strict=False)
    except FormulaError as e:
        return [str(e)]
    for n in sorted(reads(f) - set(known_names)):
        findings.append(f'In "{_clip(text)}", "{n}" is not a known name, and the formula does not set it.')

    def bare(st):
        if isinstance(st, If):
            bare(st.then)
            if st.otherwise is not None:
                bare(st.otherwise)
        elif isinstance(st, Check):
            e = st.expr
            if not (isinstance(e, (Name, Pick)) or (isinstance(e, Binary) and e.op in COMPARE + ("and", "or"))):
                findings.append(f'In "{_clip(text)}", "{_show(e)}" neither sets a name nor states a condition.')

    for st in f.statements:
        bare(st)
    return findings
