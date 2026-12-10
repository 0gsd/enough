"""JavaScript read as text, by rule: the reader behind a fabulac's survey of a web app's scripts (MacroCOSM OES
18.4.7; design `docs/v093-landed-H.md`, section 1).

Nothing of the script is run, imported, bundled or installed, and this is **not a parser**. The text is cut into tokens
(comments, strings, templates and regular expressions told apart), its brackets are matched, and a structural pass
reads what stands at the top of the file: imports and exports, functions, classes and their methods, constants. A flat
pass over every token then reads the calls a rule can name: event wiring, selections of the page's elements, requests,
storage keys and query parameters. There is no expression tree, no scope analysis and no data flow.

**It says what it could not read instead of guessing.** Every outline carries `unread: [{line, what, why}]`: an address
or a selector built when the program runs, an event whose name is not written as text, `eval`, `new Function`,
`document.write`, a dynamic `import()`, a bare module name, what looks like JSX. A text that cannot be cut into tokens
at all (an unclosed comment, string or template, a bracket with no partner) is `{ok: false, line, message}`.

What is left out on purpose: TypeScript and JSX; functions nested inside functions (they are no interface; the calls
inside them are still read); what stands inside a template's `${…}`; anything a build step would change.

Three functions, each answering plain data (strings, integers, booleans, lists, mappings; never a float), so that a
Thym run can record them and a replay needs no reader. A move never calls this module: it asks the syntax engine
(`ctx.engines["syntax"]`; `enough.repo_engine`), which hands on to the language's reader (`enough.languages`, the
field `reader`).

- `outline(path, text)`: `{ok, language, lines, module, doc, imports, exports, defs, constants, events, selects,
  requests, storage, params, unread}`.
- `uses(path, text)`: what the file takes from its language and its platform, in the shape the ground reads
  (`imports`, `calls`, `attrs`, `forms`, `strings`; Thym 20.10).
- `parse(path, text)`: `{ok: true}` when the text is cut into tokens with every bracket matched, else `{ok: false,
  line, message}`. A structural reading, not a full parse.

Standard library only.
"""
from __future__ import annotations

import re
from typing import Any

LANGUAGE = "javascript"

KEYWORDS = frozenset("""
    async await break case catch class const continue debugger default delete do else export extends finally for
    function if import in instanceof let new of return static super switch throw try typeof var void while with yield
    get set""".split())
#: Keywords that are also plain names where a name can stand (`get`, `set`, `of`, `async`, `static`, `let`).
SOFT = frozenset(("get", "set", "of", "async", "static", "let", "await", "yield"))
#: After one of these keywords a `/` opens a regular expression and a `function` is an expression.
EXPR_KW = frozenset(("return", "typeof", "instanceof", "in", "of", "new", "delete", "void", "throw", "case", "do",
                     "else", "yield", "await", "default", "extends"))
OPEN = {"(": ")", "[": "]", "{": "}"}
CLOSE = {v: k for k, v in OPEN.items()}
_PUNCT = sorted((">>>=", "...", "===", "!==", "**=", "<<=", ">>=", ">>>", "&&=", "||=", "??=", "=>", "==", "!=",
                 "<=", ">=", "&&", "||", "??", "?.", "++", "--", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=",
                 "<<", ">>", "**"), key=len, reverse=True)
#: A punctuator after which an expression goes on (so the next line continues it, and `function` is an expression).
_ENDS_EXPR = frozenset((")", "]", "}", "++", "--", ";"))
#: A token that, first on a line, continues the expression of the line before.
_CONTINUES = frozenset((".", "?.", "(", "[", ",", "=", "+", "-", "*", "/", "%", "**", "==", "===", "!=", "!==", "<",
                        ">", "<=", ">=", "&&", "||", "??", "?", ":", "&", "|", "^", "=>", "+=", "-=", "*=", "/=",
                        "%=", "&=", "|=", "^=", "&&=", "||=", "??=", "**=", "<<", ">>", ">>>"))
_IDENT = re.compile(r"#?[A-Za-z_$\u0080-￿][\w$\u0080-￿]*")
_NUM = re.compile(r"0[xX][0-9a-fA-F_]+n?|0[bB][01_]+n?|0[oO][0-7_]+n?"
                  r"|(?:\d[\d_]*(?:\.[\d_]*)?|\.\d[\d_]*)(?:[eE][+-]?\d+)?n?")
_WS = re.compile(r"[ \t\r\f\v ﻿  ]+")
_REGEX_FLAGS = re.compile(r"[A-Za-z]*")
_HTTP = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
#: The names of the platform a dotted read is kept for (`location.search`, `navigator.language`).
GLOBALS = frozenset(("window", "document", "location", "navigator", "history", "localStorage", "sessionStorage",
                     "console", "Math", "Number", "JSON", "Date", "Intl", "performance", "screen", "crypto",
                     "globalThis", "Object", "Array", "String", "Symbol", "process", "self"))
_READY = re.compile(r"^(?:(?:document|window)\.addEventListener|\$|jQuery|.*\.ready)$")
_SELECTORS = {"getElementById": "#{}", "querySelector": "{}", "querySelectorAll": "{}",
              "getElementsByClassName": ".{}", "getElementsByTagName": "{}", "getElementsByName": '[name="{}"]'}
_STORES = ("localStorage", "sessionStorage")
CAP = 4000
DOC_CAP = 300


class Unreadable(ValueError):
    """A text the reader cannot cut into tokens: an unclosed comment, string or template, an unmatched bracket."""

    def __init__(self, line: int, message: str) -> None:
        super().__init__(message)
        self.line = line


class Tok:
    __slots__ = ("kind", "text", "line", "eline", "start", "end", "value")

    def __init__(self, kind: str, text: str, line: int, eline: int, start: int, end: int, value: Any = None) -> None:
        self.kind, self.text, self.line, self.eline, self.start, self.end, self.value = \
            kind, text, line, eline, start, end, value

    def __repr__(self) -> str:                      # pragma: no cover - for a person debugging
        return f"Tok({self.kind}, {self.text!r}, L{self.line})"


def _fold(s: str) -> str:
    return " ".join(s.split())


def _unescape(s: str) -> str:
    """A string's inner text with the plain escapes read (`\\'`, `\\"`, `\\\\`, `\\n`, `\\t`); any other as written."""
    if "\\" not in s:
        return s
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t", "r": "\r", "0": "\0"}.get(m.group(1), m.group(1)), s,
                  flags=re.S)


def _template_end(text: str, i: int, line: int) -> int:
    """The index of the backtick that closes the template opened at `i`."""
    j, n = i + 1, len(text)
    while j < n:
        ch = text[j]
        if ch == "\\":
            j += 2
        elif ch == "`":
            return j
        elif ch == "$" and text.startswith("${", j):
            j = _substitution_end(text, j + 2, line) + 1
        else:
            j += 1
    raise Unreadable(line, "a template opened with ` is never closed")


def _substitution_end(text: str, j: int, line: int) -> int:
    """The index of the `}` that closes a template's `${` whose inside begins at `j`."""
    depth, n = 0, len(text)
    while j < n:
        ch = text[j]
        if ch == "{":
            depth += 1
        elif ch == "}":
            if depth == 0:
                return j
            depth -= 1
        elif ch in "\"'":
            k = j + 1
            while k < n and text[k] != ch and text[k] != "\n":
                k += 2 if text[k] == "\\" else 1
            j = k
        elif ch == "`":
            j = _template_end(text, j, line)
        elif text.startswith("//", j):
            k = text.find("\n", j)
            j = (n if k < 0 else k) - 1
        elif text.startswith("/*", j):
            k = text.find("*/", j + 2)
            if k < 0:
                break
            j = k + 1
        j += 1
    raise Unreadable(line, "a ${ in a template is never closed")


