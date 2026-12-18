"""stp/1: a Solution To Problem, read, written back and checked.

One problem in one file, `<slug>.stp.cosm`, declared `oes: stp/1`: the header points at the map (`<slug>.girraph`,
never changed here) and the library (`<slug>.SIPmath`, derived from the estimates); the items under `nodes:` are the
options (O), the quantities, estimates, links and passmarks (E), the runs (R), the decision (S) and the core's
dialectic (D). The manifest is `defaults/cosm/manifests/stp.manifest.cosm`; the contract a spec writer works from is
`docs/v094-stp-contract.md`.

    python -m enough.stp lint FILE       every check; the map and the library are read from beside FILE

Standard library only, and from enough only the formula grammar and the SIPmath module (and the girraph reader, for
the checks that need the map), so another app can carry it with them. Nothing read is ever evaluated as code: the
file is read by a reader of the COSM YAML subset written here, and formulas by `formula.py`.

Round trip: `dumps(loads(text)) == text` for any file this reader reads. Each header key and each item keeps the text
it was read from; one that changed is written again whole in the canonical form, and everything else (comments, blank
lines, flow or block style) stays byte for byte.

Public: `Stp`, `StpError`, `Finding`, `Report`, `load`, `loads`, `dumps`, `lint`, `options`, `baseline`,
`quantities`, `items`, `item`, `order`, `estimates_for`, `streams`, `next_stream`, `pinned`, `model_digest`,
`stage_held`, `fixed_under_baseline`, `sip_name`, `library_sips`, `recompute`, `run_stale`, `shown`, `OWN_CHECKS`.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from . import formula, sipmath

__all__ = ["Stp", "StpError", "Finding", "Report", "load", "loads", "dumps", "lint", "options", "baseline",
           "quantities", "items", "item", "order", "estimates_for", "streams", "next_stream", "pinned",
           "model_digest", "stage_held", "fixed_under_baseline", "sip_name", "library_sips", "recompute",
           "run_stale", "shown", "short_name", "latest_run", "not_run_yet", "NOT_RUN_YET", "OWN_CHECKS", "STAGES"]

FORMAT = "stp/1"
STAGES = ("map", "options", "estimates", "run", "decision", "solved")
STANCES = ("observed", "given", "assumed", "derived")
STRENGTH = {"weak": 0.3, "medium": 0.5, "strong": 0.8}
TRIALS = 1000
ENGINE = "enough.stp 1"
KINDS = {"O": ("option",), "E": ("quantity", "estimate", "link", "passmark"), "R": ("run",), "S": ("decision",),
         "D": ("question", "session")}
REQUIRED = {"option": ("id", "type", "name", "summary"), "quantity": ("id", "type", "name", "symbol"),
            "estimate": ("id", "type", "of", "var", "stance"), "link": ("id", "type", "between", "strength"),
            "passmark": ("id", "type", "name", "of", "test"),
            "run": ("id", "type", "at", "trials", "same-trials", "read", "results"),
            "decision": ("id", "type", "chose", "over", "because", "run", "by", "on"),
            "question": ("id", "type", "about", "asks", "why", "kind", "to", "raised", "state"),
            "session": ("id", "type", "at", "with", "through")}
REFS = {"option": (), "quantity": (), "estimate": ("of", "under", "question"), "link": ("between",),
        "passmark": ("of",), "run": ("results.option", "assumed"),
        "decision": ("chose", "over", "run", "would-change.quantity"), "question": ("answers.session",),
        "session": ("asked", "answered", "skipped")}
HEADER_KEYS = ("oes", "macrocosm", "id", "name", "summary", "sample", "company", "map", "library", "horizon", "stage",
               "solution", "next-var", "nodes")
ENVELOPE_CHECKS = ("duplicate-id", "id-grammar", "id-module", "type", "type-prefix", "identity-min", "status",
                   "visibility", "ref-grammar", "ref-unresolved", "closed-list", "pending-shape", "catalog-key")
OWN_CHECKS = ("header-shape", "stage-agrees", "symbol-unique", "formula-names", "sets-declared", "one-source",
              "no-cycle", "derived-shown", "count-unrounded", "figure-cited", "company-ref", "option-baseline",
              "option-takes", "map-confirmed", "map-moved", "estimate-of", "estimate-range", "estimate-fits",
              "stream-unique", "link-shape", "passmark-of", "passmark-baseline", "run-pinned", "run-same-trials",
              "run-current", "run-recomputes", "library-derived", "decision-shape", "because-from-run",
              "would-change-quantity", "would-change-moved", "decision-current", "solution-settled")
WARNINGS = frozenset({"map-moved", "run-current", "decision-current", "would-change-moved", "count-unrounded"})

_ID = re.compile(r"^([A-Z]):([a-z][a-z0-9-]*)/([A-Za-z0-9](?:[A-Za-z0-9._@-]*[A-Za-z0-9_@-])?)$")
_SYMBOL = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_MAPREF = re.compile(r"^map#([a-z]+[0-9]+)$")
_COMPANY_REF = re.compile(r"^ref:atom/([A-Za-z0-9][A-Za-z0-9._-]*)//(\S+)$")
_SHA = re.compile(r"^[0-9a-f]{64}$")
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_DAY = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])(?:-(\d{2}))?$")
_STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
DATE_FORM = "YYYY-MM-DD (or YYYY-MM when only the month is known)"


def written_date(v: Any, *, stamp: bool = False) -> str | None:
    """A date as stp/1 writes a decision's `on`: `YYYY-MM-DD`, or `YYYY-MM` when only the month is known; with
    `stamp` (a settling's `at`), also the clock's `YYYY-MM-DDTHH:MM:SSZ`. The text, or None when it is not one."""
    if isinstance(v, datetime):
        v = v.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if v.tzinfo else v.strftime("%Y-%m-%dT%H:%M:%SZ")
    elif isinstance(v, date):
        v = v.isoformat()
    if not isinstance(v, str):
        return None
    text = v.strip()
    m = _DAY.match(text)
    try:
        if m and m.group(3):
            datetime.strptime(text, "%Y-%m-%d")
        elif not m:
            if not (stamp and _STAMP.match(text)):
                return None
            datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None
    return text


def date_after(text: str, now: str) -> bool:
    """Whether a written date is after `now` (the clock's form), compared at the precision written."""
    n = min(len(text), len(now))
    return text[:n] > now[:n]


def date_before(text: str, made: str) -> bool:
    """Whether a settling's date is before its decision's, compared at the precision both share."""
    return text[:len(made)] < made[:len(text)]


def _now() -> str:
    """The clock, in the form a file writes it; the lint reads it for "never after today"."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class StpError(ValueError):
    """A file this reader will not read, or an operation it will not do, in a plain sentence."""


# ====================================================================================================================
# The COSM YAML subset: a reader that keeps where each header key and item came from, and a canonical writer
# ====================================================================================================================

_WS = " \t"                 # YAML's white space: a space or a tab, never any other
_NULLS = {"", "~", "null", "Null", "NULL"}
_TRUE = {"true", "True", "TRUE"}
_FALSE = {"false", "False", "FALSE"}
_INT_RE = re.compile(r"^[-+]?(0|[1-9][0-9]*)$")
_FLOAT_RE = re.compile(r"^[-+]?(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][-+][0-9]+)?$")
_INF_RE = re.compile(r"^([-+]?)\.(inf|Inf|INF)$")
_NAN_RE = re.compile(r"^\.(nan|NaN|NAN)$")
_LOOKS_NUMERIC = re.compile(r"^[-+]?\.?[0-9][0-9_.:,eE+-]*$|^0[xXoObB]")
_LOOKS_DATE = re.compile(r"^\d{4}-\d{1,2}-\d{1,2}")
_YAML11_WORDS = {"y", "n", "yes", "no", "on", "off", "true", "false", "null", "~", "<<", "="}


def _resolve(s: str) -> Any:
    """A plain scalar's value: null, true/false, a whole number, a decimal, else the text itself. Dates stay text."""
    if s in _NULLS:
        return None
    if s in _TRUE:
        return True
    if s in _FALSE:
        return False
    if _INT_RE.match(s):
        return int(s)
    if _FLOAT_RE.match(s):
        return float(s)
    m = _INF_RE.match(s)
    if m:
        return float("-inf") if m.group(1) == "-" else float("inf")
    if _NAN_RE.match(s):
        return float("nan")
    return s


def _comment_at(s: str) -> int:
    """Where a comment starts in a structural line (`#` at the start or after a space, outside quotes); -1 if none."""
    quote = None
    i = 0
    while i < len(s):
        c = s[i]
        if quote:
            if c == quote:
                if quote == "'" and s[i + 1:i + 2] == "'":
                    i += 2
                    continue
                quote = None
            elif c == "\\" and quote == '"':
                i += 2
                continue
        elif c in "'\"" and (i == 0 or s[i - 1] in " \t[{,:"):
            quote = c
        elif c == "#" and (i == 0 or s[i - 1] in " \t"):
            return i
        i += 1
    return -1


def _uncomment(s: str) -> str:
    k = _comment_at(s)
    return (s if k < 0 else s[:k]).rstrip(_WS)


def _indent(s: str) -> int:
    return len(s) - len(s.lstrip(" "))


def _blank(s: str) -> bool:
    t = s.strip(" \t\r\n")
    return not t or t.startswith("#") or t in ("---", "...") and not s.startswith((" ", "\t"))


class _Reader:
    def __init__(self, text: str):
        self.raw = re.findall(r"[^\n]*\n|[^\n]+$", text)    # YAML breaks lines at LF only (CR LF kept)
        self.lines = [ln.rstrip("\r\n") for ln in self.raw]
        self.i = 0
        self.last = -1          # the last line consumed

    def fail(self, line: int, what: str) -> StpError:
        return StpError(f"Line {line + 1}: {what}.")

    def peek(self) -> int | None:
        """The next content line at or after self.i (blank and comment lines skipped), or None."""
        j = self.i
        while j < len(self.lines) and _blank(self.lines[j]):
            j += 1
        if j < len(self.lines) and "\t" in self.lines[j][:_indent(self.lines[j]) + 1]:
            raise self.fail(j, "a tab in the indentation: indent with spaces")
        return j if j < len(self.lines) else None

    def take(self, j: int) -> str:
        self.i = j + 1
        self.last = j
        line = self.lines[j]
        if "\t" in line[:_indent(line) + 1]:
            raise self.fail(j, "a tab in the indentation: indent with spaces")
        return line

    def text_at(self, j: int, indent: int) -> str:
        return _uncomment(self.lines[j])[indent:]

    # ---- block structure

    def node(self, indent: int) -> Any:
        j = self.peek()
        if j is None:
            return None
        text = self.text_at(j, indent)
        if _is_item(text):
            return self.seq(indent)
        if _split_key(text) is not None:
            return self.mapping(indent)
        self.take(j)
        return self.value(text.strip(_WS), indent - 1, j)

    def mapping(self, indent: int, spans: list | None = None) -> dict:
        """A block mapping at `indent`. With `spans`, each key's (key, first line, last line, value, item spans)."""
        out: dict = {}
        while True:
            j = self.peek()
            if j is None:
                return out
            ind = _indent(self.lines[j])
            if ind < indent:
                return out
            if ind > indent:
                raise self.fail(j, "this line is indented more than the key above it")
            text = self.text_at(j, indent)
            if _is_item(text):
                raise self.fail(j, "a list item where a key was expected")
            kv = _split_key(text)
            if kv is None:
                raise self.fail(j, "a key and a colon were expected here")
            key, rest = kv
            if key in out:
                raise self.fail(j, f"the key {key!r} is given twice")
            self.take(j)
            item_spans: list | None = [] if (spans is not None and key == "nodes") else None
            out[key] = self.value(rest, indent, j, item_spans=item_spans)
            if spans is not None:
                spans.append((key, j, self.last, out[key], item_spans))

    def seq(self, indent: int, spans: list | None = None) -> list:
        """A block sequence at `indent`. With `spans`, each item's (first line, its dash line, last line, value)."""
        out: list = []
        while True:
            j = self.peek()
            if j is None:
                return out
            ind = _indent(self.lines[j])
            if ind < indent:
                return out
            if ind > indent:
                raise self.fail(j, "this line is indented more than the list above it")
            text = self.text_at(j, indent)
            if not _is_item(text):
                return out
            start = self.last + 1
            after = text[1:]
            rest = after.strip(_WS)
            if not rest:
                self.take(j)
                v = self.value("", indent, j, sibling=False)
            else:
                inner = indent + 1 + len(after) - len(after.lstrip(" "))
                if _is_item(rest) or _split_key(rest) is not None:
                    self.lines[j] = " " * inner + self.lines[j][inner:]
                    v = self.node(inner)
                else:
                    self.take(j)
                    v = self.value(rest, indent, j, sibling=False)
            out.append(v)
            if spans is not None:
                spans.append((start, j, self.last, v))

    def value(self, rest: str, parent: int, line: int, item_spans: list | None = None, sibling: bool = True) -> Any:
        """The value after `key:` (or `- `) whose line is indented `parent`."""
        if rest == "":
            j = self.peek()
            if j is None:
                return None
            ind = _indent(self.lines[j])
            text = self.text_at(j, ind)
            if ind == parent and sibling and _is_item(text):
                return self.seq(ind, item_spans)
            if ind > parent:
                if _is_item(text):
                    return self.seq(ind, item_spans)
                return self.node(ind)
            return None
        c = rest[0]
        if c in "|>":
            return self.block_scalar(rest, parent, line)
        if c in "{[":
            text = rest
            while not _balanced(text):
                j = self.i
                if j >= len(self.lines):
                    raise self.fail(line, f"the {'mapping' if c == '{' else 'list'} opened here is never closed")
                self.take(j)
                text += " " + _uncomment(self.lines[j]).strip(_WS)
            v, k = _flow(text, 0, line)
            if text[k:].strip(_WS):
                raise self.fail(line, f"unexpected text after the closing bracket: {text[k:].strip(_WS)!r}")
            return v
        if c in "'\"":
            text = rest
            while _open_quote(text):
                j = self.i
                if j >= len(self.lines):
                    raise self.fail(line, "a quoted value opened here is never closed")
                self.take(j)
                text += "\n" + self.lines[j]
            if "\n" in text:
                text = _fold_quoted(text)
            v, k = _quoted(text, 0, line)
            if _uncomment(text[k:]).strip(_WS):
                raise self.fail(line, f"unexpected text after the quoted value: {text[k:].strip(_WS)!r}")
            return v
        if c in "&*!":
            raise self.fail(line, "anchors, aliases and tags are not part of the COSM YAML subset")
        if ": " in rest or rest.endswith(":"):
            raise self.fail(line, "a value holds ': '; quote it")
        more: list[str] = []
        j = self.i
        while j < len(self.lines):
            ln = self.lines[j]
            if ln.strip(_WS) == "":
                more.append("")
                j += 1
                continue
            if _indent(ln) <= parent or ln.lstrip(_WS).startswith("#"):
                break
            body = _uncomment(ln).strip(_WS)
            if ": " in body or body.endswith(":"):
                raise self.fail(j, "a value goes on over more than one line and holds ': '; quote it")
            more.append(body)
            self.take(j)
            j += 1
        if not any(more):
            return _resolve(rest)
        while more and more[-1] == "":
            more.pop()
        return _fold([rest] + more)

    def block_scalar(self, head: str, parent: int, line: int) -> str:
        m = re.match(r"^([|>])([-+]?)([1-9]?)([-+]?)$", head)
        if not m:
            raise self.fail(line, f"{head!r} is not a block scalar's header")
        style, chomp = m.group(1), m.group(2) or m.group(4)
        ind = int(m.group(3)) + max(parent, 0) if m.group(3) else None
        body: list[str] = []
        last = None
        j = self.i
        while j < len(self.lines):
            ln = self.lines[j]
            if ln.strip(_WS) == "":
                body.append("")
                j += 1
                continue
            li = _indent(ln)
            if ind is None:
                if li <= parent:
                    break
                ind = li
            if li < ind:
                break
            body.append(ln[ind:])
            last = j
            j += 1
        if last is None:
            return ""
        body = body[:last - self.i + 1]
        trailing = 0
        if chomp == "+":
            k = last + 1
            while k < len(self.lines) and self.lines[k].strip(_WS) == "":
                k += 1
            trailing = k - last - 1
            last = k - 1
        self.i, self.last = last + 1, last
        if style == "|":
            text = "\n".join(body)
        else:
            text = ""
            for b in body:
                if b == "":
                    text += "\n"
                else:
                    if text and not text.endswith("\n"):
                        text += " "
                    text += b
        if chomp == "-":
            return text
        return text + "\n" * (1 + trailing)


def _fold(lines: list[str]) -> str:
    """Lines of a plain or quoted scalar folded: lines joined by a space, each empty line a newline."""
    out = ""
    for k, ln in enumerate(lines):
        if ln == "":
            out += "\n"
        else:
            if k and not out.endswith("\n"):
                out += " "
            out += ln
    return out


def _open_quote(text: str) -> bool:
    """True while a quoted scalar starting at text[0] has not closed."""
    q, i = text[0], 1
    while i < len(text):
        c = text[i]
        if q == '"' and c == "\\":
            i += 2
            continue
        if c == q:
            if q == "'" and text[i + 1:i + 2] == "'":
                i += 2
                continue
            return False
        i += 1
    return True


def _fold_quoted(text: str) -> str:
    """A quoted scalar written over several lines, made one line: inner lines trimmed and folded; in double quotes a
    line that ends in a backslash joins the next without a space."""
    lines = text.split("\n")
    parts = [lines[0].rstrip(_WS)] + [ln.strip(_WS) for ln in lines[1:-1]] + [lines[-1].lstrip(_WS)]
    out = parts[0]
    blank = False
    for ln in parts[1:]:
        if ln == "" and ln is not parts[-1]:
            out += "\\n" if text[0] == '"' else "\n"
            blank = True
            continue
        if text[0] == '"' and out.endswith("\\") and not out.endswith("\\\\"):
            out = out[:-1] + ln
        elif blank:
            out += ln
        else:
            out += " " + ln
        blank = False
    return out


def _is_item(text: str) -> bool:
    return text == "-" or text.startswith("- ")


def _quote_starts(text: str, i: int) -> bool:
    """A quote opens a quoted scalar only where a value or key begins: at the start, or after a space or [{,:"""
    k = i - 1
    while k >= 0 and text[k] in " \t":
        k -= 1
    return k < 0 or text[k] in "[{,:" or (k < i - 1 and text[k] == "-" and (k == 0 or text[k - 1] in " \t"))


def _balanced(text: str) -> bool:
    depth, quote, i = 0, None, 0
    while i < len(text):
        c = text[i]
        if quote:
            if c == "\\" and quote == '"':
                i += 2
                continue
            if c == quote:
                if quote == "'" and text[i + 1:i + 2] == "'":
                    i += 2
                    continue
                quote = None
        elif c in "'\"" and _quote_starts(text, i):
            quote = c
        elif c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                return True
        i += 1
    return depth == 0


def _split_key(text: str) -> tuple[str, str] | None:
    """`key: rest` on a block line: (key, rest), or None when the line holds no key."""
    if not text or text[0] in "{[&*!|>%@`#":
        return None
    if text[0] in "'\"":
        try:
            key, k = _quoted(text, 0, -1)
        except StpError:
            return None
        if text[k:k + 1] == ":" and (k + 1 == len(text) or text[k + 1] == " "):
            return key, text[k + 1:].strip(_WS)
        return None
    if text.startswith("- ") or text == "-":
        return None
    k = text.find(": ")
    if k < 0:
        if text.endswith(":"):
            k = len(text) - 1
        else:
            return None
    key = text[:k].rstrip(_WS)
    return (key, text[k + 1:].strip(_WS)) if key else None


_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\", '"': '"', "/": "/", " ": " ", "b": "\b",
            "f": "\f", "e": "\x1b", "a": "\a", "v": "\v", "N": "\x85", "_": "\xa0", "L": "\u2028",
            "P": "\u2029"}


def _quoted(text: str, i: int, line: int) -> tuple[str, int]:
    q = text[i]
    out, i = [], i + 1
    while i < len(text):
        c = text[i]
        if q == "'":
            if c == "'":
                if text[i + 1:i + 2] == "'":
                    out.append("'")
                    i += 2
                    continue
                return "".join(out), i + 1
            out.append(c)
            i += 1
        else:
            if c == '"':
                s = "".join(out)
                if any("\ud800" <= ch <= "\udfff" for ch in s):     # a pair written \ud835\udcb3 is one character
                    s = s.encode("utf-16", "surrogatepass").decode("utf-16", "replace")
                return s, i + 1
            if c == "\\":
                e = text[i + 1:i + 2]
                if e in _ESCAPES:
                    out.append(_ESCAPES[e])
                    i += 2
                    continue
                n = {"x": 2, "u": 4, "U": 8}.get(e)
                if n and re.match(r"^[0-9A-Fa-f]{%d}$" % n, text[i + 2:i + 2 + n]):
                    out.append(chr(int(text[i + 2:i + 2 + n], 16)))
                    i += 2 + n
                    continue
                raise StpError(f"Line {line + 1}: the escape \\{e} is not one YAML knows.")
            out.append(c)
            i += 1
    raise StpError(f"Line {line + 1}: a quoted value is not closed on its line; keep a quoted value on one line.")


def _flow(text: str, i: int, line: int) -> tuple[Any, int]:
    def ws(k: int) -> int:
        while k < len(text) and text[k] in " \t":
            k += 1
        return k

    i = ws(i)
    if i >= len(text):
        raise StpError(f"Line {line + 1}: a value is missing inside brackets.")
    c = text[i]
    if c in "{[":
        close = "}" if c == "{" else "]"
        coll: Any = {} if c == "{" else []
        i = ws(i + 1)
        if text[i:i + 1] == close:
            return coll, i + 1
        while True:
            if c == "{":
                if text[i:i + 1] in ("'", '"'):
                    key, i = _quoted(text, i, line)
                    i = ws(i)
                else:
                    k = i
                    while i < len(text) and not (text[i] == ":" and text[i + 1:i + 2] in (" ", ",", "}", "")) \
                            and text[i] not in ",}":
                        i += 1
                    key = text[k:i].strip(_WS)
                if key in coll:
                    raise StpError(f"Line {line + 1}: the key {key!r} is given twice.")
                if text[i:i + 1] != ":":
                    coll[_resolve(key) if key in _NULLS else key] = None      # a key with no value: null
                else:
                    v, i = _flow(text, i + 1, line)
                    coll[key] = v
            else:
                v, i = _flow(text, i, line)
                coll.append(v)
            i = ws(i)
            if text[i:i + 1] == ",":
                i = ws(i + 1)
                if text[i:i + 1] == close:
                    return coll, i + 1
                continue
            if text[i:i + 1] == close:
                return coll, i + 1
            raise StpError(f"Line {line + 1}: a comma or {close} was expected inside brackets.")
    if c in "'\"":
        return _quoted(text, i, line)
    if c in "&*!":
        raise StpError(f"Line {line + 1}: anchors, aliases and tags are not part of the COSM YAML subset.")
    k = i
    while i < len(text) and text[i] not in ",]}" and not (text[i] == ":" and text[i + 1:i + 2] in (" ", "")):
        i += 1
    return _resolve(text[k:i].strip(_WS)), i


# ---- the canonical writer

_WIDTH = 116


def _float(x: float) -> str:
    if math.isnan(x):
        return ".nan"
    if math.isinf(x):
        return ".inf" if x > 0 else "-.inf"
    r = repr(x)
    if "e" in r:
        mant, exp = r.split("e")
        if "." not in mant:
            mant += ".0"
        if exp[0] not in "+-":
            exp = "+" + exp
        r = mant + "e" + exp
    return r


_BREAKS = "\x85\u2028\u2029"


def _plain_ok(s: str, flow: bool) -> bool:
    if any(ch in _BREAKS for ch in s):
        return False
    if not s or s != s.strip() or s[0] in "-?:,[]{}#&*!|>'\"%@`" or s.endswith(":"):
        return False
    if ": " in s or " #" in s or any(ord(ch) < 32 or ord(ch) == 127 for ch in s):
        return False
    if flow and any(ch in s for ch in ",[]{}"):
        return False
    if s.lower() in _YAML11_WORDS or _LOOKS_NUMERIC.match(s) or _LOOKS_DATE.match(s) or s.startswith("."):
        return False
    return isinstance(_resolve(s), str)


def _scalar(v: Any, flow: bool = False) -> str:
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return _float(v)
    s = str(v)
    if _plain_ok(s, flow):
        return s
    if any(ch in _BREAKS for ch in s):
        return json.dumps(s)            # YAML 1.1 readers break lines at these too: escape everything
    if not any(ord(ch) < 32 or ord(ch) == 127 for ch in s):
        return "'" + s.replace("'", "''") + "'"
    return json.dumps(s, ensure_ascii=False)


def _key(k: Any) -> str:
    s = str(k)
    return s if _plain_ok(s, True) else _scalar(s, True)


def _flowable(v: Any, depth: int = 0) -> bool:
    if isinstance(v, dict):
        return depth < 3 and all(_flowable(x, depth + 1) for x in v.values())
    if isinstance(v, list):
        return depth < 3 and all(_flowable(x, depth + 1) for x in v)
    return not (isinstance(v, str) and "\n" in v)


def _flow_text(v: Any) -> str:
    if isinstance(v, dict):
        return "{" + ", ".join(f"{_key(k)}: {_flow_text(x)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(_flow_text(x) for x in v) + "]"
    return _scalar(v, True)


def _literal(s: str, pad: str) -> list[str] | None:
    if any(ch in _BREAKS or (ord(ch) < 32 and ch != "\n") or ord(ch) == 127 for ch in s):
        return None
    lines = s.split("\n")
    trailing = 0
    while lines and lines[-1] == "":
        lines.pop()
        trailing += 1
    if not lines or lines[0].startswith(" ") or any(ln.strip() == "" and ln for ln in lines):
        return None
    head = "|-" if trailing == 0 else "|" if trailing == 1 else "|+"
    body = [pad + ln if ln else "" for ln in lines] + [""] * max(0, trailing - 1)
    return [head] + body


def _entries(d: dict, indent: int) -> list[str]:
    pad, out = " " * indent, []
    for k, v in d.items():
        ks = _key(k)
        if isinstance(v, str) and "\n" in v:
            lit = _literal(v, pad + "  ")
            if lit:
                out.append(f"{pad}{ks}: {lit[0]}")
                out.extend(lit[1:])
                continue
            out.append(f"{pad}{ks}: {_scalar(v)}")
        elif isinstance(v, dict) and v:
            flow = _flow_text(v) if _flowable(v) else None
            if flow is not None and len(pad) + len(ks) + 2 + len(flow) <= _WIDTH:
                out.append(f"{pad}{ks}: {flow}")
            else:
                out.append(f"{pad}{ks}:")
                out.extend(_entries(v, indent + 2))
        elif isinstance(v, list) and v:
            flow = _flow_text(v) if _flowable(v) else None
            if flow is not None and len(pad) + len(ks) + 2 + len(flow) <= _WIDTH:
                out.append(f"{pad}{ks}: {flow}")
            else:
                out.append(f"{pad}{ks}:")
                out.extend(_sequence(v, indent))
        elif isinstance(v, (dict, list)):
            out.append(f"{pad}{ks}: {'{}' if isinstance(v, dict) else '[]'}")
        else:
            line = f"{pad}{ks}: {_scalar(v)}"
            folded = _folded(v, pad + "  ") if len(line) > _WIDTH else None
            if folded:
                out.append(f"{pad}{ks}: >-")
                out.extend(folded)
            else:
                out.append(line)
    return out


def _folded(v: Any, pad: str) -> list[str] | None:
    """A long one-line text as the lines of a folded block (>-), when folding gives the same text back."""
    if not isinstance(v, str) or "  " in v or v != v.strip(" ") or not v or \
            any(ord(ch) < 32 or ord(ch) == 127 or ch in _BREAKS for ch in v):
        return None
    lines, cur = [], ""
    for w in v.split(" "):
        if cur and len(pad) + len(cur) + 1 + len(w) > _WIDTH:
            lines.append(pad + cur)
            cur = w
        else:
            cur = f"{cur} {w}" if cur else w
    lines.append(pad + cur)
    return lines


def _sequence(lst: list, indent: int) -> list[str]:
    pad, out = " " * indent, []
    for x in lst:
        if isinstance(x, dict) and x:
            body = _entries(x, indent + 2)
            out.append(pad + "- " + body[0][indent + 2:])
            out.extend(body[1:])
        elif isinstance(x, list) and x:
            flow = _flow_text(x) if _flowable(x) else None
            if flow is not None and len(pad) + 2 + len(flow) <= _WIDTH:
                out.append(pad + "- " + flow)
            else:
                out.append(pad + "-")
                out.extend(_sequence(x, indent + 2))
        elif isinstance(x, str) and "\n" in x:
            out.append(pad + "- " + (json.dumps(x) if any(ch in _BREAKS for ch in x)
                                     else json.dumps(x, ensure_ascii=False)))
        else:
            out.append(pad + "- " + (_flow_text(x) if isinstance(x, (dict, list)) else _scalar(x)))
    return out


def _same(a: Any, b: Any) -> bool:
    """Equal values of the same kinds (1, 1.0 and true are three different values here)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and math.isnan(a):
        return math.isnan(b)
    return a == b


def _copy(v: Any) -> Any:
    if isinstance(v, dict):
        return {k: _copy(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_copy(x) for x in v]
    return v


# ====================================================================================================================
# The file
# ====================================================================================================================

@dataclass
class _Chunk:
    kind: str               # key, nodes (the nodes: line when items follow), item, tail
    name: str               # the key, or the item's id
    lead: str               # comment and blank lines before it
    body: str               # its own text
    value: Any = None       # what was read, kept to see whether it changed


@dataclass
class _Source:
    bom: str
    newline: str
    chunks: list[_Chunk]
    item_indent: int


@dataclass
class Stp:
    """An stp/1 file: its header (every key but nodes, in order) and its items (`nodes`), and where it was read."""
    header: dict = field(default_factory=dict)
    nodes: list = field(default_factory=list)
    path: Path | None = None
    _source: _Source | None = field(default=None, repr=False)

    def item(self, iid: str) -> dict | None:
        return next((n for n in self.nodes if isinstance(n, dict) and n.get("id") == iid), None)

    def items(self, kind: str) -> list[dict]:
        return [n for n in self.nodes if isinstance(n, dict) and n.get("type") == kind]

    @property
    def folder(self) -> Path | None:
        return self.path.parent if self.path else None


def _split_lead(lines: list[str]) -> tuple[str, str]:
    k = 0
    while k < len(lines) and _blank(lines[k]):
        k += 1
    return "".join(lines[:k]), "".join(lines[k:])


def loads(text: str, path: Path | str | None = None) -> Stp:
    """Read an stp/1 file's text. Refuses (`StpError`) what the COSM YAML subset or the declaration does not allow."""
    st = _parse(text, path)
    said = st.header.get("oes")
    if said != FORMAT:
        raise StpError(f"This is not an stp/1 file: it says oes: {said!r}." if said is not None
                       else "This is not an stp/1 file: its first key must be oes: stp/1.")
    return st


def _parse(text: str, path: Path | str | None = None) -> Stp:
    """Any COSM YAML subset mapping, read with what dumps needs to write it back; no declaration is checked."""
    bom = "﻿" if text.startswith("﻿") else ""
    text = text[len(bom):]
    r = _Reader(text)
    spans: list = []
    j = r.peek()
    doc: Any = {}
    if j is not None:
        if _indent(r.lines[j]) != 0:
            raise r.fail(j, "the file's first key must start at the left margin")
        doc = r.mapping(0, spans)
        k = r.peek()
        if k is not None:
            raise r.fail(k, "this line is outside the file's mapping")
    nodes = doc.get("nodes")
    if nodes is not None and not isinstance(nodes, list):
        raise StpError("nodes holds a list of items, each a mapping with an id.")
    chunks: list[_Chunk] = []
    prev = 0
    item_indent = 0
    for key, first, last, value, item_spans in spans:
        if key == "nodes" and item_spans:
            lead, body = _split_lead(r.raw[prev:first + 1])
            chunks.append(_Chunk("nodes", key, lead, body))
            p = first + 1
            for start, dash, end, v in item_spans:
                il, ib = _split_lead(r.raw[max(start, p):end + 1])
                chunks.append(_Chunk("item", str(v.get("id")) if isinstance(v, dict) else "", il, ib, _copy(v)))
                p = end + 1
                item_indent = _indent(r.raw[dash])
            prev = p
            continue
        lead, body = _split_lead(r.raw[prev:last + 1])
        chunks.append(_Chunk("key", key, lead, body, _copy(value)))
        prev = last + 1
    chunks.append(_Chunk("tail", "", "", "".join(r.raw[prev:])))
    newline = "\r\n" if r.raw and r.raw[0].endswith("\r\n") else "\n"
    header = {k: v for k, v in doc.items() if k != "nodes"}
    return Stp(header, list(nodes or []), Path(path) if path else None, _Source(bom, newline, chunks, item_indent))


def load(path: Path | str) -> Stp:
    p = Path(path)
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise StpError(f"{p.name} cannot be read: {e}.") from None
    return loads(text, p)


def _canon_key(k: str, v: Any) -> str:
    return "\n".join(_entries({k: v}, 0)) + "\n"


def _canon_item(d: Any, indent: int) -> str:
    return "\n".join(_sequence([d], indent)) + "\n"


def dumps(st: Stp) -> str:
    """The file's text. What was read and not changed is written back byte for byte; a changed header key or item is
    written whole in the canonical form in its place, a new header key before nodes, a new item where it stands."""
    src = st._source
    if src is None:
        head = [k for k in HEADER_KEYS if k in st.header] + [k for k in st.header if k not in HEADER_KEYS]
        text = "".join(_canon_key(k, st.header[k]) for k in head)
        if st.nodes:
            text += "\nnodes:\n" + "".join(_canon_item(n, 0) for n in st.nodes)
        return text
    nl = src.newline
    out: list[str] = [src.bom]

    def put(text: str, canonical: bool = False) -> None:
        if canonical:
            if len(out) > 1 and out[-1] and not out[-1].endswith("\n"):
                out.append(nl)
            text = text.replace("\n", nl)
        if text:
            out.append(text)

    known = {c.name for c in src.chunks if c.kind in ("key", "nodes")}
    added = [k for k in st.header if k not in known]
    by_id: dict[str, _Chunk] = {}
    for c in src.chunks:
        if c.kind == "item":
            by_id.setdefault(c.name, c)
    used: set[int] = set()

    def put_added() -> None:
        for k in added:
            put(_canon_key(k, st.header[k]), True)
        added.clear()

    def put_items() -> None:
        for n in st.nodes:
            c = by_id.get(str(n.get("id")) if isinstance(n, dict) else "")
            if c is not None and id(c) not in used:
                used.add(id(c))
                if _same(n, c.value):
                    put(c.lead + c.body)
                    continue
                put(c.lead)
            put(_canon_item(n, src.item_indent), True)

    nodes_done = False
    for c in src.chunks:
        if c.kind == "nodes":
            put_added()
            put(c.lead + c.body)
            put_items()
            nodes_done = True
        elif c.kind == "key" and c.name == "nodes":
            put_added()
            if _same(st.nodes, c.value if c.value is not None else []):
                put(c.lead + c.body)
            else:
                put(c.lead)
                put("nodes:\n", True)
                put_items()
            nodes_done = True
        elif c.kind == "key":
            if c.name not in st.header:
                continue
            if _same(st.header[c.name], c.value):
                put(c.lead + c.body)
            else:
                put(c.lead)
                put(_canon_key(c.name, st.header[c.name]), True)
        elif c.kind == "tail":
            put_added()
            if not nodes_done and st.nodes:
                put("\nnodes:\n", True)
                put_items()
            put(c.body)
    return "".join(out)


# ====================================================================================================================
# Small pure helpers the next lanes stand on
# ====================================================================================================================

def items(st: Stp, kind: str) -> list[dict]:
    return st.items(kind)


def item(st: Stp, iid: str) -> dict | None:
    return st.item(iid)


def options(st: Stp) -> list[dict]:
    """The options, in file order."""
    return st.items("option")


def short_name(o: dict) -> str:
    """What a screen calls an option: its `short` when it has one, else its name (a screen cuts that)."""
    s = o.get("short")
    return s.strip() if isinstance(s, str) and s.strip() else str(o.get("name") or o.get("id") or "")


def _short_fits(short: Any, name: Any) -> bool:
    return isinstance(short, str) and bool(short.strip()) and "\n" not in short.strip() \
        and (not isinstance(name, str) or len(short.strip()) < len(name.strip()))


def baseline(st: Stp) -> dict | None:
    """The baseline, "as it is": the option that keeps things as they are (`baseline: true`), or None."""
    return next((o for o in options(st) if o.get("baseline") is True), None)


def quantities(st: Stp) -> list[dict]:
    return st.items("quantity")


def _symbols(st: Stp) -> dict[str, dict]:
    return {q["symbol"]: q for q in quantities(st) if isinstance(q.get("symbol"), str)}


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _whole(v: Any, least: int = 1) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= least


def estimates_for(st: Stp, option_id: str | None) -> dict[str, dict]:
    """Each quantity's estimate under an option: the one `under` it, else the one under no option. {quantity: item}."""
    out: dict[str, dict] = {}
    for e in st.items("estimate"):
        if e.get("under") is None and isinstance(e.get("of"), str):
            out.setdefault(e["of"], e)
    for e in st.items("estimate"):
        if option_id is not None and e.get("under") == option_id and isinstance(e.get("of"), str):
            out[e["of"]] = e
    return out


def streams(st: Stp) -> dict[str, int]:
    """Each estimate's stream number (`var`), {estimate: var}."""
    return {e["id"]: e["var"] for e in st.items("estimate") if isinstance(e.get("id"), str) and _whole(e.get("var"))}


def next_stream(st: Stp) -> int:
    """The next free stream number: the header's high-water mark (`next-var`), never below one past every stream."""
    nv = st.header.get("next-var")
    floor = max(streams(st).values(), default=0) + 1
    return max(nv if _whole(nv) else 1, floor)


def pinned(run: dict) -> dict:
    """What a run pinned: {model, map, library, company, streams} (absent parts as None or {})."""
    read = run.get("read") if isinstance(run.get("read"), dict) else {}
    return {"model": read.get("model"), "map": read.get("map"), "library": read.get("library"),
            "company": read.get("company") or {}, "streams": read.get("streams") or {}}


#: An option's fields that name it and move no number: changing them leaves a run current (ruled 2026-12-18, C21).
NAMING = ("name", "short")


def model_digest(st: Stp, *, legacy: bool = False) -> str:
    """The sha256 of the file's O and E items in a canonical form (sorted JSON): what a run's `read.model` pins. An
    option's `name` and `short` are left out, so renaming an option leaves a run current. `legacy`: the form runs
    pinned before that ruling (every field), which `run_stale` still accepts."""
    model = [n for n in st.nodes if isinstance(n, dict) and n.get("type") in ("option", "quantity", "estimate",
                                                                              "link", "passmark")]
    if not legacy:
        model = [{k: v for k, v in n.items() if k not in NAMING} if n.get("type") == "option" else n for n in model]
    text = json.dumps(model, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def model_current(st: Stp, pinned_model: Any) -> bool:
    """Whether a run's `read.model` agrees with the file: the digest now, or the legacy form of it."""
    return pinned_model == model_digest(st) or pinned_model == model_digest(st, legacy=True)


def company_read(n: dict) -> dict | None:
    """The company figure an item holds as read, `{value, etag, at}`: a quantity's `read` beside a company `from`, or
    the `read` inside an estimate's company `around`. None when the item cites no company figure."""
    if n.get("type") == "estimate":
        a = n.get("around")
        if isinstance(a, dict) and isinstance(a.get("ref"), str):
            return a["read"] if isinstance(a.get("read"), dict) else {}
        return None
    f = n.get("from")
    if isinstance(f, dict) and isinstance(f.get("ref"), str):
        return n["read"] if isinstance(n.get("read"), dict) else {}
    return None


def company_cited(st: Stp) -> list[str]:
    """The items whose company figure a run pins (`read.company`, by item id): quantities citing the company, and
    estimates proposed around a company figure."""
    return [n["id"] for n in st.nodes if isinstance(n, dict) and n.get("type") in ("quantity", "estimate")
            and isinstance(n.get("id"), str) and company_read(n) is not None]


#: What a screen and the checks say of an option the latest run has not run (ruled 2026-12-17).
NOT_RUN_YET = "Not run yet"


def latest_run(st: Stp) -> dict | None:
    """The run made last: the latest `at`, and of two at the same second the one further down the file."""
    runs = st.items("run")
    return max(enumerate(runs), key=lambda x: (str(x[1].get("at")), x[0]))[1] if runs else None


def not_run_yet(st: Stp) -> list[str]:
    """The options added after the latest run, which it has no result for: shown as "Not run yet". Empty when the
    file holds no run (nothing has been run, so nothing is behind)."""
    latest = latest_run(st)
    if latest is None:
        return []
    ran = {r.get("option") for r in latest.get("results") or [] if isinstance(r, dict)}
    return [o["id"] for o in options(st) if isinstance(o.get("id"), str) and o["id"] not in ran]


def stage_held(st: Stp) -> str:
    """The furthest stage the file holds: solved, decision, run, estimates, options or map."""
    if st.header.get("solution") is not None or any(isinstance(d.get("settled"), dict) for d in st.items("decision")):
        return "solved"
    if st.items("decision"):
        return "decision"
    if st.items("run"):
        return "run"
    if any(st.items(k) for k in ("quantity", "estimate", "link", "passmark")):
        return "estimates"
    if options(st):
        return "options"
    return "map"


def sip_name(estimate_id: str) -> str:
    """The name of an estimate's SIP in the library: its slug, hyphens made underscores (cut-second -> cut_second)."""
    return estimate_id.split("/", 1)[-1].replace("-", "_")


def _pct(e: dict) -> float:
    p = e.get("percentiles")
    return p[0] / 100 if isinstance(p, list) and p and _num(p[0]) else 0.1


def _fit(e: dict) -> list[float]:
    if "data" in e:
        terms = e.get("terms", 5)
        return sipmath.fit_data(list(e["data"]), terms=terms, lower=e.get("floor"), upper=e.get("ceiling"))
    return sipmath.fit_three(e["low"], e["mid"], e["high"], p=_pct(e), lower=e.get("floor"), upper=e.get("ceiling"))


def _rho(link: dict) -> float:
    s = link.get("strength")
    r = STRENGTH[s] if isinstance(s, str) and s in STRENGTH else float(s)
    return -r if link.get("moves") == "apart" else r


def cites(f: Any) -> bool:
    """A `from` (or an estimate's `around`) in either form a citation takes: `{source, where}` (a published source) or `{ref, field}` (a
    company's)."""
    if not isinstance(f, dict):
        return False
    company = isinstance(f.get("ref"), str) and bool(f["ref"].strip())
    published = isinstance(f.get("source"), str) and bool(f["source"].strip()) and bool(f.get("where"))
    return company or published


def estimate_from_neither(eid: str) -> str:
    """`figure-cited`'s sentence for an estimate's `from` in neither form; the tools refuse with it too."""
    return (f"An estimate cites the data it is fitted from as {{source, where}} or {{ref, field}}; {eid}'s from is "
            f"neither.")


def around_neither(eid: str) -> str:
    """`figure-cited`'s sentence for an `around` in neither form; the operations refuse with it too."""
    return (f"An estimate's around cites the one figure its range is proposed around, as {{ref, field}} with read or "
            f"{{source, where}} with value; {eid}'s around is neither.")


def around_with_data(eid: str) -> str:
    return (f"{eid} is fitted from data, and around goes with a range: a range proposed around one figure cites it "
            f"with around, data cite where they come from with from.")


def around_with_from(eid: str) -> str:
    return (f"{eid} has both from and around: from cites the data an estimate is fitted from, around the one figure a "
            f"range is proposed around. Keep one.")


def around_observed(eid: str) -> str:
    return (f"{eid} is a range proposed around one figure, so it is assumed until the person accepts it, then given; "
            f"never observed (observed is a fit to the data from cites).")


def library_sips(st: Stp) -> tuple[list[dict], list[dict]]:
    """The SIPs and links the library beside the file must hold, ready for `sipmath.write_library`: one SIP per
    estimate (named by `sip_name`, its stream `var` under the header's entity), and each link's figure. Raises
    `sipmath.Refused` for an estimate that cannot be fitted."""
    lib = st.header.get("library") if isinstance(st.header.get("library"), dict) else {}
    entity = lib.get("entity", 0)
    units = {q.get("id"): q.get("unit") for q in quantities(st)}
    sips = []
    for e in st.items("estimate"):
        s = {"name": sip_name(e["id"]), "a": _fit(e), "lower": e.get("floor"), "upper": e.get("ceiling"),
             "entity": entity, "var_id": e["var"]}
        if units.get(e.get("of")):
            s["unit"] = units[e.get("of")]
        sips.append(s)
    links = [{"between": [sip_name(x) for x in ln["between"]], "rho": _rho(ln)} for ln in st.items("link")]
    return sips, links


def _formula_text(st: Stp, q: dict, ids: set[str]) -> tuple[str, Any]:
    """A quantity's formula as ("formula", Formula), ("prose", text), ("reference", Formula of the item it names) or
    ("none", None). Raises FormulaError."""
    if "formula" not in q:
        return "none", None
    kind, v = formula.formula_field(q["formula"], ids)
    if kind == "reference":
        other = st.item(v) or {}
        if not isinstance(other.get("formula"), str):
            raise formula.FormulaError(f'{v} gives no formula in arithmetic.')
        return "reference", formula.parse(other["formula"])
    return kind, v


def _statements(st: Stp, option: dict | None) -> list:
    """The statements of an option's model: its sets, then every quantity's formula it does not set."""
    ids = {n.get("id") for n in st.nodes if isinstance(n, dict)}
    out: list = []
    sets = option.get("sets") if option else None
    if isinstance(sets, str) and sets.strip():
        out += list(formula.parse(sets).statements)
    for q in quantities(st):
        kind, f = _formula_text(st, q, ids)
        if kind in ("formula", "reference"):
            out += list(f.statements)
    return out


def _constants(st: Stp) -> dict[str, Any]:
    env: dict[str, Any] = {}
    for q in quantities(st):
        sym = q.get("symbol")
        if not isinstance(sym, str):
            continue
        frm = q.get("from") if isinstance(q.get("from"), dict) else None
        if frm and "ref" in frm and isinstance(q.get("read"), dict) and _num(q["read"].get("value")):
            env[sym] = q["read"]["value"]
        elif _num(q.get("value")):
            env[sym] = q["value"]
    return env


def order(st: Stp, option_id: str | None = None) -> list[str]:
    """The quantities in dependency order under an option (or under none): every quantity after what its formula or
    the option's sets reads. Raises StpError on a quantity that depends on itself."""
    opt = st.item(option_id) if option_id else None
    by_sym = _symbols(st)
    deps: dict[str, set] = {s: set() for s in by_sym}
    for stmt in _statements(st, opt):
        for w in formula.writes(stmt):
            if w in deps:
                deps[w] |= {r for r in formula.reads(stmt) if r in by_sym and r != w}
    out: list[str] = []
    state: dict[str, int] = {}

    def visit(s: str, trail: list[str]) -> None:
        if state.get(s) == 2:
            return
        if state.get(s) == 1:
            cyc = trail[trail.index(s):] + [s]
            raise StpError("A quantity depends on itself: " + " reads ".join(cyc) + ".")
        state[s] = 1
        for r in sorted(deps[s], key=list(by_sym).index):
            visit(r, trail + [s])
        state[s] = 2
        out.append(by_sym[s]["id"])
    for s in by_sym:
        visit(s, [])
    return out


def _env_at(st: Stp, option: dict | None, figure: str) -> dict[str, Any] | None:
    """The model under an option with every estimate at one figure (low or high); None if it cannot be worked out."""
    env = _constants(st)
    for qid, e in estimates_for(st, option.get("id") if option else None).items():
        q = st.item(qid) or {}
        if "data" in e and isinstance(e["data"], list) and e["data"]:
            v = min(e["data"]) if figure == "low" else max(e["data"])
        else:
            v = e.get(figure)
        if isinstance(q.get("symbol"), str) and _num(v):
            env[q["symbol"]] = v
    try:
        return dict(formula.settle(_statements(st, option), env))
    except (formula.FormulaError, StpError):
        return None


def _passmark_symbol(st: Stp, p: dict) -> str | None:
    q = st.item(p.get("of")) if isinstance(p.get("of"), str) else None
    return q.get("symbol") if q and isinstance(q.get("symbol"), str) else None


def fixed_under_baseline(st: Stp) -> set[str]:
    """The passmarks the baseline is not scored against: their measure comes out the same under the baseline with every
    estimate at its low figure as at its high figure (a gain over "as it is" is always nothing for it)."""
    base = baseline(st)
    if base is None:
        return set()
    lo, hi = _env_at(st, base, "low"), _env_at(st, base, "high")
    if lo is None or hi is None:
        return set()
    out = set()
    for p in st.items("passmark"):
        s = _passmark_symbol(st, p)
        if s and s in lo and s in hi and _num(lo[s]) and _num(hi[s]) and \
                math.isclose(lo[s], hi[s], rel_tol=1e-12, abs_tol=1e-12):
            out.add(p["id"])
    return out


def _sig(x: float) -> float:
    return float(f"{x:.6g}")


def _ranks(xs: list[float]) -> list[float]:
    idx = sorted(range(len(xs)), key=xs.__getitem__)
    r = [0.0] * len(xs)
    i = 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and xs[idx[j + 1]] == xs[idx[i]]:
            j += 1
        for k in range(i, j + 1):
            r[idx[k]] = (i + j) / 2
        i = j + 1
    return r


def _rank_corr(x: list[float], y: list[float]) -> float:
    rx, ry = _ranks(x), _ranks(y)
    n = len(x)
    mx, my = math.fsum(rx) / n, math.fsum(ry) / n
    sxy = math.fsum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = math.fsum((a - mx) ** 2 for a in rx)
    syy = math.fsum((b - my) ** 2 for b in ry)
    return sxy / math.sqrt(sxx * syy) if sxx and syy else 0.0


def reads_under(st: Stp, option: dict | None, symbol: str) -> set[str]:
    """The symbols a quantity is computed from under an option, through every formula and set it reads, step by step
    (itself not included). A quantity only linked with one of these is not among them."""
    deps: dict[str, set[str]] = {}
    for stmt in _statements(st, option):
        for w in formula.writes(stmt):
            deps.setdefault(w, set()).update(r for r in formula.reads(stmt) if r != w)
    seen: set[str] = set()
    todo = [symbol]
    while todo:
        for r in deps.get(todo.pop(), ()):
            if r not in seen:
                seen.add(r)
                todo.append(r)
    seen.discard(symbol)
    return seen


def _measures(st: Stp) -> list[dict]:
    """The quantities a run gives a range for: every outcome, and every passmark's measure, in file order."""
    wanted = {q["id"] for q in quantities(st) if q.get("outcome") is True}
    wanted |= {p.get("of") for p in st.items("passmark")}
    return [q for q in quantities(st) if q.get("id") in wanted]


def recompute(st: Stp, library: dict | str | bytes, trials: int | None = None) -> list[dict]:
    """A run's results worked out again from the file and its library: one per option, each with its chances (a share
    of the trials, to 4 decimals), its ranges (p10, p50, p90 and mean, to 6 significant digits) and what moved each
    measure (the three strongest rank correlations, to 2 decimals, none below 0.1). Every option is run on the same
    trials. `moved-by` names only quantities the measure is computed from under that option (`reads_under`): a
    quantity linked with one of them, but not read, moves with it and is not named. Raises StpError or
    sipmath.Refused when the model cannot be run."""
    lib = sipmath.read_library(library).data if not isinstance(library, dict) else library
    lhead = st.header.get("library") if isinstance(st.header.get("library"), dict) else {}
    n = trials or lhead.get("trials") or TRIALS
    draws = sipmath.generate(lib, n)
    fixed = fixed_under_baseline(st)
    passmarks = [(p, formula.parse(p["test"]).statements[0].expr) for p in st.items("passmark")]
    measures = _measures(st)
    results = []
    for o in options(st):
        est = estimates_for(st, o["id"])
        inputs: list[tuple[str, str, list[float]]] = []
        for qid, e in est.items():
            q = st.item(qid) or {}
            name = sip_name(e["id"])
            if name not in draws:
                raise StpError(f"The library has no SIP for {e['id']} ({name}).")
            inputs.append((qid, q["symbol"], draws[name]))
        stmts = _statements(st, o)
        base = _constants(st)
        rows = []
        for i in range(n):
            env = dict(base)
            for _, sym, col in inputs:
                env[sym] = col[i]
            try:
                formula.settle(stmts, env)
            except formula.FormulaError as err:
                raise StpError(f"Under {o['id']}, trial {i + 1} cannot be worked out: {err}") from None
            rows.append(env)
        res: dict[str, Any] = {"option": o["id"], "chances": {}, "ranges": {}, "moved-by": {}}
        for p, expr in passmarks:
            if o.get("baseline") is True and p["id"] in fixed:
                continue
            hits = sum(1 for env in rows if formula.evaluate(expr, env) is True)
            res["chances"][p["id"]] = round(hits / n, 4)
        for q in measures:
            ys = [float(env[q["symbol"]]) for env in rows]
            s = sipmath.summary(ys)
            res["ranges"][q["id"]] = {k: _sig(s[k]) for k in ("p10", "p50", "p90", "mean")}
            moved: list = []
            if len(set(ys)) > 1:
                pulls = []
                used = reads_under(st, o, q["symbol"]) | {q["symbol"]}   # an estimated measure moves with itself
                for qid, sym, col in inputs:
                    if sym not in used:
                        continue             # not what this outcome is computed from here, if only linked with it
                    rc = _rank_corr(col, ys)
                    if abs(rc) >= 0.1:
                        pulls.append((-abs(rc), qid, rc))
                moved = [{"quantity": qid, "pull": round(rc, 2)} for _, qid, rc in sorted(pulls)[:3]]
            res["moved-by"][q["id"]] = moved
        results.append(res)
    return results


def _sha_text(data: str | bytes) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


def run_stale(st: Stp, run: dict, *, map_bytes: bytes | None = None, library_bytes: bytes | None = None) -> list[str]:
    """What changed since a run was made, in words (empty: the run is current). The model digest, the company figures,
    and (when given) the map's and the library's bytes."""
    pin = pinned(run)
    why = []
    if not model_current(st, pin["model"]):
        why.append("an option, quantity, estimate, link or passmark changed")
    for qid, said in (pin["company"] or {}).items():
        now = company_read(st.item(qid) or {}) or {}
        if isinstance(said, dict) and (said.get("value") != now.get("value") or said.get("etag") != now.get("etag")):
            why.append(f"the company figure of {qid}")
    for what, data in (("map", map_bytes), ("library", library_bytes)):
        p = pin[what] if isinstance(pin[what], dict) else {}
        if data is not None and p.get("sha256") != _sha_text(data):
            why.append(f"the {what}")
    return why


def shown(value: Any, unit: Any = None) -> str:
    """A figure as a screen shows it: a share as a percentage, anything else to at most six significant digits (with
    thousands commas; from a million on, to the unit). A whole count is shown whole (200, not 200.0); a count that is
    not whole is shown as given, as any other figure is (1.5 stays 1.5: a count is never rounded, on screen or in the
    file)."""
    if not _num(value):
        return str(value)
    if unit == "count" and float(value).is_integer():
        return f"{int(value):,}"
    if unit == "share":
        return f"{value:.0%}"
    return f"{value:,.6g}" if abs(value) < 1e6 else f"{value:,.0f}"


# ====================================================================================================================
# The checks
# ====================================================================================================================

@dataclass
class Finding:
    check: str
    severity: str           # error, warning, note
    item: str               # the item's id, or "" for the header
    field: str
    message: str

    def __str__(self) -> str:
        where = self.item or "header"
        return f"{self.severity}: {self.check}: {where}{'#' + self.field if self.field else ''}: {self.message}"


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    not_run: list[str] = field(default_factory=list)

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "error"]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def checks(self) -> set[str]:
        return {f.check for f in self.findings}


def _walk(v: Any, path: str) -> list[Any]:
    """Every value at a dotted path, walking lists."""
    cur = [v]
    for part in path.split("."):
        nxt = []
        for c in cur:
            if isinstance(c, list):
                c = [x.get(part) for x in c if isinstance(x, dict) and part in x]
                for x in c:
                    nxt.extend(x if isinstance(x, list) else [x])
            elif isinstance(c, dict) and part in c:
                x = c[part]
                nxt.extend(x if isinstance(x, list) else [x])
        cur = nxt
    return cur


def _pending(v: Any) -> bool:
    return isinstance(v, dict) and set(v) == {"pending"}


def _walk_pending(v: Any, path: str = ""):
    if _pending(v):
        yield path or "node", v["pending"]
    elif isinstance(v, dict):
        for k, x in v.items():
            yield from _walk_pending(x, f"{path}.{k}" if path else str(k))
    elif isinstance(v, list):
        for n, x in enumerate(v):
            yield from _walk_pending(x, f"{path}[{n}]")


_FIG_PCT = re.compile(r"(?<![\w.,])(\d+(?:\.\d+)?)\s*%")
_FIG_IN = re.compile(r"(?<![\w.,])(\d+)\s+(?:chances?\s+)?in\s+(10|100|1,?000)\b")
_FIG_NUM = re.compile(r"(?<![\w.])(-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+\.\d+)(?![\w])")


def _figures_of(text: str) -> list[tuple[str, str, float, int]]:
    """The figures written in digits in a decision's because: (as written, kind, value, decimals); kind is pct, in or
    num. Bare small whole numbers and years are words of the prose and are not read."""
    out = []
    rest = text
    for m in _FIG_PCT.finditer(text):
        v = m.group(1)
        out.append((m.group(0), "pct", float(v), len(v.split(".")[1]) if "." in v else 0))
    rest = _FIG_PCT.sub(" ", rest)
    for m in _FIG_IN.finditer(rest):
        out.append((m.group(0), "in", float(m.group(1)) / float(m.group(2).replace(",", "")),
                    len(m.group(2).replace(",", "")) - 1))
    rest = _FIG_IN.sub(" ", rest)
    for m in _FIG_NUM.finditer(rest):
        v = m.group(1).replace(",", "")
        out.append((m.group(0), "num", float(v), len(v.split(".")[1]) if "." in v else 0))
    return out


class _Lint:
    def __init__(self, st: Stp, map_bytes: bytes | None, library_bytes: bytes | None):
        self.st, self.rep = st, Report()
        self.now = _now()
        self.map_bytes, self.library_bytes = map_bytes, library_bytes
        self.ids: dict[str, dict] = {}
        for n in st.nodes:
            if isinstance(n, dict) and isinstance(n.get("id"), str):
                self.ids.setdefault(n["id"], n)
        self.syms = _symbols(st)
        self.opts = options(st)
        self.map = None
        if map_bytes is not None:
            try:
                from . import girraph
                self.map = girraph.loads(map_bytes.decode("utf-8-sig"))
            except Exception as e:      # the map's own reader says what is wrong with it
                self.add("option-takes", "", "map", f"The map cannot be read: {e}")
        self.library: dict | None = None
        self.runnable: dict[str, bool] = {}
        self.stale: dict[str, list[str]] = {}
        if library_bytes is not None:
            try:
                self.library = sipmath.read_library(library_bytes).data
            except sipmath.Refused as e:
                self.add("library-derived", "", "library", str(e))

    def add(self, check: str, iid: str, fld: str, msg: str, severity: str | None = None) -> None:
        sev = severity or ("warning" if check in WARNINGS else "error")
        self.rep.findings.append(Finding(check, sev, iid, fld, msg))

    def kind_of(self, iid: Any) -> str | None:
        n = self.ids.get(iid) if isinstance(iid, str) else None
        return n.get("type") if n else None

    # ---- the envelope

    def envelope(self) -> None:
        seen: set[str] = set()
        for n in self.st.nodes:
            if not isinstance(n, dict) or not isinstance(n.get("id"), str):
                self.add("id-grammar", "", "nodes", f"Every item is a mapping with an id; {n!r} is not.")
                continue
            iid = n["id"]
            if iid in seen:
                self.add("duplicate-id", iid, "id", f"{iid} is given twice: the first is read, the second ignored.")
                continue
            seen.add(iid)
            m = _ID.match(iid)
            if not m:
                self.add("id-grammar", iid, "id", f"{iid} is not written <module>:<kind>/<slug>.")
                continue
            mod, kind = m.group(1), m.group(2)
            if mod not in KINDS:
                self.add("id-module", iid, "id", f"{mod} is not a module of stp/1: its modules are O, E, R, S, D.")
                continue
            if kind not in KINDS[mod]:
                self.add("type", iid, "type", f"{kind!r} is not a {mod} kind ({', '.join(KINDS[mod])}).")
                continue
            if n.get("type") != kind:
                self.add("type-prefix", iid, "type", f"type is {kind}, as the id says.")
            for k in REQUIRED.get(kind, ("id", "type")):
                if k not in n:
                    self.add("identity-min", iid, k, f"missing {k}")
            for key, allowed in (("status", ("active", "dormant", "planned", "retired")),
                                 ("visibility", ("public", "internal", "restricted"))):
                if key in n and not _pending(n[key]) and n[key] not in allowed:
                    self.add(key, iid, key, f"must be one of {', '.join(allowed)}")
            for fpath in ("links",) + REFS.get(kind, ()):
                for v in _walk(n, fpath):
                    self.ref(iid, fpath, v)
            if "stance" in n and not _pending(n["stance"]) and n["stance"] not in STANCES:
                self.add("closed-list", iid, "stance", f"stance = {n['stance']!r}: must be one of "
                                                       f"{', '.join(STANCES)}")
            if kind == "link" and "moves" in n and n["moves"] not in ("together", "apart"):
                self.add("closed-list", iid, "moves", f"moves = {n['moves']!r}: must be one of together, apart")
            for fpath, q in _walk_pending(n):
                if not (isinstance(q, str) and q.strip()):
                    self.add("pending-shape", iid, fpath, f'{fpath}: an open question is {{pending: "<the '
                                                          f'question>"}}, not {q!r}', "warning")

    def ref(self, iid: str, fpath: str, v: Any) -> None:
        if v is None or _pending(v) or v in ("none", "self"):
            return
        if isinstance(v, dict):
            v = v.get("to") or v.get("id")
            if v is None:
                return
        if not isinstance(v, str) or not _ID.match(v):
            self.add("ref-grammar", iid, fpath, f"{fpath} = {v!r} is not an id")
        elif v not in self.ids:
            self.add("ref-unresolved", iid, fpath, f"{fpath} -> {v} does not exist")

    # ---- the header and the stage

    def header(self) -> None:
        h = self.st.header
        for k in h:
            if k not in HEADER_KEYS:
                self.add("catalog-key", "", k, f"{k} is not a header key of stp/1 (kept, ignored)", "note")
        need = {"id": "stp/<slug>", "name": "the problem in a line", "map": "{path, issue}",
                "stage": "one of " + ", ".join(STAGES)}
        for k, what in need.items():
            if k not in h:
                self.add("header-shape", "", k, f"The header needs {k}: {what}.")
        if "id" in h and not (isinstance(h["id"], str) and re.match(r"^stp/[A-Za-z0-9][A-Za-z0-9._-]*$", h["id"])):
            self.add("catalog-key", "", "id", f"id {h['id']!r} is not stp/<slug>")
        if "stage" in h and h["stage"] not in STAGES:
            self.add("catalog-key", "", "stage", f"stage: {h['stage']!r} must be one of {', '.join(STAGES)}")
        if "sample" in h and not isinstance(h["sample"], bool):
            self.add("catalog-key", "", "sample", f"sample: {h['sample']!r} must be one of true, false")
        mp = h.get("map")
        if "map" in h:
            if not isinstance(mp, dict) or not isinstance(mp.get("path"), str) or not isinstance(mp.get("issue"), str):
                self.add("header-shape", "", "map", "The header needs map: {path, issue}, the map beside the file and "
                                                    "its root issue.")
            elif "confirmed" in mp:
                c = mp["confirmed"]
                if not (isinstance(c, dict) and c.get("at") and c.get("by") and isinstance(c.get("sha256"), str)
                        and _SHA.match(c["sha256"])):
                    self.add("header-shape", "", "map.confirmed", "map.confirmed needs at, by and sha256 (64 hex "
                                                                  "characters).")
        estimates = self.st.items("estimate")
        lib = h.get("library")
        if "library" in h or estimates:
            if not isinstance(lib, dict) or not isinstance(lib.get("path"), str):
                self.add("header-shape", "", "library", "The header needs library: {path, entity, trials}, the "
                                                        "library beside the file.")
            else:
                if "entity" in lib and not _whole(lib["entity"], 0):
                    self.add("header-shape", "", "library.entity", "library.entity must be a whole number from 0.")
                if "trials" in lib and not _whole(lib["trials"]):
                    self.add("header-shape", "", "library.trials", "library.trials must be a whole number from 1.")
        if "next-var" in h or estimates:
            if not _whole(h.get("next-var")):
                self.add("header-shape", "", "next-var", "next-var must be a whole number from 1.")
        hz = h.get("horizon")
        if "horizon" in h and not (isinstance(hz, dict) and isinstance(hz.get("from"), str)
                                   and _MONTH.match(hz["from"]) and _whole(hz.get("months"))):
            self.add("header-shape", "", "horizon", "The header needs horizon: {from: YYYY-MM, months}.")
        co = h.get("company")
        if "company" in h and not (isinstance(co, dict) and isinstance(co.get("atom"), str)
                                   and re.match(r"^atom/[A-Za-z0-9][A-Za-z0-9._-]*$", co["atom"])
                                   and (co.get("holotype") is None or re.match(r"^holotype/[A-Za-z0-9][A-Za-z0-9._-]*$",
                                                                               str(co["holotype"])))):
            self.add("header-shape", "", "company", "The header needs company: {atom: atom/<slug>, holotype: "
                                                    "holotype/<slug>}.")
        held = stage_held(self.st)
        if h.get("stage") in STAGES and h["stage"] != held:
            self.add("stage-agrees", "", "stage", f"stage says {h['stage']}, but the file holds a {held} stage: write "
                                                  f"stage: {held}.")

    # ---- quantities and formulas

    def formulas(self) -> None:
        names = set(self.syms)
        seen: dict[str, str] = {}
        for q in quantities(self.st):
            s = q.get("symbol")
            if s is None:
                continue
            if not isinstance(s, str) or not _SYMBOL.match(s):
                self.add("symbol-unique", q["id"], "symbol", f"{s} is not a plain name for a formula: use letters, "
                                                             f"digits and underscores, starting with a letter.")
            elif s in formula.WORDS or s in formula.FUNCTIONS:
                self.add("symbol-unique", q["id"], "symbol", f"{s} is a word or function of the formula grammar: "
                                                             f"choose another symbol.")
            elif s in seen:
                self.add("symbol-unique", q["id"], "symbol", f"The symbol {s} is held by {seen[s]} too: give each "
                                                             f"quantity a symbol of its own.")
            else:
                seen[s] = q["id"]
        ids = set(self.ids)
        for q in quantities(self.st):
            if "formula" not in q:
                continue
            try:
                kind, f = _formula_text(self.st, q, ids)
            except formula.FormulaError as e:
                self.add("formula-names", q["id"], "formula", str(e))
                self.runnable[q["id"]] = False
                continue
            if kind == "prose":
                self.runnable[q["id"]] = False
                continue
            text = q["formula"] if kind == "formula" else (self.st.item(q["formula"]) or {}).get("formula", "")
            problems = formula.check(text, names)
            for p in problems:
                self.add("formula-names", q["id"], "formula", p)
            if formula.writes(f) != {q.get("symbol")}:
                self.add("formula-names", q["id"], "formula", f"The formula of {q['id']} must set {q.get('symbol')} "
                                                              f"and nothing else.")
            self.runnable[q["id"]] = not problems
            if q.get("unit") == "count":
                for stmt in f.statements:
                    expr = getattr(stmt, "expr", None)
                    if isinstance(expr, formula.Call) and expr.func in ("round", "floor", "ceiling"):
                        self.add("count-unrounded", q["id"], "formula",
                                 f"{q['id']} counts, and its formula rounds: keep the fraction in the file; a screen "
                                 f"shows it too.")
        for o in self.opts:
            sets = o.get("sets")
            if sets is None:
                continue
            if not isinstance(sets, str):
                self.add("formula-names", o["id"], "sets", "sets is a formula in words of arithmetic.")
                continue
            for p in formula.check(sets, names):
                self.add("formula-names", o["id"], "sets", p)
            try:
                w = formula.writes(formula.parse(sets))
            except formula.FormulaError:
                continue
            for n in sorted(w - names):
                self.add("sets-declared", o["id"], "sets", f"{o['id']} sets {n}, which is not a declared quantity: "
                                                           f"declare it as an E:quantity with that symbol.")
        set_by_options = set()
        for o in self.opts:
            try:
                set_by_options |= formula.writes(formula.parse(o["sets"])) if isinstance(o.get("sets"), str) else set()
            except formula.FormulaError:
                pass
        for q in quantities(self.st):
            if q.get("stance") == "derived" and "formula" not in q and q.get("symbol") not in set_by_options:
                self.add("derived-shown", q["id"], "formula", f"{q['id']} is derived: show how, in a formula.")

    def sources(self) -> None:
        need = STAGES.index(self.st.header["stage"]) >= STAGES.index("run") \
            if self.st.header.get("stage") in STAGES else bool(self.st.items("run"))
        need = need or bool(self.st.items("run"))
        behind = set(not_run_yet(self.st))
        for o in self.opts or [None]:
            oid = o["id"] if o else None
            try:
                sets = formula.writes(formula.parse(o["sets"])) if o and isinstance(o.get("sets"), str) else set()
            except formula.FormulaError:
                sets = set()
            est = estimates_for(self.st, oid)
            graph: dict[str, set] = {}
            reach = self.reach(o)
            for q in quantities(self.st):
                srcs = []
                if isinstance(q.get("from"), dict):
                    srcs.append("its cited figure")
                elif "value" in q:
                    srcs.append("value")
                if "formula" in q:
                    srcs.append("formula")
                if q["id"] in est:
                    srcs.append(est[q["id"]]["id"])
                if q.get("symbol") in sets:
                    srcs.append(f"{oid}'s sets")
                under = oid or "no option"
                if len(srcs) > 1:
                    self.add("one-source", q["id"], "", f"Under {under}, {q['id']} has a value from both {srcs[0]} "
                                                        f"and {srcs[1]}: keep one.")
                elif need and o is not None and q.get("symbol") in reach and \
                        (not srcs or (srcs == ["formula"] and not self.runnable.get(q["id"], True))):
                    said = (f"Under {under}, nothing gives {q['id']} a value: give it a value, a formula in "
                            f"arithmetic, a cited figure or an estimate.")
                    if oid in behind:       # an option added after the latest run: work under way, not a fault
                        self.add("one-source", q["id"], "", f"{NOT_RUN_YET}: {said} A new run waits for it.",
                                 "warning")
                    else:
                        self.add("one-source", q["id"], "", said)
            try:
                stmts = _statements(self.st, o)
            except (formula.FormulaError, StpError):
                continue
            for stmt in stmts:
                for w in formula.writes(stmt):
                    graph.setdefault(w, set()).update(r for r in formula.reads(stmt) if r in self.syms)
            self.cycles(graph, under=oid or "no option")

    def reach(self, o: dict | None) -> set[str]:
        """The symbols a run needs under an option: every measure, what the passmarks read, and what those read."""
        want = {q["symbol"] for q in _measures(self.st) if isinstance(q.get("symbol"), str)}
        for p in self.st.items("passmark"):
            try:
                want |= set(formula.reads(formula.parse(p["test"]))) if isinstance(p.get("test"), str) else set()
            except formula.FormulaError:
                pass
        try:
            stmts = _statements(self.st, o)
        except (formula.FormulaError, StpError):
            return want
        todo = list(want)
        while todo:
            s = todo.pop()
            for stmt in stmts:
                if s in formula.writes(stmt):
                    for r in formula.reads(stmt):
                        if r not in want:
                            want.add(r)
                            todo.append(r)
        return want

    def cycles(self, graph: dict[str, set], under: str) -> None:
        state: dict[str, int] = {}
        found: set[frozenset] = set()

        def visit(s: str, trail: list[str]) -> None:
            if state.get(s) == 1:
                cyc = trail[trail.index(s):] + [s]
                key = frozenset(cyc)
                if key not in found:
                    found.add(key)
                    q = self.syms[s]["id"] if s in self.syms else s
                    self.add("no-cycle", q, "formula", f"Under {under}, {q} depends on itself: "
                                                       f"{' reads '.join(cyc)}.")
                return
            if state.get(s) == 2:
                return
            state[s] = 1
            for r in sorted(graph.get(s, ())):
                visit(r, trail + [s])
            state[s] = 2
        for s in sorted(graph):
            visit(s, [])

    def figures(self) -> None:
        self.observed_estimates()
        co = self.st.header.get("company")
        atom = co.get("atom") if isinstance(co, dict) else None
        for q in quantities(self.st):
            if "from" not in q:
                continue
            f = q["from"]
            company = isinstance(f, dict) and isinstance(f.get("ref"), str)
            published = isinstance(f, dict) and isinstance(f.get("source"), str) and bool(f.get("where"))
            if not (company or published):
                self.add("figure-cited", q["id"], "from", f"A cited figure is {{ref, field}} with read, or {{source, "
                                                          f"where}} with value; {q['id']}'s from is neither.")
                continue
            if published and not company:
                if not _num(q.get("value")):
                    self.add("figure-cited", q["id"], "value", f"{q['id']} cites a published figure and needs its "
                                                               f"value.")
                continue
            self.company_ref(q["id"], f["ref"], atom)
            rd = q.get("read")
            if not (isinstance(rd, dict) and _num(rd.get("value")) and isinstance(rd.get("etag"), str)
                    and rd.get("at")):
                self.add("company-ref", q["id"], "read", f"{q['id']} cites the company and needs read: {{value, "
                                                         f"etag, at}}.")
        for e in self.st.items("estimate"):        # an estimate's company data is held as a quantity's figure is
            f = e.get("from")
            if cites(f) and isinstance(f.get("ref"), str) and f["ref"].strip():
                self.company_ref(e["id"], f["ref"], atom)
            if "around" in e:
                self.around(e, atom)

    def around(self, e: dict, atom: Any) -> None:
        """An estimate's `around`: the one figure a range is proposed around (ruled 2026-12-18, C22). Cited as a
        quantity's figure is, `{ref, field, read}` or `{source, where, value}`; only on a range, never with `from`,
        and never `observed` (it is `assumed` until the person accepts it, then `given`)."""
        eid, a = e["id"], e["around"]
        if _pending(a):
            return
        if not cites(a):
            self.add("figure-cited", eid, "around", around_neither(eid))
            return
        if "data" in e:
            self.add("figure-cited", eid, "around", around_with_data(eid))
        if "from" in e:
            self.add("figure-cited", eid, "around", around_with_from(eid))
        if e.get("stance") == "observed":
            self.add("figure-cited", eid, "stance", around_observed(eid))
        if isinstance(a.get("ref"), str) and a["ref"].strip():
            self.company_ref(eid, a["ref"], atom, "around.ref")
            rd = a.get("read")
            if not (isinstance(rd, dict) and _num(rd.get("value")) and isinstance(rd.get("etag"), str)
                    and rd.get("at")):
                self.add("company-ref", eid, "around.read", f"{eid}'s around cites the company and needs read: "
                                                            f"{{value, etag, at}}.")
        elif not _num(a.get("value")):
            self.add("figure-cited", eid, "around.value", f"{eid}'s around cites a published figure and needs its "
                                                          f"value.")

    def company_ref(self, iid: str, ref: str, atom: Any, fld: str = "from.ref") -> None:
        """`company-ref` on one `from.ref` (a quantity's or an estimate's) or an estimate's `around.ref`: its form,
        and the header's company."""
        m = _COMPANY_REF.match(ref)
        if not m:
            self.add("company-ref", iid, fld, f"{ref} is not a company reference: write ref:atom/<slug>//<id>.")
        elif atom is None:
            self.add("company-ref", iid, fld, f"{iid} cites the company, but the header names none.")
        elif f"atom/{m.group(1)}" != atom:
            self.add("company-ref", iid, fld, f"{ref} cites atom/{m.group(1)}, but the header's company is {atom}.")

    # ---- options and the map

    def options_and_map(self) -> None:
        bases = [o["id"] for o in self.opts if o.get("baseline") is True]
        if self.opts and not bases:
            self.add("option-baseline", "", "nodes", 'The options need "as it is", the one that keeps things as they '
                                                     'are, marked baseline: true.')
        for extra in bases[1:]:
            self.add("option-baseline", extra, "baseline", f"Only one option may be the baseline; {bases[0]} and "
                                                           f"{extra} both say so.")
        for o in self.opts:
            if "short" in o and not _pending(o["short"]) and not _short_fits(o["short"], o.get("name")):
                self.add("identity-min", o["id"], "short", f"{o['id']}'s short is a shorter name for screens, on one "
                                                           f"line and shorter than its name; {o['short']!r} is not.")
        mp = self.st.header.get("map") if isinstance(self.st.header.get("map"), dict) else {}
        if self.opts and not isinstance(mp.get("confirmed"), dict):
            self.add("map-confirmed", "", "map.confirmed", "The file has options, but the map is not confirmed: "
                                                           "confirm it (map.confirmed) first.")
        conf = mp.get("confirmed") if isinstance(mp.get("confirmed"), dict) else {}
        if self.map_bytes is not None and isinstance(conf.get("sha256"), str):
            now = _sha_text(self.map_bytes)
            if now != conf["sha256"]:
                self.add("map-moved", "", "map.confirmed.sha256",
                         f"The map has changed since it was confirmed (sha256 {conf['sha256'][:12]}..., now "
                         f"{now[:12]}...): confirm it again, or say why it moved.")
        nodes = self.map.nodes if self.map is not None else None
        if nodes is None:
            self.rep.not_run.append("option-takes: the map's half (the map is not at hand)")

        def node(iid: str, fld: str, ref: Any, kinds: tuple[str, ...], what: str):
            m = _MAPREF.match(ref) if isinstance(ref, str) else None
            if not m:
                self.add("option-takes", iid, fld, f"{ref!r} is not written map#<node id>.")
                return None
            if nodes is None:
                return None
            n = nodes.get(m.group(1))
            if n is None or n.type not in kinds:
                self.add("option-takes", iid, fld, what.format(ref=ref))
                return None
            return n

        for o in self.opts:
            per_issue: dict[str, str] = {}
            for ref in o.get("takes") or []:
                n = node(o["id"], "takes", ref, ("position",), f"{o['id']} takes {{ref}}, which is not a position of "
                                                                f"the map.")
                if n is not None and n.parent:
                    if n.parent in per_issue:
                        self.add("option-takes", o["id"], "takes",
                                 f"{o['id']} takes two positions on map#{n.parent}: {per_issue[n.parent]} and {ref}. "
                                 f"Two positions on one issue are two options.")
                    else:
                        per_issue[n.parent] = ref
            for ref in o.get("leaves") or []:
                node(o["id"], "leaves", ref, ("issue", "objection"),
                     f"{o['id']} leaves {{ref}}, which is not an issue or an objection of the map.")
        for q in quantities(self.st):
            if "answers" in q:
                node(q["id"], "answers", q["answers"], ("issue",), f"{q['id']} answers {{ref}}, which is not an "
                                                                   f"issue of the map.")

    # ---- estimates, streams and links

    def observed_estimates(self) -> None:
        """An estimate's `from` is written as a quantity's is (an error when it is neither form). An estimate is
        observed only when it is fitted from cited data, in the data form; a range a person gives is given. A
        warning, not an error: files written before the rule do this."""
        for e in self.st.items("estimate"):
            if "from" in e and not cites(e["from"]):
                self.add("figure-cited", e["id"], "from", estimate_from_neither(e["id"]))
            if e.get("stance") != "observed" or "around" in e:     # around observed: an error, `around`'s own
                continue
            if "data" not in e:
                why = "its figures are a range, not fitted from data"
            elif "from" not in e:
                why = "it cites no data (from: {source, where})"
            else:
                continue
            self.add("figure-cited", e["id"], "stance", f"{e['id']} is marked observed, but {why}: mark it given, or "
                                                        f"cite the data it is fitted from.", "warning")

    def estimates(self) -> None:
        seen: dict[tuple, str] = {}
        nv = self.st.header.get("next-var")
        vars_seen: dict[int, str] = {}
        pinned_by: dict[int, tuple[str, str]] = {}
        for r in self.st.items("run"):
            for eid, v in (pinned(r)["streams"] or {}).items():
                if _whole(v):
                    pinned_by.setdefault(v, (r["id"], eid))
        for e in self.st.items("estimate"):
            eid = e["id"]
            if self.kind_of(e.get("of")) != "quantity":
                self.add("estimate-of", eid, "of", f"{eid} is of {e.get('of')}, which is not a quantity.")
            if e.get("under") is not None and self.kind_of(e.get("under")) != "option":
                self.add("estimate-of", eid, "under", f"{eid} is under {e.get('under')}, which is not an option.")
            key = (e.get("of"), e.get("under"))
            if key in seen:
                self.add("estimate-of", eid, "of", f"{e.get('of')} has two estimates under "
                                                   f"{e.get('under') or 'no option'}: {seen[key]} and {eid}.")
            seen.setdefault(key, eid)
            v = e.get("var")
            if not _whole(v):
                self.add("stream-unique", eid, "var", f"{eid}: var must be a whole number from 1.")
            else:
                if v in vars_seen:
                    self.add("stream-unique", eid, "var", f"{vars_seen[v]} and {eid} both draw from stream {v}: give "
                                                          f"the newer one the header's next-var.")
                vars_seen.setdefault(v, eid)
                if _whole(nv) and v >= nv:
                    self.add("stream-unique", eid, "var", f"{eid} draws from stream {v}, but next-var is {nv}: raise "
                                                          f"next-var above every stream.")
                if v in pinned_by and pinned_by[v][1] != eid:
                    rid, other = pinned_by[v]
                    self.add("stream-unique", eid, "var", f"{eid} draws from stream {v}, which {rid} pinned for "
                                                          f"{other}: a stream is never reused; take next-var.")
            self.estimate_range(e)

    def estimate_range(self, e: dict) -> None:
        eid = e["id"]
        lo, hi = e.get("floor"), e.get("ceiling")
        for k in ("floor", "ceiling"):
            if e.get(k) is not None and not _num(e[k]):
                self.add("estimate-range", eid, k, f"{eid}: {k} must be a number.")
                return
        if "data" in e:
            d = e["data"]
            if not (isinstance(d, list) and len(d) >= 3 and all(_num(x) for x in d)):
                self.add("estimate-range", eid, "data", f"{eid}: data is a list of at least three numbers.")
                return
            if "terms" in e and not (_whole(e["terms"], 2) and e["terms"] <= sipmath.MAX_TERMS):
                self.add("estimate-range", eid, "terms", f"{eid}: terms is a whole number from 2 to 16.")
                return
        else:
            three = [e.get(k) for k in ("low", "mid", "high")]
            if not all(_num(x) for x in three):
                self.add("estimate-range", eid, "low", f"{eid} needs low, mid and high, or data.")
                return
            low, mid, high = three
            p = e.get("percentiles")
            if p is not None and not (isinstance(p, list) and len(p) == 3 and all(_num(x) for x in p)
                                      and 0 < p[0] < 50 and p[1] == 50 and math.isclose(p[0] + p[2], 100)):
                self.add("estimate-range", eid, "percentiles", f"{eid}: percentiles are [p, 50, 100 - p], p between "
                                                               f"0 and 50.")
                return
            if not low < mid < high:
                self.add("estimate-range", eid, "low", f"{eid}: the low, middle and high figures must rise: {low}, "
                                                       f"{mid}, {high}.")
                return
            if lo is not None and not lo < low:
                self.add("estimate-range", eid, "floor", f"{eid}: the low figure {low} must be above the floor "
                                                         f"{lo}.")
                return
            if hi is not None and not high < hi:
                self.add("estimate-range", eid, "ceiling", f"{eid}: the high figure {high} must be below the ceiling "
                                                           f"{hi}.")
                return
        try:
            _fit(e)
        except sipmath.Refused as err:
            self.add("estimate-fits", eid, "data" if "data" in e else "mid", f"{eid}: {err}")

    def links(self) -> None:
        good = []
        for ln in self.st.items("link"):
            b = ln.get("between")
            if not (isinstance(b, list) and len(b) == 2 and b[0] != b[1]
                    and all(self.kind_of(x) == "estimate" for x in b)):
                self.add("link-shape", ln["id"], "between", f"{ln['id']} links two different estimates; {b!r} is not "
                                                            f"that.")
                continue
            s = ln.get("strength")
            if not ((isinstance(s, str) and s in STRENGTH) or (_num(s) and 0 < s < 1)):
                self.add("link-shape", ln["id"], "strength", f"{ln['id']}: strength is weak, medium, strong, or a "
                                                             f"figure between 0 and 1.")
                continue
            good.append(ln)
        if not good:
            return
        names = list(dict.fromkeys(x for ln in good for x in ln["between"]))
        idx = {nm: i for i, nm in enumerate(names)}
        m = [[1.0 if i == j else 0.0 for j in range(len(names))] for i in range(len(names))]
        for ln in good:
            a, b = (idx[x] for x in ln["between"])
            m[a][b] = m[b][a] = _rho(ln)
        try:
            sipmath.cholesky(m)
        except sipmath.Refused:
            weakest = min(good, key=lambda ln: abs(_rho(ln)))
            self.add("link-shape", weakest["id"], "strength", f"The links cannot all hold together; the weakest is "
                                                              f"{weakest['id']}: weaken or drop it.")

    # ---- passmarks

    def passmarks(self) -> None:
        for p in self.st.items("passmark"):
            if self.kind_of(p.get("of")) != "quantity":
                self.add("passmark-of", p["id"], "of", f"{p['id']} is of {p.get('of')}, which is not a quantity.")
                continue
            t = p.get("test")
            try:
                f = formula.parse(t) if isinstance(t, str) else None
                if f is None or len(f.statements) != 1 or not isinstance(f.statements[0], formula.Check):
                    raise formula.FormulaError("it is not a single condition")
            except formula.FormulaError as e:
                self.add("passmark-of", p["id"], "test", f"{p['id']}'s test must be one condition: {e}")
                continue
            for msg in formula.check(t, set(self.syms)):
                self.add("formula-names", p["id"], "test", msg)
            sym = _passmark_symbol(self.st, p)
            if sym not in formula.reads(f):
                self.add("passmark-of", p["id"], "test", f"{p['id']}'s test does not read {sym}, the quantity it is "
                                                         f"of.")

    # ---- runs

    def runs(self) -> None:
        fixed = fixed_under_baseline(self.st)
        base = baseline(self.st)
        company = company_cited(self.st)
        if self.st.items("run") and self.library_bytes is None:
            self.rep.not_run.append("run-recomputes and library-derived (the library is not at hand)")
        for r in self.st.items("run"):
            rid = r["id"]
            read = r.get("read") if isinstance(r.get("read"), dict) else {}
            if not (isinstance(read.get("model"), str) and _SHA.match(read["model"])):
                self.add("run-pinned", rid, "read.model", f"{rid} must pin the model's sha256: read.model.")
            for what in ("map", "library"):
                v = read.get(what)
                if not (isinstance(v, dict) and isinstance(v.get("path"), str) and isinstance(v.get("sha256"), str)
                        and _SHA.match(v["sha256"])):
                    self.add("run-pinned", rid, f"read.{what}", f"{rid} must pin the {what}'s path and sha256: "
                                                                f"read.{what}.")
            if not isinstance(read.get("streams"), dict):
                self.add("run-pinned", rid, "read.streams", f"{rid} must pin each estimate's stream: read.streams.")
            # Only a current run is held to the company figures: a run made before a figure was cited is out of date
            # (its model digest no longer agrees), and run-current already says so.
            why = run_stale(self.st, r, map_bytes=self.map_bytes, library_bytes=self.library_bytes)
            pc = read.get("company") if isinstance(read.get("company"), dict) else {}
            for qid in ([] if why else company):
                said = pc.get(qid)
                if not (isinstance(said, dict) and _num(said.get("value")) and isinstance(said.get("etag"), str)):
                    self.add("run-pinned", rid, f"read.company.{qid}", f"{rid} must pin {qid}'s value and etag: "
                                                                       f"read.company.{qid}.")
            if r.get("same-trials") is not True:
                self.add("run-same-trials", rid, "same-trials", f"{rid} must say same-trials: true; every option is "
                                                                f"run on the same trials.")
            if not _whole(r.get("trials")):
                self.add("run-same-trials", rid, "trials", f"{rid}: trials must be a whole number from 1.")
            self.stale[rid] = why
            if why:
                self.add("run-current", rid, "read", f"{rid} is out of date: {'; '.join(why)} since it was made. Run "
                                                     f"it again.")
            results = r.get("results") if isinstance(r.get("results"), list) else []
            have: dict[str, dict] = {}
            for res in results:
                oid = res.get("option") if isinstance(res, dict) else None
                if oid in have:
                    self.add("run-same-trials", rid, "results", f"{rid} has two results for {oid}.")
                elif isinstance(oid, str):
                    have[oid] = res
            for oid, res in have.items():
                chances = res.get("chances") if isinstance(res.get("chances"), dict) else {}
                for pid in chances:
                    if base is not None and oid == base["id"] and pid in fixed:
                        q = (self.ids.get(pid) or {}).get("of")
                        self.add("passmark-baseline", rid, "results", f"{rid} scores {pid} for the baseline, but the "
                                                                      f"baseline fixes {q}: leave it out there.")
                if not why:
                    for p in self.st.items("passmark"):
                        if p["id"] not in chances and not (base is not None and oid == base["id"] and p["id"] in fixed):
                            self.add("passmark-baseline", rid, "results", f"{rid} does not score {p['id']} for {oid}.")
            if not why:
                for o in self.opts:
                    if o["id"] not in have:
                        self.add("run-same-trials", rid, "results", f"{rid} has no result for {o['id']}.")
                if self.library is not None and _whole(r.get("trials")):
                    self.recomputes(r, have)

    def recomputes(self, r: dict, have: dict[str, dict]) -> None:
        rid = r["id"]
        try:
            got = recompute(self.st, self.library or {}, r["trials"])
        except (StpError, sipmath.Refused, formula.FormulaError, KeyError, TypeError) as e:
            self.add("run-recomputes", rid, "results", f"{rid} cannot be recomputed: {e}")
            return
        said_n = 0
        for g in got:
            res = have.get(g["option"]) or {}
            for part in ("chances", "ranges", "moved-by"):
                want, said = g[part], res.get(part) if isinstance(res.get(part), dict) else {}
                for k, v in want.items():
                    s = said.get(k)
                    if not _same_figures(s, v):
                        said_n += 1
                        if said_n <= 5:
                            self.add("run-recomputes", rid, f"results.{g['option']}.{part}.{k}",
                                     f"{rid}'s figure {g['option']} {part} {k} is {s!r}; recomputed it is {v!r}.")

    def library_check(self) -> None:
        lib = self.library
        if lib is None:
            return
        for msg in sipmath.calibrated(lib):
            self.add("library-derived", "", "library", msg)
        try:
            sips, links = library_sips(self.st)
        except (sipmath.Refused, KeyError, TypeError, ValueError):
            return                       # estimate-fits and estimate-range say why
        by_name = {s.get("name"): s for s in lib.get("sips") or [] if isinstance(s, dict)}
        rng = {r.get("name"): r for r in (lib.get("U01") or {}).get("rng") or [] if isinstance(r, dict)}
        for e, want in zip(self.st.items("estimate"), sips):
            have = by_name.get(want["name"])
            if have is None:
                self.add("library-derived", e["id"], "", f"The library has no SIP for {e['id']} ({want['name']}).")
                continue
            args = have.get("arguments") or {}
            r = (rng.get("hdr_" + want["name"]) or {}).get("arguments") or {}
            a = args.get("aCoefficients") or []
            # Compared as the writer rounds: the stored coefficients against the fit written by `sipmath.fixed`,
            # by the rule `same_library` keeps (a last bit, or a twelfth digit rounded the other way elsewhere).
            ok = (isinstance(a, list) and all(_num(x) for x in a)
                  and sipmath.same_figures(a, sipmath.fixed([float(y) for y in want["a"]]))
                  and args.get("lowerBound") == want["lower"] and args.get("upperBound") == want["upper"]
                  and r.get("varId") == want["var_id"] and r.get("entity") == want["entity"])
            if not ok:
                self.add("library-derived", e["id"], "", f"The library's SIP for {e['id']} does not match its "
                                                         f"figures: make the library again.")
        cells = {}
        for gv in lib.get("globalVariables") or []:
            if isinstance(gv, dict) and gv.get("name") == "links":
                for c in (gv.get("value") or {}).get("matrix") or []:
                    if c.get("row") != c.get("col"):
                        cells[frozenset((c.get("row"), c.get("col")))] = c.get("value")
        for ln, want in zip(self.st.items("link"), links):
            v = cells.get(frozenset(want["between"]))
            if not (_num(v) and math.isclose(v, want["rho"])):
                self.add("library-derived", ln["id"], "", f"The library's link for {ln['id']} does not match it: make "
                                                          f"the library again.")

    # ---- the decision and the solution

    def decision_date(self, did: str, d: dict) -> str | None:
        """A decision's `on`, as the tools write it: a day or a month, never after today. The written date, or None."""
        if "on" not in d:
            return None
        made = written_date(d["on"])
        if made is None:
            self.add("decision-shape", did, "on", f"{did}'s on is a date, written {DATE_FORM}; {d['on']!r} is not.")
        elif date_after(made, self.now):
            self.add("decision-shape", did, "on", f"{did}'s on is {made}, which is after today ({self.now[:10]}): a "
                                                  f"decision is dated when it was made.", "warning")
        return made

    def settled_date(self, did: str, at: Any, made: str | None) -> None:
        """A settling's `at`: the clock's form, or a day or month as `on` is; never after now, nor before the decision."""
        when = written_date(at, stamp=True)
        if when is None:
            self.add("decision-shape", did, "settled.at", f"{did}'s settled.at is the clock's YYYY-MM-DDTHH:MM:SSZ, or "
                                                          f"{DATE_FORM}; {at!r} is not.")
            return
        if date_after(when, self.now):
            self.add("decision-shape", did, "settled.at", f"{did}'s settled.at is {when}, which is after now "
                                                          f"({self.now}): a settling is dated when it was made.",
                     "warning")
        if made and date_before(when, made):
            self.add("decision-shape", did, "settled.at", f"{did} is settled at {when}, before it was made ({made}).")

    def decisions(self) -> None:
        settled = []
        for d in self.st.items("decision"):
            did = d["id"]
            chose = d.get("chose")
            if self.kind_of(chose) != "option":
                self.add("decision-shape", did, "chose", f"{did} chose {chose}, which is not an option.")
            for x in d.get("over") or [] if isinstance(d.get("over"), list) else [d.get("over")]:
                if self.kind_of(x) != "option" or x == chose:
                    self.add("decision-shape", did, "over", f"{did} is chosen over {x}, which is not another option.")
            if not (isinstance(d.get("because"), str) and d["because"].strip()):
                self.add("decision-shape", did, "because", f"{did} needs a because in words.")
            run = self.ids.get(d.get("run")) if isinstance(d.get("run"), str) else None
            if run is None or run.get("type") != "run":
                self.add("decision-shape", did, "run", f"{did} rests on {d.get('run')}, which is not a run.")
                run = None
            made = self.decision_date(did, d)
            if "settled" in d:
                s = d["settled"]
                if not (isinstance(s, dict) and s.get("by") and s.get("at")):
                    self.add("decision-shape", did, "settled", "settled needs by and at.")
                else:
                    settled.append(d)
                    self.settled_date(did, s["at"], made)
            for n, wc in enumerate(d.get("would-change") or []):
                qid = wc.get("quantity") if isinstance(wc, dict) else None
                if self.kind_of(qid) != "quantity":
                    self.add("would-change-quantity", did, f"would-change[{n}]", f"{did}'s would-change names {qid}, "
                                                                                 f"which is not a quantity.")
                elif run is not None:
                    moved = {m.get("quantity") for res in run.get("results") or [] if isinstance(res, dict)
                             for lst in _moved_lists(res.get("moved-by")) for m in lst if isinstance(m, dict)}
                    if qid not in moved:
                        self.add("would-change-moved", did, f"would-change[{n}]",
                                 f"{did}'s would-change names {qid}, which the run does not show moving any result.")
            if run is None:
                continue
            if self.stale.get(run["id"]):
                self.add("decision-current", did, "run", f"{did} rests on {run['id']}, which is out of date.")
            figs = []
            for res in run.get("results") or []:
                if isinstance(res, dict):
                    figs += [("chance", v) for v in (res.get("chances") or {}).values() if _num(v)]
                    figs += [("figure", v) for r in (res.get("ranges") or {}).values() if isinstance(r, dict)
                             for v in r.values() if _num(v)]
            for written, kind, v, dec in _figures_of(d.get("because") or ""):
                if not _figure_shown(kind, v, dec, figs):
                    self.add("because-from-run", did, "because", f"{did}'s because says {written.strip()}, which its "
                                                                 f"run does not show.")
        sol = self.st.header.get("solution")
        if settled:
            latest = max(settled, key=lambda d: str(d["settled"]["at"]))
            if sol is None:
                self.add("solution-settled", "", "solution", f"{latest['id']} is settled, so the header needs "
                                                             f"solution: {latest.get('chose')}.")
            elif sol != latest.get("chose"):
                self.add("solution-settled", "", "solution", f"solution is {sol}, but the latest settled decision, "
                                                             f"{latest['id']}, chose {latest.get('chose')}.")
        elif sol is not None:
            self.add("solution-settled", "", "solution", f"solution is {sol}, but no settled decision chose it.")


def _moved_lists(v: Any) -> list[list]:
    """A result's moved-by as lists of {quantity, pull}: one per measure (a mapping), or one list as written."""
    if isinstance(v, dict):
        return [x for x in v.values() if isinstance(x, list)]
    return [v] if isinstance(v, list) else []


def _same_figures(a: Any, b: Any) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same_figures(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same_figures(x, y) for x, y in zip(a, b))
    if _num(a) and _num(b):
        return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9)
    return a == b


