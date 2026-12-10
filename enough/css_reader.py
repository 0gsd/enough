"""The CSS reader: what a style sheet's text says, read without running or fetching anything.

It is the syntax engine's reader for `css` (`enough/languages.py` names it; `enough/repo_engine.py` calls it). It reads
text only: it follows no `@import`, fetches no address, and applies no rule to any page. Standard library only.

What it reads: the rules (a selector and its declarations, nested rules included), the at-rules (`@media`, `@supports`,
`@layer`, `@container`, `@font-face`, `@keyframes`, `@import` and the rest by name), the custom properties a sheet
defines and where, the ids, classes, elements and attributes its selectors name, and the addresses it points at.

What it does not read, and says so in `unread` instead of guessing: text that looks like Sass or Less (a `$name:`
variable, `@mixin`, `@include`, `@extend`, `@use`, a `//` comment), an at-rule it does not know, text outside any rule,
and an old `expression(...)` value. A sheet whose comment, string or brace never closes is not read at all: the answer
is `{ok: False, language, line, message}`.

What is left out on purpose: the cascade (which rule wins on which element is the browser's work, and needs the page);
selector matching; shorthand expansion; the value grammar of each property. The reader says what is written, not what
a browser computes.
"""

from __future__ import annotations

import re

LANGUAGE = "css"
CAP = 4000
DOC_CAP = 600

# at-rules whose block holds rules
_GROUPS = {"media", "supports", "layer", "container", "scope", "document", "starting-style"}
# at-rules whose block holds declarations
_DECLS = {"font-face", "page", "property", "counter-style", "font-palette-values", "view-transition", "position-try"}
# at-rules whose block holds something of their own (read by name only)
_OWN = {"keyframes", "font-feature-values"}
_STATEMENTS = {"import", "charset", "namespace", "layer"}
_SASS = {"mixin", "include", "extend", "use", "forward", "function", "return", "if", "else", "each", "for", "while"}

_IDENT = r"-?(?:[A-Za-z_]|[^\x00-\x7f]|\\.)(?:[\w-]|[^\x00-\x7f]|\\.)*"
_ID = re.compile(r"#(" + _IDENT + ")")
_CLASS = re.compile(r"\.(" + _IDENT + ")")
_ATTR = re.compile(r"\[\s*(" + _IDENT + ")")
_PSEUDO = re.compile(r"(::?)(" + _IDENT + ")")
_ELEMENT = re.compile(r"(?:^|[\s>+~,(])(" + _IDENT + r")(?![\w(-])")
_FUNC = re.compile(r"(" + _IDENT + r")\(")
_URL = re.compile(r"url\(\s*(?:\"([^\"]*)\"|'([^']*)'|([^)\s]*))\s*\)", re.I)
_VAR = re.compile(r"var\(\s*(--[\w-]+)")
_UNIT = re.compile(r"(?<![\w.#-])-?\d*\.?\d+(%|[a-z]+)\b", re.I)
_RELATIVE = {"em", "rem", "ch", "ex", "lh", "rlh", "%"}
_VIEWPORT = {"vw", "vh", "vmin", "vmax", "dvh", "dvw", "svh", "svw", "lvh", "lvw", "vi", "vb"}


class Unreadable(ValueError):
    """The sheet cannot be cut into rules; `line` is where."""

    def __init__(self, line: int, message: str):
        super().__init__(message)
        self.line = line


def _is_local(url: str) -> bool:
    u = url.strip()
    return bool(u) and not re.match(r"^(?:[a-z][a-z0-9+.-]*:|//)", u, re.I)


