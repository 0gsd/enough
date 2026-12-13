"""The HTML reader: what a page's text says, read without opening it in any browser.

It is the syntax engine's reader for `html` (`enough/languages.py` names it; `enough/repo_engine.py` calls it). It
reads text only: it loads no script, sheet, image or frame the page points at, runs nothing, and builds no DOM. It
uses the standard library's `html.parser`, which reads tags as written and repairs nothing.

One page is one reading. Its inline `<script>` text goes to the JavaScript reader and its inline `<style>` text to
the CSS reader, each padded so that every line number they give is the page's own line; an inline handler attribute
(`onclick="..."`) goes to the JavaScript reader for the names it calls. So a page's outline carries the functions,
event wiring, requests and stored keys of its own scripts beside its controls and forms, in one set of coordinates.

What it reads: the title, language and metas; every element with an id; the controls a person can work (inputs,
buttons, selects, text areas, links with an address, anything with an inline handler) and the forms that hold them,
with each control's label where the page gives one; the resources the page asks for (scripts, sheets, images, frames,
media) and whether each is local; the inline scripts, styles and handlers.

What it does not read, and says so in `unread` instead of guessing: a data script (`application/json`, an import map,
a template language), a script in a language other than JavaScript, a `<template>`'s inside as controls of the page,
an element built by script when the page runs, and a page a server fills in (`{{ }}`, `{% %}`, `<?php`, `<%`). A page
whose comment, script or style never closes, or whose inline script or style its own reader cannot read, is not read
at all: the answer is `{ok: False, language, line, message}`.

What is left out on purpose: the tree's repair rules (what a browser does with a `<p>` left open), the accessibility
tree, layout, and every question of what the page looks like.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser

from enough import css_reader, js_reader

LANGUAGE = "html"
CAP = 4000
TEXT_CAP = 160

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
_CONTROLS = {"input", "button", "select", "textarea", "a", "summary", "details", "dialog", "output", "progress",
             "meter", "audio", "video", "canvas"}
_TEXTED = {"button", "label", "a", "title", "h1", "h2", "h3", "h4", "h5", "h6", "legend", "summary", "option",
           "caption", "th"}
_JS_TYPES = {"", "text/javascript", "application/javascript", "module", "text/ecmascript", "application/ecmascript",
             "text/jscript", "application/x-javascript"}
_DATA_TYPES = {"application/json", "application/ld+json", "importmap", "speculationrules"}
_RESOURCES = {"script": "src", "img": "src", "iframe": "src", "audio": "src", "video": "src", "source": "src",
              "embed": "src", "object": "data", "track": "src", "input": "src"}
_SERVER = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|<\?(?:php|=)|<%[=@ ]")


class Unreadable(ValueError):
    """The page cannot be read; `line` is where."""

    def __init__(self, line: int, message: str):
        super().__init__(message)
        self.line = line


def _is_local(url: str) -> bool:
    u = (url or "").strip()
    return bool(u) and not re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", u, re.I)


def _pad(text: str, line: int, col: int) -> str:
    """The snippet moved to its own place in the page: blank lines and spaces in front, so that every line number a
    reader gives is the page's own."""
    return "\n" * (line - 1) + " " * col + text