def _figure_shown(kind: str, v: float, dec: int, figs: list[tuple[str, float]]) -> bool:
    for what, f in figs:
        if kind == "pct" and what == "chance" and round(f * 100, dec) == v:
            return True
        if kind == "in" and what == "chance" and round(f * 10 ** dec) == round(v * 10 ** dec):
            return True
        if kind == "num" and round(abs(f), dec) == abs(v):
            return True
    return False


def _beside(st: Stp, key: str) -> bytes | None:
    h = st.header.get(key)
    if st.folder is None or not isinstance(h, dict) or not isinstance(h.get("path"), str):
        return None
    p = st.folder / h["path"]
    try:
        return p.read_bytes()
    except OSError:
        return None


def lint(st: Stp, *, map_text: str | bytes | None = None, library_text: str | bytes | None = None,
         beside: bool = True) -> Report:
    """Every check of stp/1 over a file. The map and the library are the texts given, else (with `beside`) the files
    the header names beside the file. Each finding is a plain sentence that says what to write."""
    mb = map_text.encode("utf-8") if isinstance(map_text, str) else map_text
    lb = library_text.encode("utf-8") if isinstance(library_text, str) else library_text
    if beside:
        mb = mb if mb is not None else _beside(st, "map")
        lb = lb if lb is not None else _beside(st, "library")
    lt = _Lint(st, mb, lb)
    for phase in (lt.envelope, lt.header, lt.formulas, lt.sources, lt.figures, lt.options_and_map, lt.estimates,
                  lt.links, lt.passmarks, lt.runs, lt.library_check, lt.decisions):
        try:
            phase()
        except (AttributeError, TypeError, KeyError, ValueError, IndexError) as e:     # a shape no check foresaw
            lt.add("load", "", "", f"The checks of {phase.__name__} could not finish on this file ({type(e).__name__}: "
                                   f"{e}); fix the findings above first.")
    return lt.rep


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2 or args[0] != "lint":
        print("usage: python -m enough.stp lint FILE", file=sys.stderr)
        return 2
    try:
        st = load(args[1])
    except StpError as e:
        print(f"error: load: {e}")
        return 1
    rep = lint(st)
    for f in rep.findings:
        print(f)
    for n in rep.not_run:
        print(f"not run: {n}")
    print(f"{len(rep.errors)} errors, {len(rep.warnings)} warnings")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