def tokenize(text: str) -> tuple[list[Tok], list[dict]]:
    """The tokens of a JavaScript text outside its comments, and its comments in order (`{line, end, text}`, a run
    of `//` lines on following lines as one). Kinds: `i` a name, `k` a keyword, `n` a number, `s` a string (`value`
    its text), `t` a template (`value` its text when it has no `${`), `r` a regular expression, `p` a punctuator.
    Raises `Unreadable`."""
    toks: list[Tok] = []
    comments: list[dict] = []
    n = len(text)
    i, line = 0, 1
    if text.startswith("#!"):                          # a script's first line may name its interpreter
        i = text.find("\n")
        i = n if i < 0 else i
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
            i += 1
            continue
        m = _WS.match(text, i)
        if m:
            i = m.end()
            continue
        if c == "/" and text.startswith("//", i):
            e = text.find("\n", i)
            e = n if e < 0 else e
            body = text[i + 2:e].strip()
            last = comments[-1] if comments else None
            alone = not toks or toks[-1].eline < line
            if last and last.get("run") and last["end"] == line - 1 and alone:
                last["text"] += "\n" + body
                last["end"] = line
            else:
                comments.append({"line": line, "end": line, "text": body, "run": alone})
            i = e
            continue
        if c == "/" and text.startswith("/*", i):
            e = text.find("*/", i + 2)
            if e < 0:
                raise Unreadable(line, "a comment opened with /* is never closed")
            body = text[i + 2:e]
            end = line + body.count("\n")
            comments.append({"line": line, "end": end, "text": body, "run": False})
            line = end
            i = e + 2
            continue
        if c in "\"'":
            j = i + 1
            first = line
            while True:
                if j >= n:
                    raise Unreadable(first, "a string is never closed")
                ch = text[j]
                if ch == "\\":
                    if text[j + 1:j + 2] == "\n":
                        line += 1
                    j += 2
                elif ch == c:
                    break
                elif ch == "\n":
                    raise Unreadable(first, "a string is not closed on its line")
                else:
                    j += 1
            toks.append(Tok("s", text[i:j + 1], first, line, i, j + 1, _unescape(text[i + 1:j])))
            i = j + 1
            continue
        if c == "`":
            j = _template_end(text, i, line)
            raw = text[i + 1:j]
            end = line + raw.count("\n")
            toks.append(Tok("t", text[i:j + 1], line, end, i, j + 1, None if "${" in raw else _unescape(raw)))
            line = end
            i = j + 1
            continue
        if c == "/":
            prev = toks[-1] if toks else None
            regex = prev is None or (prev.kind == "p" and prev.text not in (")", "]", "}", "++", "--")) or \
                (prev.kind == "k" and prev.text in EXPR_KW)
            if regex:
                j, in_class, ok = i + 1, False, False
                while j < n and text[j] != "\n":
                    ch = text[j]
                    if ch == "\\":
                        j += 2
                        continue
                    if ch == "[":
                        in_class = True
                    elif ch == "]":
                        in_class = False
                    elif ch == "/" and not in_class:
                        ok = True
                        break
                    j += 1
                if ok and j > i + 1:
                    e = _REGEX_FLAGS.match(text, j + 1).end()
                    toks.append(Tok("r", text[i:e], line, line, i, e))
                    i = e
                    continue
        if c.isdigit() or (c == "." and text[i + 1:i + 2].isdigit()):
            m = _NUM.match(text, i)
            if m and m.end() > i:
                toks.append(Tok("n", m.group(0), line, line, i, m.end()))
                i = m.end()
                continue
        m = _IDENT.match(text, i)
        if m:
            w = m.group(0)
            prev = toks[-1] if toks else None
            member = prev is not None and prev.kind == "p" and prev.text in (".", "?.")
            toks.append(Tok("k" if w in KEYWORDS and not member else "i", w, line, line, i, m.end()))
            i = m.end()
            continue
        for p in _PUNCT:
            if text.startswith(p, i):
                # `?.` before a digit is a conditional and a fraction (`a ?.5 : 1`), never an optional chain
                if p == "?." and text[i + 2:i + 3].isdigit():
                    continue
                toks.append(Tok("p", p, line, line, i, i + len(p)))
                i += len(p)
                break
        else:
            toks.append(Tok("p", c, line, line, i, i + 1))
            i += 1
    for c in comments:
        c.pop("run", None)
    return toks, comments


def _match(toks: list[Tok]) -> dict[int, int]:
    """Each bracket's partner, both ways. Raises `Unreadable` for a bracket with none."""
    out: dict[int, int] = {}
    stack: list[int] = []
    for k, t in enumerate(toks):
        if t.kind != "p":
            continue
        if t.text in OPEN:
            stack.append(k)
        elif t.text in CLOSE:
            if not stack:
                raise Unreadable(t.line, f"a {t.text} with no {CLOSE[t.text]} before it")
            o = stack.pop()
            if OPEN[toks[o].text] != t.text:
                raise Unreadable(t.line, f"a {t.text} closes the {toks[o].text} opened on line {toks[o].line}")
            out[o], out[k] = k, o
    if stack:
        o = toks[stack[-1]]
        raise Unreadable(o.line, f"a {o.text} opened on line {o.line} is never closed")
    return out


def _doc_text(raw: str) -> str | None:
    """A comment's first paragraph on one line, a block comment's leading stars dropped, a tag line (`@param`) ending
    it."""
    lines = []
    for ln in raw.replace("\r\n", "\n").split("\n"):
        s = ln.strip()
        s = re.sub(r"^\*+ ?", "", s).rstrip("*").strip() if s.startswith("*") else s
        if s.startswith("@") or (not s and lines):
            break
        if s:
            lines.append(s)
    out = _fold(" ".join(lines))
    if not out or out.startswith(("eslint", "global ", "jshint", "istanbul", "prettier", "@ts-")):
        return None
    return out if len(out) <= DOC_CAP else out[:DOC_CAP - 1] + "…"