def _blank_comments(text: str) -> tuple[str, list[tuple[int, str]]]:
    """The text with every comment turned to spaces (line breaks kept), and the comments with their lines."""
    out: list[str] = []
    comments: list[tuple[int, str]] = []
    i, n, line = 0, len(text), 1
    quote = ""
    while i < n:
        c = text[i]
        if quote:
            if c == "\\" and i + 1 < n:
                out.append(text[i:i + 2])
                line += text[i + 1] == "\n"
                i += 2
                continue
            if c == "\n":
                raise Unreadable(line, "a string is not closed on its line")
            if c == quote:
                quote = ""
            out.append(c)
            i += 1
            continue
        if c in "\"'":
            quote = c
            out.append(c)
            i += 1
            continue
        if c == "/" and text.startswith("/*", i):
            j = text.find("*/", i + 2)
            if j < 0:
                raise Unreadable(line, "a comment is never closed")
            body = text[i:j + 2]
            comments.append((line, body[2:-2]))
            out.append(re.sub(r"[^\n]", " ", body))
            line += body.count("\n")
            i = j + 2
            continue
        if c == "\n":
            line += 1
        out.append(c)
        i += 1
    if quote:
        raise Unreadable(line, "a string is not closed")
    return "".join(out), comments


def _doc_text(body: str) -> str:
    lines = [re.sub(r"^\s*\*+ ?", "", ln).rstrip() for ln in body.strip("*").splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines).strip())[:DOC_CAP]