class _Page(HTMLParser):
    def __init__(self, path: str, text: str):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.text = text
        self.starts = [0]
        for m in re.finditer("\n", text):
            self.starts.append(m.end())
        self.doctype = ""
        self.lang = ""
        self.title = ""
        self.base = ""
        self.doc = ""
        self.metas: list[dict] = []
        self.ids: list[dict] = []
        self.classes: dict[str, int] = {}
        self.tags: dict[str, int] = {}
        self.controls: list[dict] = []
        self.forms: list[dict] = []
        self.links: list[dict] = []
        self.resources: list[dict] = []
        self.scripts: list[dict] = []
        self.styles: list[dict] = []
        self.handlers: list[dict] = []
        self.headings: list[dict] = []
        self.unread: list[dict] = []
        self.features: list[dict] = []                                     # {form, line} for `uses`
        self.inline_styles = 0
        self.stack: list[dict] = []                                        # open elements
        self.raw: dict | None = None                                       # the open <script> or <style>
        self.labels: dict[str, str] = {}                                   # for= id -> text
        self.seen_ids: dict[str, int] = {}
        self._first_comment = True
        self._noted: set[tuple[int, str]] = set()

    # ---- helpers -------------------------------------------------------------------------------------------------

    def line(self) -> int:
        return self.getpos()[0]

    def place(self) -> int:
        ln, col = self.getpos()
        return self.starts[min(ln - 1, len(self.starts) - 1)] + col

    def note(self, line: int, what: str, why: str) -> None:
        if (line, what) not in self._noted and len(self.unread) < CAP:
            self._noted.add((line, what))
            self.unread.append({"line": line, "what": what, "why": why})

    def feature(self, form: str, line: int) -> None:
        if len(self.features) < CAP:
            self.features.append({"form": form, "line": line})

    def open_form(self) -> dict | None:
        for el in reversed(self.stack):
            if el["tag"] == "form":
                return el.get("form")
        return None

    def inside(self, tag: str) -> dict | None:
        for el in reversed(self.stack):
            if el["tag"] == tag:
                return el
        return None

    # ---- the parser's calls --------------------------------------------------------------------------------------

    def handle_decl(self, decl: str) -> None:
        if decl.lower().startswith("doctype"):
            self.doctype = " ".join(decl.split())[:80]

    def handle_pi(self, data: str) -> None:
        self.note(self.line(), "a processing instruction (<?…)", "a server or tool fills it in: this is not the page "
                                                                  "a browser gets")

    def handle_comment(self, data: str) -> None:
        off = self.place()
        if self.text.find("-->", off) < 0 and not self.text[off:].rstrip().endswith("--!>"):
            raise Unreadable(self.line(), "a comment is never closed")
        if self._first_comment and not self.title and not self.stack_has_body():
            self.doc = " ".join(data.split())[:600]
        self._first_comment = False
        if "[if " in data and "endif" in data:
            self.note(self.line(), "a conditional comment", "only an old browser reads its inside")

    def stack_has_body(self) -> bool:
        return any(el["tag"] == "body" for el in self.stack) or bool(self.controls or self.ids)

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self.handle_starttag(tag, attrs, closed=True)

    def handle_starttag(self, tag: str, attrs: list, closed: bool = False) -> None:
        line = self.line()
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        self.tags[tag] = self.tags.get(tag, 0) + 1
        el: dict = {"tag": tag, "line": line, "id": a.get("id", ""), "text": []}
        in_template = self.inside("template") is not None
        if tag == "html":
            self.lang = a.get("lang", "")[:40]
        elif tag == "base":
            self.base = a.get("href", "")[:300]
            if self.base:
                self.note(line, "a <base> address", "every relative address on the page is read as written, not "
                                                    "moved by it")
        elif tag == "meta":
            row = {k: a[k][:300] for k in ("name", "property", "http-equiv", "charset", "content") if k in a}
            row["line"] = line
            self.metas.append(row)
            if a.get("name", "").lower() == "viewport":
                self.feature("meta-viewport", line)
            if a.get("http-equiv", "").lower() == "refresh":
                self.feature("meta-refresh", line)
            if a.get("http-equiv", "").lower() == "content-security-policy":
                self.feature("content-security-policy", line)
        # ---- ids and classes
        if a.get("id"):
            i = a["id"]
            self.seen_ids[i] = self.seen_ids.get(i, 0) + 1
            if self.seen_ids[i] == 2:
                self.feature("id-duplicate", line)
                self.note(line, f"the id {i!r} a second time", "an id names one element: which one a script gets is "
                                                               "the browser's choice")
            row = {"id": i[:120], "tag": tag, "line": line}
            for k in ("type", "name"):
                if a.get(k):
                    row[k] = a[k][:80]
            if in_template:
                row["in-template"] = True
            if len(self.ids) < CAP:
                self.ids.append(row)
        for c in a.get("class", "").split():
            self.classes[c] = self.classes.get(c, 0) + 1
        if "style" in a:
            self.inline_styles += 1
            if self.inline_styles == 1:
                self.feature("inline-style", line)
        # ---- inline handlers
        for k, v in a.items():
            if k.startswith("on") and len(k) > 2 and k[2:].isalpha():
                calls = js_reader.calls_in(v)
                self.handlers.append({"tag": tag, "id": a.get("id", ""), "event": k[2:], "code": v[:300],
                                      "line": line, "calls": calls})
                self.feature("inline-handler", line)
            elif k in ("href", "action", "formaction") and v.strip().lower().startswith("javascript:"):
                self.handlers.append({"tag": tag, "id": a.get("id", ""), "event": "click" if k == "href" else "submit",
                                      "code": v.strip()[11:][:300], "line": line,
                                      "calls": js_reader.calls_in(v.strip()[11:])})
                self.feature("javascript-address", line)
        # ---- forms and controls
        if tag == "form":
            form = {"id": a.get("id", ""), "name": a.get("name", ""), "action": a.get("action", "")[:300],
                    "method": (a.get("method", "get") or "get").lower(), "line": line, "end": line, "fields": []}
            if "novalidate" in a:
                form["novalidate"] = True
            if a.get("enctype"):
                form["enctype"] = a["enctype"][:80]
            el["form"] = form
            self.forms.append(form)
            self.feature("form", line)
            self.feature("form-" + ("post" if form["method"] == "post" else "dialog" if form["method"] == "dialog"
                                    else "get"), line)
        if tag in _CONTROLS and not (tag == "a" and "href" not in a) or any(h["line"] == line and h["tag"] == tag
                                                                              for h in self.handlers[-4:]):
            if tag in ("input", "button", "select", "textarea") or a.get("id") or a.get("href") or a.get("name") \
                    or tag in ("summary", "dialog") or (self.handlers and self.handlers[-1]["line"] == line):
                c: dict = {"tag": tag, "line": line}
                for k in ("id", "name", "type", "value", "placeholder", "href", "for", "role", "aria-label", "title",
                          "pattern", "min", "max", "step", "maxlength", "minlength", "accept", "target", "rel",
                          "download", "autocomplete", "list", "formaction", "formmethod"):
                    if a.get(k):
                        c[k] = a[k][:200]
                for k in ("required", "disabled", "readonly", "multiple", "checked", "autofocus", "open", "hidden"):
                    if k in a:
                        c[k] = True
                if tag == "input" and "type" not in c:
                    c["type"] = "text"
                if tag == "button" and "type" not in c:
                    c["type"] = "submit" if self.open_form() is not None else "button"
                form = self.open_form()
                owner = a.get("form", "")
                if owner:
                    c["form"] = owner
                elif form is not None:
                    c["form"] = form["id"] or form["name"] or f"line {form['line']}"
                lab = self.inside("label")
                if lab is not None:
                    lab.setdefault("wraps", []).append(c)
                if in_template:
                    c["in-template"] = True
                el["control"] = c
                if len(self.controls) < CAP:
                    self.controls.append(c)
                if form is not None and not owner and tag in ("input", "button", "select", "textarea"):
                    form["fields"].append(c.get("name") or c.get("id") or f"{tag} (line {line})")
                if "required" in a:
                    self.feature("input-required", line)
                if "autofocus" in a:
                    self.feature("autofocus", line)
                if "pattern" in a:
                    self.feature("input-pattern", line)
                if tag == "input":
                    self.feature("input-type-" + c["type"].lower()[:24], line)
                if tag == "a" and a.get("target", "").lower() == "_blank":
                    self.feature("target-blank", line)
                    if "noopener" not in a.get("rel", "").lower() and "noreferrer" not in a.get("rel", "").lower():
                        self.feature("target-blank-no-noopener", line)
                if tag == "a" and "download" in a:
                    self.feature("download", line)
        if tag == "a" and a.get("href"):
            h = a["href"]
            if len(self.links) < CAP:
                self.links.append({"href": h[:300], "line": line, "local": _is_local(h),
                                   **({"fragment": True} if h.startswith("#") else {})})
        if tag == "label":
            el["for"] = a.get("for", "")
        # ---- resources
        if tag == "link" and a.get("href"):
            rel = a.get("rel", "").lower()
            kind = "stylesheet" if "stylesheet" in rel else "icon" if "icon" in rel else \
                "manifest" if "manifest" in rel else "preload" if ("preload" in rel or "modulepreload" in rel) else \
                rel.split()[0] if rel else "link"
            row = {"tag": "link", "kind": kind, "url": a["href"][:300], "line": line, "local": _is_local(a["href"])}
            for k in ("media", "integrity", "crossorigin", "as", "type"):
                if a.get(k):
                    row[k] = a[k][:200]
            self.resources.append(row)
            if kind == "stylesheet":
                self.feature("link-stylesheet", line)
            if kind == "manifest":
                self.feature("web-manifest", line)
        elif tag in _RESOURCES and a.get(_RESOURCES[tag]) and not (tag == "input" and a.get("type") != "image"):
            url = a[_RESOURCES[tag]]
            if url.startswith("data:"):
                url = "data:"
            row = {"tag": tag, "kind": {"script": "script", "img": "image", "iframe": "frame", "audio": "media",
                                        "video": "media", "source": "media", "track": "media", "embed": "embed",
                                        "object": "embed", "input": "image"}[tag],
                   "url": url[:300], "line": line, "local": _is_local(url)}
            for k in ("type", "integrity", "crossorigin", "sandbox", "loading"):
                if a.get(k):
                    row[k] = a[k][:200]
            for k in ("defer", "async", "nomodule"):
                if k in a:
                    row[k] = True
            self.resources.append(row)
        if tag == "img":
            if "alt" not in a:
                self.feature("img-no-alt", line)
            if a.get("srcset"):
                self.note(line, "an image's srcset", "which address a browser picks depends on the screen")
        if tag == "iframe":
            self.feature("iframe", line)
            if "srcdoc" in a:
                self.note(line, "an <iframe>'s srcdoc", "a page inside the page: not read")
        if tag in ("dialog", "template", "details", "canvas", "video", "audio", "svg", "slot", "picture", "datalist"):
            self.feature(tag, line)
        if tag == "template":
            self.note(line, "a <template>'s inside", "it is no part of the page until a script puts it there; its ids "
                                                     "and controls are listed, marked in-template")
        if "-" in tag:
            self.feature("custom-element", line)
            self.note(line, f"<{tag}>", "a custom element: what it shows is its script's work")
        if "contenteditable" in a:
            self.feature("contenteditable", line)
        if "hidden" in a:
            self.feature("hidden", line)
        if any(k.startswith("aria-") for k in a) or "role" in a:
            self.feature("aria", line)
        if any(k.startswith("data-") for k in a):
            self.feature("data-attribute", line)
        if any(k.startswith(("v-", "x-", "ng-", "@", ":", "hx-", "(", "[", "*ng")) for k in a):
            self.feature("framework-attribute", line)
            self.note(line, "an attribute a library reads (" + next(k for k in a if k.startswith(
                ("v-", "x-", "ng-", "@", ":", "hx-", "(", "[", "*ng"))) + ")",
                "what it does is the library's work, which this reader does not know")
        # ---- raw text elements
        if tag in ("script", "style") and not closed:
            kind = a.get("type", "").strip().lower()
            self.raw = {"tag": tag, "line": line, "attrs": a, "type": kind, "data": [], "at": None}
            if tag == "script":
                if a.get("src"):
                    self.feature("script-module" if kind == "module" else "script-defer" if "defer" in a else
                                 "script-async" if "async" in a else "script-blocking", line)
                else:
                    self.feature("script-inline-module" if kind == "module" else "script-inline", line)
            else:
                self.feature("style-inline", line)
            return
        if tag not in VOID and not closed:
            self.stack.append(el)

    def handle_data(self, data: str) -> None:
        if self.raw is not None:
            if self.raw["at"] is None:
                self.raw["at"] = self.getpos()
            self.raw["data"].append(data)
            return
        if data.strip():
            for el in reversed(self.stack):
                if el["tag"] in _TEXTED:
                    el["text"].append(data)
                    break
            if _SERVER.search(data):
                self.note(self.line(), "text a server or a library fills in ({{ }}, {% %} or the like)",
                          "this file is a template, not the page a browser gets")

    def handle_endtag(self, tag: str) -> None:
        line = self.line()
        if self.raw is not None and tag == self.raw["tag"]:
            self.close_raw(line)
            return
        for k in range(len(self.stack) - 1, -1, -1):
            if self.stack[k]["tag"] == tag:
                for el in self.stack[k:][::-1]:
                    self.shut(el, line)
                del self.stack[k:]
                return

    def shut(self, el: dict, line: int) -> None:
        tag = el["tag"]
        text = " ".join("".join(el["text"]).split())[:TEXT_CAP]
        if tag == "title":
            self.title = text
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") and text:
            if len(self.headings) < 200:
                self.headings.append({"level": int(tag[1]), "text": text, "line": el["line"]})
        elif tag == "label":
            if el.get("for"):
                self.labels[el["for"]] = text
            for c in el.get("wraps", []):
                c.setdefault("label", text)
        elif tag == "form":
            el["form"]["end"] = line
        if "control" in el and text and tag in ("button", "a", "summary"):
            el["control"]["text"] = text
        # a parent that keeps text gets its child's text too (a <button><span>Save</span></button>)
        if text and tag not in _TEXTED:
            return
        if text:
            for up in reversed(self.stack[:self.stack.index(el)] if el in self.stack else []):
                if up["tag"] in _TEXTED:
                    up["text"].append(" " + text + " ")
                    break

    def close_raw(self, end_line: int) -> None:
        raw, self.raw = self.raw, None
        assert raw is not None
        data = "".join(raw["data"])
        at = raw["at"] or (raw["line"], 0)
        a = raw["attrs"]
        if raw["tag"] == "style":
            row: dict = {"line": raw["line"], "end": end_line}
            if a.get("media"):
                row["media"] = a["media"][:160]
            o = css_reader.outline(self.path, _pad(data, at[0], at[1]))
            if not o.get("ok"):
                raise Unreadable(o.get("line", raw["line"]), f"the <style> on line {raw['line']}: {o.get('message')}")
            row["outline"] = o
            row["text"] = (at[0], at[1], data)
            self.styles.append(row)
            return
        kind = raw["type"]
        row = {"line": raw["line"], "end": end_line, "type": kind or "classic"}
        if a.get("src"):
            if data.strip():
                self.note(raw["line"], "text inside a <script src>", "a browser ignores it when src is given")
            return
        if kind in _DATA_TYPES or kind.endswith("+json"):
            row["data"] = True
            self.scripts.append(row)
            self.note(raw["line"], f"a data script ({kind})", "it is data for a script, not a script: not read")
            if kind == "importmap":
                self.feature("import-map", raw["line"])
            return
        if kind not in _JS_TYPES:
            row["data"] = True
            self.scripts.append(row)
            self.note(raw["line"], f"a script of type {kind!r}", "not JavaScript a browser runs: not read")
            return
        if not data.strip():
            return
        o = js_reader.outline(self.path, _pad(data, at[0], at[1]), module=(kind == "module"))
        if not o.get("ok"):
            raise Unreadable(o.get("line", raw["line"]), f"the <script> on line {raw['line']}: {o.get('message')}")
        row["outline"] = o
        row["text"] = (at[0], at[1], data)
        self.scripts.append(row)

    # ---- the whole -----------------------------------------------------------------------------------------------

    def read(self) -> dict:
        self.feed(self.text)
        self.close_parser()
        if self.raw is not None:
            raise Unreadable(self.raw["line"], f"a <{self.raw['tag']}> opened on line {self.raw['line']} is never "
                                               "closed")
        last = self.text.count("\n") + 1
        for el in self.stack[::-1]:
            self.shut(el, last)
        self.stack = []
        for c in self.controls:
            if "label" not in c and c.get("id") and c["id"] in self.labels:
                c["label"] = self.labels[c["id"]]
        if not self.doctype:
            self.feature("no-doctype", 1)
        if _SERVER.search(self.text[:200000]) and not any("server" in u["what"] for u in self.unread):
            m = _SERVER.search(self.text)
            assert m is not None
            self.note(self.text.count("\n", 0, m.start()) + 1,
                      "text a server or a library fills in ({{ }}, {% %} or the like)",
                      "this file is a template, not the page a browser gets")
        out: dict = {"ok": True, "language": LANGUAGE,
                     "lines": self.text.count("\n") + (1 if self.text and not self.text.endswith("\n") else 0),
                     "doctype": self.doctype, "lang": self.lang, "title": self.title}
        if self.doc:
            out["doc"] = self.doc
        if self.base:
            out["base"] = self.base
        merged: dict[str, list] = {k: [] for k in ("imports", "exports", "defs", "constants", "events", "selects",
                                                   "requests", "storage", "params")}
        scripts = []
        for s in self.scripts:
            o = s.get("outline")
            row = {k: v for k, v in s.items() if k not in ("outline", "text")}
            if o:
                row["module"] = bool(o.get("module"))
                row["defs"] = len(o.get("defs", []))
                for k in merged:
                    merged[k].extend(o.get(k, []))
                for u in o.get("unread", []):
                    self.note(u["line"], u["what"], u["why"])
            scripts.append(row)
        styles = []
        sheet: dict[str, list] = {"rules": [], "custom": [], "at": [], "urls": [], "keyframes": []}
        names: dict[str, set] = {"ids": set(), "classes": set()}
        for s in self.styles:
            o = s["outline"]
            row = {k: v for k, v in s.items() if k not in ("outline", "text")}
            row["rules"] = len(o.get("rules", []))
            for k in sheet:
                sheet[k].extend(o.get(k, []))
            for k in names:
                names[k].update(o.get(k, []))
            for imp in o.get("imports", []):
                self.resources.append({"tag": "style", "kind": "stylesheet", "url": imp["url"], "line": imp["line"],
                                       "local": imp["local"]})
            for u in o.get("unread", []):
                self.note(u["line"], u["what"], u["why"])
            styles.append(row)
        out.update({
            "metas": self.metas, "headings": self.headings, "ids": self.ids, "classes": sorted(self.classes),
            "controls": self.controls, "forms": self.forms, "links": self.links,
            "resources": sorted(self.resources, key=lambda r: r["line"]),
            "scripts": scripts, "styles": styles, "handlers": self.handlers,
            **merged,
            "style": {**sheet, "ids": sorted(names["ids"]), "classes": sorted(names["classes"])},
            "unread": sorted(self.unread, key=lambda u: u["line"]),
        })
        return out

    def close_parser(self) -> None:
        # Older patch releases of html.parser (3.12.10, on CI's macOS runner) give a comment left open at the end of
        # a page to handle_data, not handle_comment, so the check there never runs; what is left unparsed says it.
        if self.rawdata.startswith("<!--") and not self.rawdata.rstrip().endswith("--!>"):
            raise Unreadable(self.line(), "a comment is never closed")
        HTMLParser.close(self)