class _Reader:
    def __init__(self, path: str, text: str, module: bool | None) -> None:
        self.path, self.text = path, text
        self.T, self.comments = tokenize(text)
        self.match = _match(self.T)
        self.forced = module
        self.imports: list[dict] = []
        self.exports: list[dict] = []
        self.handed: set[str] = set()                     # names a wrapper hands the page: `window.Name = Name`
        self.defs: list[dict] = []
        self.constants: list[dict] = []
        self.unread: list[dict] = []
        self.bindings: dict[str, str | None] = {}
        self.params_of: set[str] = set()
        self._by_end = {c["end"]: c for c in self.comments}
        self._ranges: list[tuple[int, int, str]] = []

    # -- small things --------------------------------------------------------------------------------------------

    def src(self, a: int, b: int, cap: int = 400) -> str:
        if b < a or a < 0 or b >= len(self.T):
            return ""
        s = _fold(self.text[self.T[a].start:self.T[b].end])
        return s if len(s) <= cap else s[:cap - 1] + "…"

    def is_(self, k: int, text: str) -> bool:
        return 0 <= k < len(self.T) and self.T[k].text == text and self.T[k].kind in ("p", "k")

    def name_at(self, k: int) -> bool:
        return 0 <= k < len(self.T) and (self.T[k].kind == "i" or (self.T[k].kind == "k" and self.T[k].text in SOFT))

    def note(self, line: int, what: str, why: str) -> None:
        row = {"line": int(line), "what": what, "why": why}
        if row not in self.unread and len(self.unread) < 200:
            self.unread.append(row)

    def doc_above(self, line: int) -> str | None:
        c = self._by_end.get(line - 1)
        return _doc_text(c["text"]) if c else None

    def expr_end(self, i: int, b: int) -> int:
        """The index of the first token after the expression that begins at `i` (within `[i, b)`): at a `,` or `;`
        outside every bracket, at a closing bracket, or where a new line begins a new statement."""
        k = i
        while k < b:
            t = self.T[k]
            if t.kind == "p" and t.text in (";", ","):
                return k
            if t.kind == "p" and t.text in CLOSE:
                return k
            last = self.match[k] if t.kind == "p" and t.text in OPEN else k
            nxt = last + 1
            if nxt >= b:
                return b
            a, z = self.T[last], self.T[nxt]
            if z.line > a.eline:
                goes_on = (a.kind == "p" and a.text not in _ENDS_EXPR) or (a.kind == "k" and a.text in EXPR_KW) \
                    or (z.kind == "p" and z.text in _CONTINUES) or (z.kind == "k" and z.text in ("instanceof", "in"))
                if not goes_on:
                    return nxt
            k = nxt
        return b

    def args(self, o: int) -> list[tuple[int, int]]:
        """The arguments of the group opened at `o`, each as an inclusive range of tokens."""
        c = self.match[o]
        out, a, k = [], o + 1, o + 1
        while k < c:
            t = self.T[k]
            if t.kind == "p" and t.text in OPEN:
                k = self.match[k] + 1
                continue
            if t.kind == "p" and t.text == ",":
                if k > a:
                    out.append((a, k - 1))
                a = k + 1
            k += 1
        if c > a:
            out.append((a, c - 1))
        return out

    def params(self, o: int) -> list[dict]:
        out = []
        for a, e in self.args(o):
            row: dict = {}
            if self.is_(a, "..."):
                row["kind"] = "rest"
                a += 1
            if a > e:
                continue
            t = self.T[a]
            if t.kind == "p" and t.text in OPEN:
                row["name"] = self.src(a, self.match[a], 120)
                row["kind"] = "pattern"
                nxt = self.match[a] + 1
            else:
                row["name"] = t.text
                nxt = a + 1
            if nxt <= e and self.is_(nxt, "="):
                row["default"] = self.src(nxt + 1, e, 120)
            out.append(row)
        return out

    def chain_start(self, k: int) -> int:
        """The first token of the member chain that ends at token `k` (`document.getElementById('a')`, `this.el`)."""
        while k >= 0:
            t = self.T[k]
            if t.kind == "p" and t.text in (")", "]"):
                k = self.match[k] - 1
                if k >= 0 and (self.T[k].kind in ("i", "k")) and not self.is_(k, "new"):
                    k -= 1
                elif k >= 0 and self.T[k].kind == "p" and self.T[k].text in (")", "]"):
                    continue
                else:
                    return k + 1
            elif t.kind in ("i", "k", "s", "t"):
                k -= 1
            else:
                return k + 1
            if k >= 0 and self.T[k].kind == "p" and self.T[k].text in (".", "?."):
                k -= 1
                continue
            return k + 1
        return 0

    # -- the structural pass -------------------------------------------------------------------------------------

    def decl_pos(self, i: int, a: int) -> bool:
        if i <= a:
            return True
        p = self.T[i - 1]
        if p.kind == "p":
            return p.text in (";", "}", ")", "]")
        return not (p.kind == "k" and p.text in EXPR_KW)

    def add_def(self, d: dict, a: int, b: int) -> dict:
        d["line"], d["end"] = self.T[a].line, self.T[b].eline
        doc = self.doc_above(d["line"])
        if doc:
            d["doc"] = doc
        self.defs.append(d)
        self._ranges.append((a, b, d["qual"]))
        return d

    def function(self, start: int, f: int, b: int, *, name: str | None = None, exported: bool = False,
                 closure: bool = False, is_async: bool = False, prefix: str = "") -> int | None:
        """A function whose keyword is at `f`: records it and returns the index after its body, or None."""
        k = f + 1
        gen = self.is_(k, "*")
        k += 1 if gen else 0
        if self.name_at(k) and not self.is_(k, "("):
            name = name or self.T[k].text
            k += 1
        if not self.is_(k, "(") or name is None:
            return None
        pc = self.match[k]
        if not self.is_(pc + 1, "{"):
            return None
        be = self.match[pc + 1]
        d = {"name": name.rsplit(".", 1)[-1], "qual": prefix + name, "kind": "function",
             "signature": self.src(start, pc), "params": self.params(k), "exported": exported, "closure": closure}
        if is_async:
            d["async"] = True
        if gen:
            d["generator"] = True
        self.add_def(d, start, be)
        return be + 1

    def arrow(self, start: int, a: int, b: int, *, name: str, exported: bool, closure: bool, is_async: bool,
              prefix: str = "") -> int | None:
        """An arrow function that begins at `a` (its parameters): records it, returns the index after it, or None."""
        if self.is_(a, "(") and self.is_(self.match[a] + 1, "=>"):
            ar, params = self.match[a] + 1, self.params(a)
        elif self.name_at(a) and self.is_(a + 1, "=>"):
            ar, params = a + 1, [{"name": self.T[a].text}]
        else:
            return None
        if self.is_(ar + 1, "{"):
            last = self.match[ar + 1]
            end = last + 1
        else:
            end = self.expr_end(ar + 1, b)
            last = max(ar, end - 1)
        d = {"name": name.rsplit(".", 1)[-1], "qual": prefix + name, "kind": "function", "arrow": True,
             "signature": self.src(start, ar), "params": params, "exported": exported, "closure": closure}
        if is_async:
            d["async"] = True
        self.add_def(d, start, last)
        return end

    def klass(self, start: int, c: int, b: int, *, name: str | None = None, exported: bool = False,
              closure: bool = False) -> int | None:
        k = c + 1
        if self.name_at(k) and not self.is_(k, "extends"):
            name = name or self.T[k].text
            k += 1
        if name is None:
            return None
        bases = []
        o = k
        while o < b and not self.is_(o, "{"):
            o = self.match[o] + 1 if self.T[o].kind == "p" and self.T[o].text in OPEN else o + 1
        if o >= b:
            return None
        if self.is_(k, "extends"):
            bases = [self.src(k + 1, o - 1, 120)]
        be = self.match[o]
        d: dict = {"name": name, "qual": name, "kind": "class", "signature": self.src(start, o - 1),
                   "exported": exported, "closure": closure}
        if bases:
            d["bases"] = bases
        self.add_def(d, start, be)
        m = o + 1
        while m < be:
            t = self.T[m]
            if t.kind == "p" and t.text == ";":
                m += 1
                continue
            ms, mods = m, []
            while m + 1 < be and self.T[m].kind in ("i", "k") and self.T[m].text in ("static", "async", "get", "set", "accessor") \
                    and not (self.T[m + 1].kind == "p" and self.T[m + 1].text in ("(", "=", ";", "}")):
                mods.append(self.T[m].text)
                m += 1
            if self.is_(m, "*"):
                mods.append("*")
                m += 1
            t = self.T[m]
            if t.kind == "p" and t.text == "{":                    # a static block
                m = self.match[m] + 1
                continue
            mname = None
            if t.kind == "p" and t.text == "[":                    # a computed name: not read
                m = self.match[m] + 1
            elif t.kind in ("i", "k", "n"):
                mname, m = t.text, m + 1
            elif t.kind == "s":
                mname, m = str(t.value), m + 1
            else:
                m += 1
                continue
            if m < be and self.is_(m, "("):
                pc = self.match[m]
                if self.is_(pc + 1, "{"):
                    me = self.match[pc + 1]
                    if mname:
                        md: dict = {"name": mname, "qual": f"{name}.{mname}", "kind": "method",
                                    "signature": self.src(ms, pc), "params": self.params(m), "exported": exported,
                                    "closure": closure}
                        for word in ("static", "async"):
                            if word in mods:
                                md[word] = True
                        if "get" in mods or "set" in mods:
                            md["accessor"] = "get" if "get" in mods else "set"
                        if "*" in mods:
                            md["generator"] = True
                        if mname.startswith("#"):
                            md["private"] = True
                        self.add_def(md, ms, me)
                    m = me + 1
                    continue
                m = pc + 1
                continue
            if m < be and self.is_(m, "="):                         # a field: its value is skipped
                m = self.expr_end(m + 1, be)
            if m == ms:
                m += 1
        return be + 1

    def object_members(self, name: str, o: int, exported: bool, closure: bool) -> None:
        """The functions a top-level object literal holds, one level in: `api.load` of `const api = {load() {…}}`."""
        c = self.match[o]
        m = o + 1
        while m < c:
            ms = m
            is_async = self.is_(m, "async") and not self.is_(m + 1, "(") and not self.is_(m + 1, ":") \
                and not self.is_(m + 1, ",")
            m += 1 if is_async else 0
            if self.T[m].kind in ("i", "k") and self.T[m].text in ("get", "set") and self.name_at(m + 1):
                m += 1
            if self.is_(m, "*"):
                m += 1
            t = self.T[m]
            key = t.text if t.kind in ("i", "k") else (str(t.value) if t.kind == "s" else None)
            end = None
            if key and self.is_(m + 1, "(") and self.is_(self.match[m + 1] + 1, "{"):
                pc = self.match[m + 1]
                be = self.match[pc + 1]
                d = {"name": key, "qual": f"{name}.{key}", "kind": "function", "signature": self.src(ms, pc),
                     "params": self.params(m + 1), "exported": exported, "closure": closure, "member-of": name}
                if is_async:
                    d["async"] = True
                self.add_def(d, ms, be)
                end = be + 1
            elif key and self.is_(m + 1, ":"):
                v = m + 2
                va = self.is_(v, "async") and (self.is_(v + 1, "function") or self.is_(v + 1, "(")
                                               or self.name_at(v + 1))
                f = v + (1 if va else 0)
                if self.is_(f, "function"):
                    end = self.function(ms, f, c, name=f"{name}.{key}", exported=exported, closure=closure,
                                        is_async=va)
                    if end is not None:
                        self.defs[-1]["member-of"] = name
                else:
                    end = self.arrow(ms, f, c, name=f"{name}.{key}", exported=exported, closure=closure, is_async=va)
                    if end is not None:
                        self.defs[-1]["member-of"] = name
            if end is None:
                end = self.expr_end(ms, c)
                if end == ms:
                    end += 1
            m = end
            if m < c and self.is_(m, ","):
                m += 1

    def literal(self, a: int, e: int) -> bool:
        """Whether the tokens `a` to `e` are a value written out: text, numbers, true, false, null, lists and
        mappings of them."""
        for k in range(a, e + 1):
            t = self.T[k]
            if t.kind in ("s", "n") or (t.kind == "t" and t.value is not None):
                continue
            if t.kind == "p" and t.text in ("[", "]", "{", "}", ",", ":", "-", "+"):
                continue
            if t.kind == "i" and (t.text in ("true", "false", "null", "undefined", "Infinity", "NaN")
                                  or self.is_(k + 1, ":")):
                continue
            return False
        return e >= a

    def bind(self, name: str, a: int, e: int) -> None:
        """A name bound to one selection of the page (`const add = document.getElementById('add')`), or to the
        page's query parameters."""
        T = self.T
        if e - a >= 2 and self.is_(a, "new") and T[a + 1].text == "URLSearchParams":
            self.params_of.add(name)
            return
        sel = None
        if e - a == 5 and T[a].text == "document" and self.is_(a + 1, ".") and T[a + 2].text in _SELECTORS \
                and self.is_(a + 3, "(") and T[a + 4].kind == "s" and self.is_(a + 5, ")"):
            sel = _SELECTORS[T[a + 2].text].format(T[a + 4].value)
        if sel is None:
            return
        self.bindings[name] = sel if self.bindings.get(name, sel) == sel else None

    def init(self, name: str | None, start: int, v: int, b: int, exported: bool, closure: bool, word: str) -> int:
        """What a declared name is set to, from the token at `v`: a function, a class, an object of functions, a
        constant. Returns the index after it."""
        T = self.T
        if v >= b:
            return b
        is_async = self.is_(v, "async") and v + 1 < b and T[v + 1].line == T[v].line and (
            self.is_(v + 1, "function") or self.is_(v + 1, "(") or self.name_at(v + 1))
        a = v + (1 if is_async else 0)
        end = None
        if name and self.is_(a, "function"):
            end = self.function(start, a, b, name=name, exported=exported, closure=closure, is_async=is_async)
        elif name and self.is_(a, "class"):
            end = self.klass(start, a, b, name=name, exported=exported, closure=closure)
        elif name:
            end = self.arrow(start, a, b, name=name, exported=exported, closure=closure, is_async=is_async)
        if end is not None:
            return self.expr_end(end, b) if end < b and not self.T[end - 1].eline < self.T[end].line else end
        e = self.expr_end(v, b)
        if name is None or e <= v:
            return max(e, v)
        if self.is_(v, "{") and self.match[v] == e - 1:
            before = len(self.defs)
            self.object_members(name, v, exported, closure)
            if len(self.defs) > before:
                return e
        self.bind(name, v, e - 1)
        if self.literal(v, e - 1):
            self.constants.append({"name": name, "value": self.src(v, e - 1, 200), "literal": True,
                                   "line": T[start].line, "exported": exported, "closure": closure, "word": word})
        elif word == "const" and re.fullmatch(r"_?[A-Z][A-Z0-9_]*", name):
            self.constants.append({"name": name, "value": self.src(v, e - 1, 200), "literal": False,
                                   "line": T[start].line, "exported": exported, "closure": closure, "word": word})
        return e

    def declaration(self, start: int, i: int, b: int, exported: bool, closure: bool) -> int:
        T = self.T
        k = i + 1
        while k < b:
            t = T[k]
            if t.kind == "p" and t.text in ("{", "["):
                name, k = None, self.match[k] + 1
            elif self.name_at(k):
                name, k = t.text, k + 1
            else:
                break
            if k < b and self.is_(k, "="):
                k = self.init(name, start, k + 1, b, exported, closure, T[i].text)
            if k < b and self.is_(k, ","):
                k += 1
                continue
            break
        if k < b and self.is_(k, ";"):
            k += 1
        return max(k, i + 1)

    def import_(self, i: int, b: int) -> int:
        T = self.T
        row: dict = {"line": T[i].line}
        k = i + 1
        names: list[str] = []
        if k < b and T[k].kind == "s":                                # import 'm'
            row["module"] = str(T[k].value)
            self.imports.append(row)
            return k + 1
        while k < b and not (T[k].kind == "i" and T[k].text == "from") and T[k].line <= T[i].line + 40:
            t = T[k]
            if t.kind == "p" and t.text == "{":
                for a, e in self.args(k):
                    names.append(T[a].text if T[a].kind != "s" else str(T[a].value))
                k = self.match[k] + 1
            elif t.kind == "p" and t.text == "*":
                row["namespace"] = T[k + 2].text if self.is_(k + 1, "as") or T[k + 1].text == "as" else "*"
                k += 3
            elif t.kind in ("i", "k") and t.text not in ("type",):
                row["default"] = t.text
                k += 1
            elif t.kind == "p" and t.text == ",":
                k += 1
            else:
                break
        if k + 1 < b and T[k].text == "from" and T[k + 1].kind == "s":
            row["module"] = str(T[k + 1].value)
            if names:
                row["names"] = names
            self.imports.append(row)
            k += 2
            if k < b and (self.is_(k, "with") or T[k].text == "assert") and self.is_(k + 1, "{"):
                k = self.match[k + 1] + 1
            return k
        return i + 1

    def export_list(self, i: int, b: int) -> int:
        """`export {a, b as c} [from 'm']` and `export * [as ns] from 'm'`, from the token after `export`."""
        T = self.T
        line = T[i - 1].line
        rows = []
        if self.is_(i, "{"):
            for a, e in self.args(i):
                rows.append({"name": T[e].text if T[e].kind != "s" else str(T[e].value), "of": T[a].text,
                             "line": T[a].line})
            k = self.match[i] + 1
        else:                                                         # export * [as ns]
            k = i + 1
            ns = "*"
            if k + 1 < b and T[k].text == "as":
                ns, k = T[k + 1].text, k + 2
            rows.append({"name": ns, "of": "*", "line": line})
        if k + 1 < b and T[k].text == "from" and T[k + 1].kind == "s":
            for r in rows:
                r["from"] = str(T[k + 1].value)
            self.imports.append({"module": str(T[k + 1].value), "line": line, "re-exported": True})
            k += 2
        for r in rows:
            if r.get("of") == r["name"]:
                r.pop("of")
            self.exports.append(r)
        return k

    def wrapper(self, i: int, b: int) -> tuple[int, int, int] | None:
        """A function run at once, or when the page is ready, that begins a statement at `i`: `(body start, body
        end, the index after the statement)`."""
        T = self.T

        def body_of(f: int, lim: int) -> tuple[int, int] | None:
            f += 1 if self.is_(f, "async") else 0
            if self.is_(f, "function"):
                k = f + 1
                k += 1 if self.is_(k, "*") else 0
                k += 1 if self.name_at(k) and not self.is_(k, "(") else 0
                if self.is_(k, "(") and self.is_(self.match[k] + 1, "{"):
                    o = self.match[k] + 1
                    return o + 1, self.match[o]
            elif self.is_(f, "(") and self.is_(self.match[f] + 1, "=>") and self.is_(self.match[f] + 2, "{"):
                o = self.match[f] + 2
                return o + 1, self.match[o]
            elif self.name_at(f) and self.is_(f + 1, "=>") and self.is_(f + 2, "{"):
                return f + 3, self.match[f + 2]
            return None
        t = T[i]
        if t.kind == "p" and t.text == "(":
            got = body_of(i + 1, self.match[i])
            if got:
                end = self.match[i] + 1
                if self.is_(end, "("):
                    end = self.match[end] + 1
                return got[0], got[1], end
        if (t.kind == "p" and t.text in ("!", "+", "-", "~")) or self.is_(i, "void"):
            got = body_of(i + 1, b)
            if got and self.is_(got[1] + 1, "("):
                return got[0], got[1], self.match[got[1] + 1] + 1
        if t.kind == "i":
            k, g = i, None
            while k < b:
                if T[k].kind not in ("i", "k"):
                    break
                k += 1
                if self.is_(k, ".") or self.is_(k, "?."):
                    k += 1
                    continue
                if self.is_(k, "("):
                    g = k
                    k = self.match[k] + 1
                    if self.is_(k, "."):
                        k += 1
                        continue
                break
            if g is not None and _READY.match(self.src(i, g - 1)):
                args = self.args(g)
                if args:
                    first = T[args[0][0]]
                    if "addEventListener" in self.src(i, g - 1) and not (
                            first.kind == "s" and first.value in ("DOMContentLoaded", "load")):
                        return None
                    got = body_of(args[-1][0], args[-1][1])
                    if got:
                        return got[0], got[1], self.match[g] + 1
        return None

    def assignment(self, i: int, b: int, closure: bool) -> int | None:
        """`window.name = function …`, `Name.prototype.method = function …`, `exports.name = …`, `module.exports =
        …`, `window.onload = function …` at the top of a scope: records what it defines, returns the index after."""
        T = self.T
        parts, k = [], i
        while k < b and T[k].kind in ("i", "k"):
            parts.append(T[k].text)
            if self.is_(k + 1, ".") and k + 2 < b:
                k += 2
            else:
                k += 1
                break
        if len(parts) < 2 or not self.is_(k, "="):
            return None
        v = k + 1
        va = self.is_(v, "async") and (self.is_(v + 1, "function") or self.is_(v + 1, "(") or self.name_at(v + 1))
        f = v + (1 if va else 0)
        head, last = parts[0], parts[-1]
        if head in ("window", "document") and len(parts) == 2 and last in ("onload", "onreadystatechange",
                                                                            "onDOMContentLoaded"):
            w = self.wrapper_body(f)
            if w:
                self.scope(w[0], w[1], True)
                return w[2]
            return None
        if parts == ["module", "exports"]:
            e = self.expr_end(v, b)
            if self.is_(v, "{") and self.match[v] == e - 1:
                for a, z in self.args(v):
                    if T[a].kind in ("i", "k"):
                        self.exports.append({"name": T[a].text, "line": T[a].line, "commonjs": True})
            elif e - v == 1 and T[v].kind == "i":
                self.exports.append({"name": "default", "of": T[v].text, "line": T[v].line, "commonjs": True})
            return e
        exported, name, prefix = False, None, ""
        if head in ("window", "globalThis", "self") and len(parts) == 2 and T[v].kind == "i" and T[v].text == last \
                and (v + 1 >= b or self.is_(v + 1, ";") or T[v + 1].line > T[v].line):
            self.handed.add(last)                         # `window.Cart = Cart`: the name is the page's from here on
            return v + (2 if self.is_(v + 1, ";") else 1)
        if head in ("window", "globalThis", "self") and len(parts) == 2:
            name, closure = last, False
        elif (head == "exports" and len(parts) == 2) or parts[:2] == ["module", "exports"] and len(parts) == 3:
            name, exported = last, True
        elif len(parts) == 3 and parts[1] == "prototype":
            name, prefix = f"{head}.{last}", ""
        if name is None:
            return None
        end = None
        if self.is_(f, "function"):
            end = self.function(i, f, b, name=name, exported=exported, closure=closure, is_async=va, prefix=prefix)
        else:
            end = self.arrow(i, f, b, name=name, exported=exported, closure=closure, is_async=va, prefix=prefix)
        if end is None:
            return None
        d = self.defs[-1]
        if len(parts) == 3 and parts[1] == "prototype":
            d["kind"] = "method"
        if exported:
            self.exports.append({"name": last, "line": T[i].line, "commonjs": True})
        if head in ("window", "globalThis", "self"):
            d["global"] = True
        return end

    def wrapper_body(self, f: int) -> tuple[int, int, int] | None:
        f2 = f + (1 if self.is_(f, "async") else 0)
        if self.is_(f2, "function"):
            k = f2 + 1
            k += 1 if self.name_at(k) and not self.is_(k, "(") else 0
            if self.is_(k, "(") and self.is_(self.match[k] + 1, "{"):
                o = self.match[k] + 1
                return o + 1, self.match[o], self.match[o] + 1
        elif self.is_(f2, "(") and self.is_(self.match[f2] + 1, "=>") and self.is_(self.match[f2] + 2, "{"):
            o = self.match[f2] + 2
            return o + 1, self.match[o], self.match[o] + 1
        return None

    def scope(self, a: int, b: int, closure: bool) -> None:
        """What stands at the top of the tokens `[a, b)`: the file, or the body of a function run at once or when
        the page is ready (`closure`)."""
        T = self.T
        i = a
        while i < b:
            t = T[i]
            start = i
            exported = default = False
            if t.kind == "k" and t.text == "export" and i + 1 < b:
                if self.is_(i + 1, "{") or self.is_(i + 1, "*"):
                    i = self.export_list(i + 1, b)
                    continue
                exported = True
                i += 1
                if self.is_(i, "default"):
                    default = True
                    i += 1
                if i >= b:
                    break
                t = T[i]
            if t.kind == "k" and t.text == "import" and not exported and i + 1 < b \
                    and not self.is_(i + 1, "(") and not self.is_(i + 1, "."):
                i = self.import_(i, b)
                continue
            is_async = self.is_(i, "async") and self.is_(i + 1, "function") and T[i + 1].line == t.line
            f = i + (1 if is_async else 0)
            end = None
            if self.is_(f, "function") and (exported or self.decl_pos(start, a)):
                end = self.function(start, f, b, name="default" if default and not self.name_at(f + 1) and not (
                    self.is_(f + 1, "*") and self.name_at(f + 2)) else None, exported=exported, closure=closure,
                    is_async=is_async)
            elif self.is_(i, "class") and (exported or self.decl_pos(start, a)):
                end = self.klass(start, i, b, name="default" if default and not self.name_at(i + 1) else None,
                                 exported=exported, closure=closure)
            elif t.kind == "k" and t.text in ("const", "let", "var") and not (t.text == "let" and not self.name_at(
                    i + 1) and not self.is_(i + 1, "{") and not self.is_(i + 1, "[")):
                before = len(self.defs)
                end = self.declaration(start, i, b, exported, closure)
                if exported:
                    for d in self.defs[before:]:
                        if "." not in d["qual"]:
                            self.exports.append({"name": d["qual"], "line": d["line"]})
                    for c in self.constants:
                        if c["line"] == T[start].line and c["exported"]:
                            self.exports.append({"name": c["name"], "line": c["line"]})
                i = end
                continue
            if end is not None:
                d = self.defs[-1] if self.defs else None
                if exported and d is not None:
                    top = next(x for x in reversed(self.defs) if "." not in x["qual"] or x["kind"] != "method")
                    self.exports.append({"name": "default" if default else top["qual"], "line": top["line"],
                                         **({"of": top["qual"]} if default and top["qual"] != "default" else {})})
                i = end
                continue
            if exported and default:                                  # export default <an expression>
                e = self.expr_end(i, b)
                row = {"name": "default", "line": T[start].line}
                if e - i == 1 and T[i].kind == "i":
                    row["of"] = T[i].text
                self.exports.append(row)
                i = max(e, i + 1)
                continue
            w = self.wrapper(i, b)
            if w:
                self.scope(w[0], w[1], True)
                i = max(w[2], i + 1)
                continue
            asg = self.assignment(i, b, closure) if t.kind in ("i", "k") else None
            if asg:
                i = max(asg, i + 1)
                continue
            i = self.match[i] + 1 if t.kind == "p" and t.text in OPEN else i + 1

    # -- the flat pass -------------------------------------------------------------------------------------------

    def owners(self) -> list[str | None]:
        own: list[str | None] = [None] * len(self.T)
        for a, b, qual in sorted(self._ranges, key=lambda r: (r[0], -r[1])):
            for k in range(a, min(b, len(own) - 1) + 1):
                own[k] = qual
        return own

    def arg_text(self, rng: tuple[int, int]) -> tuple[str | None, str | None, bool]:
        """One argument as text when it is written as text: `(text, kind, has ${…})`."""
        a, e = rng
        t = self.T[a]
        if a != e:
            return None, None, False
        if t.kind == "s":
            return str(t.value), "str", False
        if t.kind == "t":
            return (str(t.value), "str", False) if t.value is not None else (t.text[1:-1], "str", True)
        if t.kind == "n":
            return t.text, ("float" if re.search(r"[.eE]", t.text) and not t.text.startswith("0x") else "int"), False
        if t.kind == "i" and t.text in ("true", "false"):
            return t.text, "bool", False
        if t.kind == "i":
            # a name this file sets once, with `const`, to plain text: its text is what is written
            hit = [c for c in self.constants if c["name"] == t.text]
            if len(hit) == 1 and hit[0].get("word") == "const" and hit[0].get("literal"):
                m = re.fullmatch(r"""(["'])((?:(?!\1)[^\\\n])*)\1""", str(hit[0]["value"]))
                if m:
                    return m.group(2), "str", False
        return None, None, False

    def options(self, rng: tuple[int, int]) -> tuple[list[str], dict[str, str]] | None:
        """The keys of an argument written as an object (`{method: 'POST', headers}`), and those set to plain text
        or a number."""
        a, e = rng
        if not (self.is_(a, "{") and self.match[a] == e):
            return None
        keys: list[str] = []
        vals: dict[str, str] = {}
        for x, z in self.args(a):
            t = self.T[x]
            if t.kind == "p":
                continue
            key = str(t.value) if t.kind == "s" else t.text
            keys.append(key)
            if self.is_(x + 1, ":") and z == x + 2:
                v, _k, tpl = self.arg_text((z, z))
                if v is not None and not tpl:
                    vals[key] = v
        return keys, vals

    def selects_of(self, a: int, e: int) -> str | None:
        """The element a receiver names, when a rule can tell: a selection written out, `document`, `window`, or a
        name bound once to a selection."""
        T = self.T
        if e < a:
            return None
        if e == a and T[a].kind == "i":
            if T[a].text in ("document", "window"):
                return T[a].text
            return self.bindings.get(T[a].text)
        if e - a == 2 and T[a].text == "document" and T[e].text in ("body", "documentElement"):
            return "body" if T[e].text == "body" else "html"
        if e - a == 5 and T[a].text == "document" and T[a + 2].text in _SELECTORS and T[a + 4].kind == "s" \
                and self.is_(a + 3, "(") and self.is_(e, ")"):
            return _SELECTORS[T[a + 2].text].format(T[a + 4].value)
        return None

    def handler_of(self, rng: tuple[int, int]) -> dict:
        a, e = rng
        T = self.T
        if all(T[k].kind in ("i", "k") or self.is_(k, ".") for k in range(a, e + 1)) and T[a].kind in ("i", "k") \
                and not self.is_(a, "function") and not self.is_(a, "async"):
            return {"handler": self.src(a, e, 120)}
        return {"handler": "(written in place)", "handler-lines": [T[a].line, T[e].eline]}

    def flat(self) -> dict:
        T, match = self.T, self.match
        own = self.owners()
        events: list[dict] = []
        selects: list[dict] = []
        requests: list[dict] = []
        storage: list[dict] = []
        params: list[dict] = []
        calls: list[dict] = []
        attrs: list[dict] = []
        forms: list[dict] = []
        seen_forms: set = set()
        seen_attrs: set = set()

        def form(name: str, k: int) -> None:
            key = (name, own[k])
            if key not in seen_forms and len(forms) < CAP:
                seen_forms.add(key)
                forms.append({"form": name, "line": T[k].line, **({"in": own[k]} if own[k] else {})})

        def where(k: int) -> dict:
            return {"line": T[k].line, **({"in": own[k]} if own[k] else {})}

        for k, t in enumerate(T):
            if t.kind == "p":
                p = t.text
                if p in ("==", "!="):
                    form("loose-equality", k)
                elif p in ("===", "!=="):
                    form("strict-equality", k)
                elif p == "+" and k > 0 and (T[k - 1].kind in ("i", "n", "s", "t") or (
                        T[k - 1].kind == "p" and T[k - 1].text in (")", "]"))):
                    form("plus", k)
                elif p == "||":
                    form("or-default", k)
                elif p == "??":
                    form("nullish-default", k)
                elif p == "?.":
                    form("optional-chain", k)
                elif p == "/":
                    form("division", k)
                elif p == "%":
                    form("remainder", k)
                elif p in ("&", "|", "^", "~", "<<", ">>", ">>>"):
                    form("bitwise", k)
                elif p in ("++", "--"):
                    form("increment", k)
                elif p == "...":
                    form("spread", k)
            elif t.kind == "k":
                w = t.text
                if w in ("typeof", "delete", "await", "yield", "throw", "try", "class", "new", "instanceof", "switch",
                         "with", "debugger"):
                    form(w, k)
                    if w == "with" and self.is_(k + 1, "("):
                        self.note(t.line, "a with statement", "its names are found when the program runs")
                elif w == "for" and (self.is_(k + 1, "(") or (self.is_(k + 1, "await") and self.is_(k + 2, "("))):
                    o = k + 1 if self.is_(k + 1, "(") else k + 2
                    m = o + 1
                    while m < match[o]:
                        if T[m].kind == "p" and T[m].text in OPEN:
                            m = match[m] + 1
                            continue
                        if T[m].kind == "k" and T[m].text in ("in", "of"):
                            form("for-" + T[m].text, k)
                            break
                        m += 1
                elif w == "async":
                    form("async", k)
                elif w == "import" and self.is_(k + 1, "("):
                    args = self.args(k + 1)
                    v, _kind, tpl = self.arg_text(args[0]) if args else (None, None, False)
                    if v is None or tpl:
                        self.note(t.line, "a dynamic import()", "the module is named when the program runs")
                    else:
                        self.imports.append({"module": v, "line": t.line, "dynamic": True})
            elif t.kind == "r":
                form("regex-literal", k)
            elif t.kind == "t":
                if t.value is None:
                    form("template-literal", k)
            elif t.kind == "n":
                if t.text.endswith("n") and not t.text.startswith("0x"):
                    form("bigint", k)
                elif re.search(r"[.eE]", t.text) and not t.text.lower().startswith("0x"):
                    form("float-literal", k)
            elif t.kind == "i":
                # a dotted read of the platform: location.search, navigator.language
                if t.text in GLOBALS and not (k > 0 and T[k - 1].kind == "p" and T[k - 1].text in (".", "?.")) \
                        and (self.is_(k + 1, ".") or self.is_(k + 1, "?.")):
                    parts, m = [t.text], k
                    while (self.is_(m + 1, ".") or self.is_(m + 1, "?.")) and m + 2 < len(T) \
                            and T[m + 2].kind in ("i", "k") and len(parts) < 4:
                        parts.append(T[m + 2].text)
                        m += 2
                    if self.is_(m + 1, "("):
                        parts = parts[:-1]
                    if len(parts) >= 2:
                        name = ".".join(parts)
                        if (name, own[k]) not in seen_attrs and len(attrs) < CAP:
                            seen_attrs.add((name, own[k]))
                            attrs.append({"name": name, **where(k)})
                # an event set as a property: el.onclick = handler
                if re.fullmatch(r"on[a-z]+", t.text) and k >= 2 and self.is_(k - 1, ".") and self.is_(k + 1, "=") \
                        and not self.is_(k + 2, "="):
                    ra = self.chain_start(k - 2)
                    e = self.expr_end(k + 2, len(T))
                    row = {"event": t.text[2:], "on": self.src(ra, k - 2, 160), "via": "property", **where(k)}
                    sel = self.selects_of(ra, k - 2)
                    if sel:
                        row["selects"] = sel
                    if e > k + 2:
                        row.update(self.handler_of((k + 2, e - 1)))
                    if not (row["on"] in ("window", "document") and t.text in ("onload", "onreadystatechange")):
                        events.append(row)
            if not (t.kind == "p" and t.text == "(" and k > 0):
                continue
            # ---- a call: name(…), a.b.c(…), (…).method(…)
            c = match[k]
            head = T[k - 1]
            if not (head.kind == "i" or (head.kind == "k" and head.text in ("get", "set", "static", "let"))):
                continue
            if self.is_(c + 1, "{") or self.is_(c + 1, "=>") or self.is_(k - 2, "function") or (
                    self.is_(k - 2, "*") and self.is_(k - 3, "function")):
                continue                                                   # a definition, not a call
            parts, j = [head.text], k - 1
            while j - 2 >= 0 and (self.is_(j - 1, ".") or self.is_(j - 1, "?.")) and T[j - 2].kind in ("i", "k"):
                parts.insert(0, T[j - 2].text)
                j -= 2
            unknown = j - 1 >= 0 and (self.is_(j - 1, ".") or self.is_(j - 1, "?."))
            name = None if unknown else ".".join(parts)
            method = parts[-1] if (unknown or len(parts) > 1) else None
            is_new = not unknown and self.is_(j - 1, "new")
            args = self.args(k)
            a0, kind0, tpl0 = self.arg_text(args[0]) if args else (None, None, False)
            row: dict = {"name": name, "method": method, "kw": [], "kwv": {}, "arg0": a0[:200] if a0 else a0,
                         "kind0": kind0, "nargs": len(args), **where(k)}
            if is_new:
                row["new"] = True
            opts = self.options(args[-1]) if args else None
            if opts:
                row["kw"], row["kwv"] = opts
            if len(calls) < CAP:
                calls.append(row)
            recv_a = recv_e = -1
            if unknown or len(parts) > 1:
                recv_e = k - 3
                recv_a = self.chain_start(recv_e)
            last = parts[-1]
            # ---- event wiring
            if recv_e >= 0 and len(args) >= 2 and (last == "addEventListener" or (
                    last == "on" and kind0 == "str" and not tpl0)):
                ev: dict = {"event": a0 if kind0 == "str" and not tpl0 else None, "on": self.src(recv_a, recv_e, 160),
                            "via": last, **where(k)}
                sel = self.selects_of(recv_a, recv_e)
                if sel:
                    ev["selects"] = sel
                ev.update(self.handler_of(args[1]))
                if ev["event"] is None:
                    self.note(t.line, "an event listener", "the event's name is not written as text")
                events.append(ev)
            # ---- selections of the page
            if last in _SELECTORS and (name is None or parts[0] in ("document", "this") or len(parts) > 1 or unknown):
                if kind0 == "str" and not tpl0:
                    selects.append({"how": last, "selector": _SELECTORS[last].format(a0), **where(k)})
                elif args and (name or "").startswith("document."):
                    self.note(t.line, f"a selection ({last})", "the selector is built when the program runs")
            # ---- requests
            req: dict | None = None
            if name in ("fetch", "window.fetch", "globalThis.fetch", "self.fetch") and args:
                req = {"via": "fetch", "method": "GET"}
                if len(args) > 1:
                    o2 = self.options(args[1])
                    if o2 is None:
                        req["method"] = None
                    elif "method" in o2[0]:
                        req["method"] = o2[1]["method"].upper() if "method" in o2[1] else None
            elif last == "open" and kind0 == "str" and str(a0).upper() in _HTTP and len(args) >= 2 and not is_new:
                req = {"via": "XMLHttpRequest", "method": str(a0).upper()}
                a0, kind0, tpl0 = self.arg_text(args[1])
            elif is_new and name in ("EventSource", "WebSocket") and args:
                req = {"via": name, "method": "GET"}
            elif name == "navigator.sendBeacon" and args:
                req = {"via": "sendBeacon", "method": "POST"}
            if req is not None:
                if kind0 == "str":
                    req["url"] = a0
                    if tpl0:
                        req["template"] = True
                else:
                    req["url"] = None
                    self.note(t.line, f"a request ({req['via']})", "its address is built when the program runs")
                if req.get("method") is None:
                    self.note(t.line, f"a request ({req['via']})", "its method is not written as text")
                requests.append({**req, **where(k)})
            # ---- storage and query parameters
            if len(parts) >= 2 and parts[-2] in _STORES and last in ("getItem", "setItem", "removeItem"):
                storage.append({"store": parts[-2], "op": last, "key": a0 if kind0 == "str" and not tpl0 else None,
                                **where(k)})
                if not (kind0 == "str" and not tpl0):
                    self.note(t.line, f"a {parts[-2]} key", "the key is built when the program runs")
            if last == "get" and kind0 == "str" and not tpl0 and recv_e >= 0:
                recv = self.src(recv_a, recv_e, 200)
                if "searchParams" in recv or "URLSearchParams" in recv or recv in self.params_of:
                    params.append({"name": a0, **where(k)})
            # ---- what a rule cannot follow
            if name == "eval":
                self.note(t.line, "eval(…)", "code built from text when the program runs")
            elif name == "Function" and is_new:
                self.note(t.line, "new Function(…)", "code built from text when the program runs")
            elif name in ("document.write", "document.writeln"):
                self.note(t.line, name + "(…)", "the page is written when the program runs")
            elif name in ("setTimeout", "setInterval") and kind0 == "str":
                self.note(t.line, name + " with text", "code built from text when the program runs")
            elif name in ("require",) and kind0 == "str" and not tpl0:
                self.imports.append({"module": a0, "line": t.line, "commonjs": True})
            elif name == "require" and args:
                self.note(t.line, "a module asked for by require", "it is named when the program runs")
            if last == "sort" and not args and method:
                form("sort-no-comparator", k)
            if name == "parseInt" and len(args) == 1:
                form("parseint-no-radix", k)
        # what looks like JSX: a tag where an expression begins
        for k, t in enumerate(T[:-2]):
            if t.kind == "p" and t.text == "<" and k > 0 and T[k + 1].kind == "i" and T[k + 1].start == t.end and (
                    self.is_(k - 1, "return") or self.is_(k - 1, "(") or self.is_(k - 1, "=>") or self.is_(
                        k - 1, "=")) and (
                    self.is_(k + 2, ">") or self.is_(k + 2, "/") or T[k + 2].kind == "i"):
                self.note(t.line, "what looks like JSX", "JSX is not JavaScript: this reader does not read it")
                break
        return {"events": events, "selects": selects, "requests": requests, "storage": storage, "params": params,
                "calls": calls, "attrs": attrs, "forms": forms}

    def read(self) -> dict:
        self.scope(0, len(self.T), False)
        flat = self.flat()
        module = self.forced if self.forced is not None else (
            self.path.lower().endswith(".mjs") or any(not i.get("commonjs") and not i.get("dynamic")
                                                      for i in self.imports)
            or any(not e.get("commonjs") for e in self.exports))
        listed = {str(e.get("of") or e.get("name")) for e in self.exports if not e.get("from")}
        for d in self.defs:
            closure = d.pop("closure", False)
            if str(d["qual"]).split(".", 1)[0] in self.handed:
                d["global"] = True
            d["scope"] = "global" if d.pop("global", False) else ("closure" if closure else
                                                                  ("module" if module else "global"))
            # a name an `export { … }` list (or `module.exports`) names is exported, wherever the list stands
            top = str(d["qual"]).split(".", 1)[0]
            if not closure and not d.get("exported") and top in listed:
                d["exported"] = True
        for c in self.constants:
            closure = c.pop("closure", False)
            c["scope"] = "closure" if closure else ("module" if module else "global")
        for imp in self.imports:
            m = str(imp.get("module") or "")
            if m and not m.startswith((".", "/")) and not re.match(r"^[a-z][a-z0-9+.-]*:", m, re.I) \
                    and not imp.get("commonjs"):
                self.note(imp["line"], f"the bare module name {m}",
                          "a browser needs an import map or a build step to find it")
        self.defs.sort(key=lambda d: (d["line"], d["end"] * -1))
        return {**flat, "module": bool(module)}