class _Reader:
    def __init__(self, path: str, text: str):
        self.path = path
        self.raw = text
        self.text, self.comments = _blank_comments(text)
        self.starts = [0]
        for m in re.finditer("\n", self.text):
            self.starts.append(m.end())
        self.imports: list[dict] = []
        self.rules: list[dict] = []
        self.at: list[dict] = []
        self.custom: list[dict] = []
        self.urls: list[dict] = []
        self.keyframes: list[dict] = []
        self.fonts: list[dict] = []
        self.unread: list[dict] = []
        self.ids: dict[str, int] = {}
        self.classes: dict[str, int] = {}
        self.elements: dict[str, int] = {}
        self.attributes: dict[str, int] = {}
        self.pseudos: dict[str, int] = {}
        # for `uses`
        self.calls: list[dict] = []
        self.attrs: list[dict] = []
        self.forms: list[dict] = []
        self._noted: set[tuple[int, str]] = set()

    def line(self, pos: int) -> int:
        lo, hi = 0, len(self.starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.starts[mid] <= pos:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    def note(self, line: int, what: str, why: str) -> None:
        if (line, what) not in self._noted and len(self.unread) < CAP:
            self._noted.add((line, what))
            self.unread.append({"line": line, "what": what, "why": why})

    def form(self, name: str, line: int, where: str) -> None:
        if len(self.forms) < CAP:
            row = {"form": name, "line": line}
            if where:
                row["in"] = where
            self.forms.append(row)

    # ---- cutting a stretch of text into statements ---------------------------------------------------------------

    def statements(self, a: int, b: int):
        """Yield `(prelude, at, body_a, body_b, end)`: a statement's own text, where it starts, and its block's
        inside (both -1 for a statement with no block)."""
        t = self.text
        i = a
        start = -1
        depth = 0                                                          # ( and [ only
        quote = ""
        while i < b:
            c = t[i]
            if quote:
                if c == "\\":
                    i += 2
                    continue
                if c == quote:
                    quote = ""
                i += 1
                continue
            if start < 0 and not c.isspace():
                start = i
            if c in "\"'":
                quote = c
            elif c in "([":
                depth += 1
            elif c in ")]":
                depth = max(0, depth - 1)
            elif c == ";" and depth == 0:
                if start >= 0 and start < i:
                    yield t[start:i].strip(), start, -1, -1, i
                start = -1
            elif c == "{" and depth == 0:
                j = self.close(i, b)
                yield t[start if start >= 0 else i:i].strip(), start if start >= 0 else i, i + 1, j, j
                i = j + 1
                start = -1
                continue
            elif c == "}" and depth == 0:
                raise Unreadable(self.line(i), "a } closes nothing")
            i += 1
        if start >= 0 and t[start:b].strip():
            yield t[start:b].strip(), start, -1, -1, b

    def close(self, o: int, b: int) -> int:
        t = self.text
        depth, i, quote = 0, o, ""
        while i < b:
            c = t[i]
            if quote:
                if c == "\\":
                    i += 2
                    continue
                if c == quote:
                    quote = ""
            elif c in "\"'":
                quote = c
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return i
            i += 1
        raise Unreadable(self.line(o), f"a {{ opened on line {self.line(o)} is never closed")

    # ---- the pieces ----------------------------------------------------------------------------------------------

    def selector(self, sel: str) -> None:
        bare = re.sub(r"\"[^\"]*\"|'[^']*'", '""', sel)
        for m in _ID.finditer(bare):
            self.ids[m.group(1)] = self.ids.get(m.group(1), 0) + 1
        for m in _CLASS.finditer(bare):
            self.classes[m.group(1)] = self.classes.get(m.group(1), 0) + 1
        for m in _ATTR.finditer(bare):
            self.attributes[m.group(1)] = self.attributes.get(m.group(1), 0) + 1
        for m in _PSEUDO.finditer(bare):
            self.pseudos[m.group(2).lower()] = self.pseudos.get(m.group(2).lower(), 0) + 1
        plain = re.sub(r"\[[^\]]*\]", " ", bare)
        plain = re.sub(r"[#.:]+" + _IDENT, " ", plain)
        for m in _ELEMENT.finditer(plain):
            name = m.group(1).lower()
            if name not in ("and", "not", "or", "of", "n", "even", "odd", "from", "to"):
                self.elements[name] = self.elements.get(name, 0) + 1

    def declaration(self, text: str, pos: int, where: str, ctx: str) -> dict | None:
        """One `property: value`; None when the text is no declaration."""
        line = self.line(pos)
        if ":" not in text:
            if text.startswith("$") or text.startswith("@"):
                self.note(line, "what looks like Sass or Less", "this reader reads CSS as browsers do, not a "
                                                                   "preprocessor's language")
            else:
                self.note(line, "text that is no declaration", "it has no property and value")
            return None
        prop, value = text.split(":", 1)
        prop, value = prop.strip(), " ".join(value.split())
        if prop.startswith("$") or not re.fullmatch(r"(?:--[\w-]*|[*_]?[A-Za-z-][\w-]*)", prop):
            self.note(line, "what looks like Sass or Less" if prop.startswith(("$", "@", "&")) else
                      "text that is no declaration", "this reader reads CSS as browsers do")
            return None
        important = bool(re.search(r"!\s*important\s*$", value, re.I))
        row = {"property": prop if prop.startswith("--") else prop.lower(), "value": value[:240], "line": line}
        if important:
            row["important"] = True
            self.form("important", line, where)
        low = value.lower()
        name = row["property"]
        if name.startswith("--"):
            c = {"name": name, "value": value[:240], "selector": where, "line": line}
            if ctx:
                c["in"] = ctx
            if len(self.custom) < CAP:
                self.custom.append(c)
            self.form("custom-property", line, where)
        else:
            if len(self.attrs) < CAP:
                self.attrs.append({"name": name, "line": line, **({"in": where} if where else {})})
        for m in _URL.finditer(value):
            u = next((g for g in m.groups() if g is not None), "")
            if u.startswith("data:"):
                u = "data:"
            if len(self.urls) < CAP:
                self.urls.append({"url": u, "line": line, "property": name, "local": _is_local(u)})
        for m in _FUNC.finditer(value):
            f = m.group(1).lower()
            if f == "expression":
                self.note(line, "expression(…)", "an old browser's script inside a style: not read")
            if len(self.calls) < CAP:
                arg = value[m.end():].split(")", 1)[0].strip()[:80]
                self.calls.append({"name": f, "method": None, "arg0": arg, "kind0": "str", "line": line,
                                   **({"in": where} if where else {})})
        if _VAR.search(value):
            self.form("var", line, where)
        if "calc(" in low:
            self.form("calc", line, where)
        units = {u.lower() for u in _UNIT.findall(value)}
        if units & _RELATIVE:
            self.form("relative-unit", line, where)
        if units & _VIEWPORT:
            self.form("viewport-unit", line, where)
        if "px" in units:
            self.form("pixel-unit", line, where)
        if name == "display":
            for v in ("flex", "grid", "none", "contents"):
                if re.search(r"\b(?:inline-)?" + v + r"\b", low):
                    self.form("display-" + v, line, where)
        elif name == "position":
            for v in ("fixed", "sticky", "absolute", "relative"):
                if re.search(r"\b" + v + r"\b", low):
                    self.form("position-" + v, line, where)
        elif name == "z-index":
            self.form("z-index", line, where)
        elif name in ("transition", "transition-property", "transition-duration"):
            self.form("transition", line, where)
        elif name in ("animation", "animation-name"):
            self.form("animation", line, where)
        elif name == "float":
            self.form("float", line, where)
        elif name in ("overflow", "overflow-x", "overflow-y"):
            self.form("overflow", line, where)
        if name.startswith(("-webkit-", "-moz-", "-ms-", "-o-")) or re.search(r"(?<![\w-])-(?:webkit|moz|ms|o)-", low):
            self.form("vendor-prefix", line, where)
        return row

    def block(self, a: int, b: int, where: str, ctx: str) -> list[dict]:
        """A declarations block; nested rules are walked as rules."""
        decls: list[dict] = []
        for prelude, at, ba, bb, _end in self.statements(a, b):
            if ba < 0:
                if prelude.startswith("@"):
                    self.at_statement(prelude, at, ctx)
                    continue
                d = self.declaration(prelude, at, where, ctx)
                if d:
                    decls.append(d)
            elif prelude.startswith("@"):
                self.at_block(prelude, at, ba, bb, ctx, where)
            else:
                # a nested rule (CSS nesting): the parent's selector goes in front unless & places it
                sel = " ".join(prelude.split())
                if re.search(r":\s*[^{}]*$", sel) and not re.search(r"[&.#>+~\[]", sel) and where and \
                        re.match(r"^[\w-]+\s*:\s", sel) and not _PSEUDO.match(sel.split(":", 1)[1].strip() and ":" +
                                                                                 sel.split(":", 1)[1].strip()):
                    self.note(self.line(at), "what looks like Sass or Less", "a property written as a block")
                    continue
                self.form("nesting", self.line(at), where)
                full = ", ".join((p.replace("&", where) if "&" in p else f"{where} {p}".strip())
                                 for p in _commas(sel)) if where else sel
                self.rule(full, at, ba, bb, ctx)
        return decls

    def rule(self, sel: str, at: int, ba: int, bb: int, ctx: str) -> None:
        sel = " ".join(sel.split())
        line = self.line(at)
        if not sel:
            self.note(line, "a block with no selector", "nothing says what it styles")
            return
        if sel.startswith(("%", "$")) or "#{" in sel:
            self.note(line, "what looks like Sass or Less", "this reader reads CSS as browsers do")
            return
        row = {"selector": sel[:300], "line": line, "end": self.line(bb)}
        if ctx:
            row["in"] = ctx
        idx = len(self.rules)
        if idx < CAP:
            self.rules.append(row)
        self.selector(sel)
        if "#" in re.sub(r"\[[^\]]*\]|\"[^\"]*\"", "", sel) and _ID.search(sel):
            self.form("id-selector", line, sel[:120])
        for p in ("hover", "focus", "focus-visible", "focus-within", "active", "disabled", "checked", "target",
                  "has", "is", "where", "not", "before", "after", "placeholder", "root", "nth-child"):
            if re.search(r":" + re.escape(p) + r"(?![\w-])", sel, re.I):
                self.form(p if p in ("before", "after", "placeholder") else "pseudo-" + p, line, sel[:120])
        if "*" in re.sub(r"\[[^\]]*\]", "", sel):
            self.form("universal-selector", line, sel[:120])
        decls = self.block(ba, bb, sel[:300], ctx)
        row["declarations"] = len(decls)
        row["properties"] = sorted({d["property"] for d in decls})[:60]

    def at_statement(self, prelude: str, at: int, ctx: str) -> None:
        line = self.line(at)
        m = re.match(r"@([\w-]+)\s*(.*)$", prelude, re.S)
        if not m:
            self.note(line, "an at-rule with no name", "nothing to read")
            return
        name, rest = m.group(1).lower(), " ".join(m.group(2).split())
        if name == "import":
            mu = _URL.match(rest) or re.match(r"\"([^\"]*)\"|'([^']*)'", rest)
            if not mu:
                self.note(line, "an @import", "its address is not written as text")
                return
            u = next((g for g in mu.groups() if g is not None), "")
            row = {"url": u, "line": line, "local": _is_local(u)}
            media = rest[mu.end():].strip()
            if media:
                row["media"] = media[:160]
            self.imports.append(row)
            self.form("import", line, "")
            return
        if name in _SASS:
            self.note(line, "what looks like Sass or Less", f"@{name} is a preprocessor's word, not CSS")
            return
        if name not in _STATEMENTS:
            self.note(line, f"@{name}", "an at-rule this reader does not know")
        self.at.append({"rule": name, "prelude": rest[:200], "line": line, "end": line, **({"in": ctx} if ctx else {})})
        if name == "layer":
            self.form("layer", line, "")

    def at_block(self, prelude: str, at: int, ba: int, bb: int, ctx: str, where: str = "") -> None:
        line = self.line(at)
        m = re.match(r"@([\w-]+)\s*(.*)$", prelude, re.S)
        if not m:
            self.note(line, "an at-rule with no name", "nothing to read")
            return
        name, rest = m.group(1).lower(), " ".join(m.group(2).split())
        plain = re.sub(r"^-(?:webkit|moz|ms|o)-", "", name)
        if plain in _SASS:
            self.note(line, "what looks like Sass or Less", f"@{name} is a preprocessor's word, not CSS")
            return
        row = {"rule": name, "prelude": rest[:200], "line": line, "end": self.line(bb)}
        if ctx:
            row["in"] = ctx
        self.at.append(row)
        label = f"@{name} {rest}".strip()[:200]
        inner = f"{ctx} / {label}" if ctx else label
        if plain in _GROUPS:
            form = {"media": "media-query", "supports": "supports", "layer": "layer", "container": "container-query"}
            self.form(form.get(plain, plain), line, "")
            low = rest.lower()
            for key in ("prefers-color-scheme", "prefers-reduced-motion", "prefers-contrast", "print", "min-width",
                        "max-width", "orientation", "hover"):
                if key in low and plain == "media":
                    self.form("media-" + key, line, "")
            if where:
                # a group nested in a rule: its declarations belong to the rule
                self.form("nesting", line, where)
                self.block(ba, bb, where, inner)
            else:
                self.walk(ba, bb, inner)
        elif plain in _DECLS:
            decls = self.block(ba, bb, label, ctx)
            row["properties"] = sorted({d["property"] for d in decls})[:60]
            if plain == "font-face":
                self.form("font-face", line, "")
                fam = next((d["value"].strip("\"' ") for d in decls if d["property"] == "font-family"), "")
                self.fonts.append({"family": fam, "line": line})
            if plain == "property":
                self.form("registered-property", line, "")
        elif plain in _OWN:
            if plain == "keyframes":
                self.form("keyframes", line, "")
                steps = [" ".join(p.split()) for p, _a, sa, _sb, _e in self.statements(ba, bb) if sa >= 0]
                self.keyframes.append({"name": rest.strip("\"' "), "line": line, "end": self.line(bb),
                                       "steps": steps[:40]})
                for _p, sat, sa, sb, _e in self.statements(ba, bb):
                    if sa >= 0:
                        self.block(sa, sb, label, ctx)
        else:
            self.note(line, f"@{name}", "an at-rule this reader does not know: its block is not read")

    def walk(self, a: int, b: int, ctx: str) -> None:
        for prelude, at, ba, bb, _end in self.statements(a, b):
            if ba < 0:
                if prelude.startswith("@"):
                    self.at_statement(prelude, at, ctx)
                elif prelude.startswith("$") or prelude.startswith("//"):
                    self.note(self.line(at), "what looks like Sass or Less",
                              "this reader reads CSS as browsers do, not a preprocessor's language")
                else:
                    self.note(self.line(at), "text outside any rule", "it is no rule and no at-rule")
            elif prelude.startswith("@"):
                self.at_block(prelude, at, ba, bb, ctx)
            else:
                if prelude.lstrip().startswith("//"):
                    self.note(self.line(at), "what looks like Sass or Less", "CSS has no // comment")
                    prelude = "\n".join(ln for ln in prelude.splitlines() if not ln.lstrip().startswith("//"))
                self.rule(prelude, at, ba, bb, ctx)

    def read(self) -> dict:
        self.walk(0, len(self.text), "")
        out: dict = {"ok": True, "language": LANGUAGE, "lines": self.raw.count("\n") + (
            1 if self.raw and not self.raw.endswith("\n") else 0)}
        if self.comments and not self.text[:self.starts[min(len(self.starts) - 1, self.comments[0][0] - 1)]].strip():
            doc = _doc_text(self.comments[0][1])
            if doc:
                out["doc"] = doc
        out.update({
            "imports": self.imports, "rules": self.rules, "at": self.at, "custom": self.custom,
            "keyframes": self.keyframes, "fonts": self.fonts,
            "ids": sorted(self.ids), "classes": sorted(self.classes), "elements": sorted(self.elements),
            "attributes": sorted(self.attributes), "pseudos": sorted(self.pseudos),
            "urls": self.urls, "unread": self.unread,
        })
        return out


def _commas(sel: str) -> list[str]:
    """A selector list cut at its top-level commas."""
    parts, depth, cur = [], 0, []
    for c in sel:
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        if c == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
    parts.append("".join(cur).strip())
    return [p for p in parts if p]


def outline(path: str, text: str) -> dict:
    """What the sheet says: its rules, at-rules, custom properties, names and addresses; `unread` for what was not
    read. `{ok: False, language, line, message}` when the text cannot be cut into rules."""
    try:
        return _Reader(path, text).read()
    except Unreadable as e:
        return {"ok": False, "language": LANGUAGE, "line": e.line, "message": str(e)}


def uses(path: str, text: str) -> dict:
    """What the sheet uses, in the shape the ground's conditions read: `imports` (the sheets it imports), `calls`
    (the functions its values call: `var`, `calc`, `url`…), `attrs` (the properties it sets), `forms` (the
    constructs it is written with), `strings` (the addresses it points at)."""
    try:
        r = _Reader(path, text)
        r.read()
    except Unreadable as e:
        return {"ok": False, "language": LANGUAGE, "line": e.line, "message": str(e)}
    return {"ok": True, "language": LANGUAGE,
            "imports": [{"module": i["url"], "line": i["line"]} for i in r.imports],
            "calls": r.calls, "attrs": r.attrs, "forms": r.forms,
            "strings": sorted({u["url"] for u in r.urls})}


def parse(path: str, text: str) -> dict:
    """Whether the reader can cut the text into rules: `{ok: True}` or `{ok: False, line, message}`. This is the
    reader's structural reading, not a browser's parse."""
    o = outline(path, text)
    return {"ok": True} if o.get("ok") else {"ok": False, "line": o.get("line", 1), "message": o.get("message", "")}