def _read(path: str, text: str) -> tuple[_Page, dict]:
    p = _Page(path, text)
    return p, p.read()


def outline(path: str, text: str) -> dict:
    """What the page says: its title, ids, controls, forms, resources, and what its inline scripts and styles say,
    all in the page's own line numbers; `unread` for what was not read. `{ok: False, language, line, message}` when
    the page, or an inline script or style of it, cannot be read."""
    try:
        return _read(path, text)[1]
    except Unreadable as e:
        return {"ok": False, "language": LANGUAGE, "line": e.line, "message": str(e)}
    except AssertionError as e:                                            # html.parser's own refusal
        return {"ok": False, "language": LANGUAGE, "line": 1, "message": str(e) or "the page could not be read"}


def uses(path: str, text: str) -> dict:
    """What the page uses, in the shape the ground's conditions read: its inline scripts' and styles' uses, in the
    page's line numbers, and `forms` for the page's own constructs (`form-post`, `input-required`, `script-defer`,
    `target-blank`, `inline-handler`…); `imports` are the scripts and sheets it asks for."""
    try:
        p, o = _read(path, text)
    except Unreadable as e:
        return {"ok": False, "language": LANGUAGE, "line": e.line, "message": str(e)}
    except AssertionError as e:
        return {"ok": False, "language": LANGUAGE, "line": 1, "message": str(e) or "the page could not be read"}
    out: dict = {"ok": True, "language": LANGUAGE,
                 "imports": [{"module": r["url"], "line": r["line"]} for r in o["resources"]
                             if r["kind"] in ("script", "stylesheet")],
                 "calls": [], "attrs": [], "forms": list(p.features), "strings": []}
    for s in p.scripts:
        if "text" in s:
            ln, col, data = s["text"]
            u = js_reader.uses(path, _pad(data, ln, col), module=(s["type"] == "module"))
            if u.get("ok"):
                for k in ("imports", "calls", "attrs", "forms", "strings"):
                    out[k].extend(u.get(k, []))
    for s in p.styles:
        ln, col, data = s["text"]
        u = css_reader.uses(path, _pad(data, ln, col))
        if u.get("ok"):
            for k in ("imports", "calls", "attrs", "forms", "strings"):
                out[k].extend(u.get(k, []))
    for h in p.handlers:
        for name in h["calls"]:
            out["calls"].append({"name": name, "method": None, "arg0": None, "kind0": None, "line": h["line"],
                                 "in": f"on{h['event']}"})
    for k in ("calls", "attrs", "forms", "imports"):
        out[k].sort(key=lambda r: r.get("line", 0))
    out["strings"] = sorted(set(out["strings"]))
    return out


def parse(path: str, text: str) -> dict:
    """Whether the reader can read the page and its inline scripts and styles: `{ok: True}` or `{ok: False, line,
    message}`. This is the reader's structural reading, not a browser's parse (a browser repairs nearly anything)."""
    o = outline(path, text)
    return {"ok": True} if o.get("ok") else {"ok": False, "line": o.get("line", 1), "message": o.get("message", "")}