def _file_doc(comments: list[dict], toks: list[Tok]) -> str | None:
    if not comments:
        return None
    first = comments[0]
    if toks and first["line"] > toks[0].line:
        return None
    return _doc_text(first["text"])


def _lines_in(text: str) -> int:
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def _read(path: str, text: str, module: bool | None) -> tuple[_Reader, dict]:
    r = _Reader(path, text, module)
    return r, r.read()


def outline(path: str, text: str, *, module: bool | None = None) -> dict:
    """A JavaScript file's outline, read as text (never run): `{ok, language, lines, module, doc, imports, exports,
    defs, constants, events, selects, requests, storage, params, unread}`.

    - `defs`: the functions and classes at the top of the file, a class's methods (`qual` `Class.method`), the
      functions of a top-level object (`api.load`), and those one level inside a function run at once or when the
      page is ready; each `{name, qual, kind, line, end, signature, params, exported, scope, doc}`, `scope` one of
      `module`, `global` (a classic script's top level: any script of the page reaches it) or `closure`.
    - `events`: `{event, on, selects, handler, via, line, in}`: `on` the target as written, `selects` the element it
      names when a rule can tell (`#add`, `document`), `handler` a name or `(written in place)`.
    - `selects`: `{how, selector, line, in}`; `requests`: `{via, method, url, template, line, in}`, `url` and
      `method` null where they are not written as text; `storage`: `{store, op, key, line, in}`; `params`: the query
      parameters read, `{name, line, in}`.
    - `unread`: what the reader could not read, `{line, what, why}`.

    `module` forces how the script is loaded (a page says `type="module"`); else it is a module when it imports or
    exports. A text that cannot be cut into tokens gives `{ok: false, language, line, message}`."""
    try:
        r, flat = _read(path, text, module)
    except Unreadable as e:
        return {"ok": False, "language": LANGUAGE, "line": int(e.line), "message": str(e)}
    out: dict = {"ok": True, "language": LANGUAGE, "lines": _lines_in(text), "module": flat["module"]}
    doc = _file_doc(r.comments, r.T)
    if doc:
        out["doc"] = doc
    out.update(imports=r.imports, exports=r.exports, defs=r.defs, constants=r.constants,
               events=flat["events"], selects=flat["selects"], requests=flat["requests"], storage=flat["storage"],
               params=flat["params"], unread=sorted(r.unread, key=lambda u: u["line"]))
    return out


def uses(path: str, text: str, *, module: bool | None = None) -> dict:
    """What a JavaScript file takes from its language and its platform, read as text: the ground's input (MacroCOSM
    OES 18.4.9; Thym 20.10), in the shape Python's is. `{ok, language, imports, calls, attrs, forms, strings}`:

    - `imports`: `{module, line}`;
    - `calls`: `{name, method, kw, kwv, arg0, kind0, nargs, line, in}`: `name` the callee as written when it is a
      dotted name (`JSON.parse`, `document.getElementById`, `fetch`), `method` its last part for a call on anything,
      `kw` the keys of a last argument written as an object, `kwv` those set to plain text (`{method: 'POST'}`),
      `arg0` the first argument when it is text;
    - `attrs`: `{name, line, in}`, a dotted read of the platform (`location.search`, `navigator.language`);
    - `forms`: `{form, line, in}`: `loose-equality`, `strict-equality`, `plus`, `or-default`, `nullish-default`,
      `optional-chain`, `division`, `remainder`, `bitwise`, `increment`, `spread`, `typeof`, `delete`, `await`,
      `yield`, `throw`, `try`, `class`, `new`, `instanceof`, `switch`, `with`, `async`, `for-in`, `for-of`,
      `regex-literal`, `template-literal`, `float-literal`, `bigint`, `sort-no-comparator`, `parseint-no-radix`,
      and `module` for a file that imports or exports by statement;
    - `strings`: the distinct text constants of the file (at most 80 characters each)."""
    try:
        r, flat = _read(path, text, module)
    except Unreadable as e:
        return {"ok": False, "language": LANGUAGE, "line": int(e.line), "message": str(e)}
    strings: list[str] = []
    seen: set[str] = set()
    for t in r.T:
        if t.kind == "s" and isinstance(t.value, str) and len(t.value) <= 80 and t.value not in seen:
            seen.add(t.value)
            strings.append(t.value)
            if len(strings) >= 400:
                break
    forms = list(flat["forms"])
    marks = [int(x["line"]) for x in list(r.imports) + list(getattr(r, "exports", None) or [])
             if isinstance(x, dict) and x.get("line")]
    if marks:                                             # the file is a module: it imports or exports by statement
        forms.insert(0, {"form": "module", "line": min(marks)})
    return {"ok": True, "language": LANGUAGE,
            "imports": [{"module": i["module"], "line": i["line"]} for i in r.imports if i.get("module")],
            "calls": flat["calls"], "attrs": flat["attrs"], "forms": forms, "strings": strings}


def parse(path: str, text: str) -> dict:
    """`{ok: true}` when the text is cut into tokens with every comment, string, template and bracket closed, else
    `{ok: false, line, message}`. A structural reading, not a full parse: nothing checks the grammar of a statement."""
    try:
        _match(tokenize(text)[0])
    except Unreadable as e:
        return {"ok": False, "line": int(e.line), "message": str(e)}
    return {"ok": True}


def calls_in(code: str) -> list[str]:
    """The names a snippet calls (an inline handler's `add(this)`, `Cart.pay()`), dotted as written, in order, each
    once; `[]` for a snippet the reader cannot cut into tokens."""
    try:
        toks = tokenize(code)[0]
    except Unreadable:
        return []
    out: list[str] = []
    for k, t in enumerate(toks[:-1]):
        if not (t.kind == "i" and toks[k + 1].kind == "p" and toks[k + 1].text == "("):
            continue
        parts, j = [t.text], k
        while j >= 2 and toks[j - 1].kind == "p" and toks[j - 1].text == "." and toks[j - 2].kind == "i":
            j -= 2
            parts.insert(0, toks[j].text)
        if j >= 1 and toks[j - 1].kind == "p" and toks[j - 1].text in (".", "?."):
            continue                                        # a call on a value (`x().y()`, `this.go()`): not a name
        if parts[0] in ("this", "super"):
            continue
        name = ".".join(parts)
        if name not in out:
            out.append(name)
    return out


__all__ = ["LANGUAGE", "Unreadable", "calls_in", "outline", "parse", "tokenize", "uses"]
