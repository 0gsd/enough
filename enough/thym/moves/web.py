"""The web app's moves (0.9.3, lane H): a folder of HTML, JavaScript and CSS told as a fabulac, and entailed back.

They are reached by one dispatch line in each place of `code.py` (`_wb()`), as the fabulam's and the authored
fabulac's are, and they use `code.py`'s own helpers for everything a fabulac's build shares (ids, spans, the licence,
the catalog, the reading's parsing, the brief, `CSHORT.md`). What is the web app's own is here:

- `survey_branch`: a folder that holds pages, scripts or sheets and no Python is surveyed as a web app. The syntax
  engine's readers (`enough/html_reader.py`, `js_reader.py`, `css_reader.py`) give each file's outline; rules raise
  the items. Nothing is run, loaded or fetched.
- `definitions`, `elsewhere`, `not_read`, `reads`: what `derive t as code with f` needs to read one web file.
- `entail_code`: the cshort of a web app, one request per file, no packaging file.
- `parses`, `interfaces_present`, `files_present`: the cshort's checks, by the same readers.

What the survey raises, with no new kind, field or surface (MacroCOSM OES 18.4.7):

| found in the text | raised as |
|---|---|
| a file | `C:file` (what was not read is said in its summary) |
| a page, a script, a sheet | `C:component`, which `uses` the local files it loads or imports |
| a page | `C:interface`, surface `format`: its controls and forms are what a person works, `takes` one row each |
| a function, class or method another file or the page can reach | `C:interface`, surface `function`, `class`, `method` |
| an event listener, an inline handler, a form's sending | `C:behaviour`, its `when` and what rules can say of `does` |
| a request, a resource from another address, a library carried in the folder | `C:dependency`, scope `run-time` |
| the browser | `C:dependency/browser`, scope `standard` |
| a custom property on the root, a constant in capitals or exported, a query parameter read | `C:setting` |
| a key kept in the browser's storage | `C:structure` |
| the licence, the languages | `R:licence`, `R:means` |

A minified or vendored file (`*.min.js`, `vendor/`, `node_modules/`, a line past two thousand characters) is a
`C:file` and a `C:dependency` and is neither read nor rebuilt. A folder that holds Python too is Python's survey's:
its pages and sheets are files there (telling the two as parts under a head is later work).

Imports: `enough.thym` and `enough.macrocosm` only (the languages are reached through `ctx.engines["syntax"]`).
"""
from __future__ import annotations

import hashlib
import re
from typing import Any

from enough import macrocosm as mc
from enough.thym.folder import Folder, lines_in, path_key
from enough.thym.moves import MoveError, engine, item_kind, utc_day
from enough.thym.moves import code as _code
from enough.thym.values import Value, plain

#: The suffixes of a web app's files, and the language each is in (the registry's own, `enough/languages.py`; a move
#: may not import the registry, so the folder's test is written here as the fabulam's is in `proof.py`).
LANG = {"html": "html", "htm": "html", "js": "javascript", "mjs": "javascript", "cjs": "javascript", "css": "css"}
TITLE = {"html": "HTML", "javascript": "JavaScript", "css": "CSS"}
WHAT = {"html": "page", "javascript": "script", "css": "style sheet"}
USED_FOR = {"html": "the pages", "javascript": "the scripts", "css": "the look"}
#: The language a web app's fabulac names as its source: the first of these its folder holds.
LEADS = ("html", "javascript", "css")

VENDOR_DIRS = ("node_modules", "vendor", "vendors", "bower_components", "third_party", "third-party")
LONG_LINE = 2000
CARRIED = "a library the program carries, not read (minified or vendored)"
NO_PACKAGING = "a web app's files are served as they are: nothing is built or installed"
UNREAD_SHOWN = 6

_METHOD_WORDS = {"GET": "asks for", "POST": "sends to", "PUT": "sends to", "PATCH": "sends to", "DELETE": "asks to "
                 "delete"}


def language_of(path: str) -> str | None:
    name = path.rsplit("/", 1)[-1]
    return LANG.get(name.rsplit(".", 1)[1].lower()) if "." in name else None


def is_vendored(path: str, text: str) -> bool:
    """A file the program carries and did not write: by its folder, its name, or lines no person wrote."""
    parts = path.split("/")
    name = parts[-1].lower()
    if any(p in VENDOR_DIRS for p in parts[:-1]) or re.search(r"[.-]min\.(?:js|mjs|cjs|css)$|\.bundle\.js$", name):
        return True
    return any(len(ln) > LONG_LINE for ln in text.split("\n"))


def is_web_folder(v: Any) -> bool:
    """A folder told as a web app: it holds a page, a script or a sheet, and no Python."""
    if not isinstance(v, Value) or not isinstance(v.payload, Folder):
        return False
    texts = v.payload.texts()
    return any(language_of(e.path) for e in texts) and not any(e.suffix == "py" for e in texts)


def is_web(cat: dict) -> bool:
    """A fabulac whose source is a web app (its `source.language` is one of the web's three)."""
    src = cat.get("source") if isinstance(cat.get("source"), dict) else {}
    return str(src.get("language") or "") in TITLE


def is_web_fabula(x: Any) -> bool:
    if not isinstance(x, Value) or x.type != "fabula":
        return False
    from enough.thym.moves import fabula_doc
    cat = fabula_doc(x)[0]
    return is_web({k: plain(v) for k, v in cat.items() if k != "nodes"})


def reads(file_item: dict) -> bool:
    """Whether `derive t as code` reads this `C:file`: a page, a script or a sheet."""
    return str(file_item.get("language") or "") in TITLE


def not_read(file_item: dict) -> bool:
    """A web file the survey did not read and no model is asked about: a library the program carries."""
    return reads(file_item) and file_item.get("holds") == CARRIED


def title_of(cat: dict) -> str:
    src = cat.get("source") if isinstance(cat.get("source"), dict) else {}
    return TITLE.get(str(src.get("language") or ""), "")


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

def resolve(base: str, url: str, paths: set[str]) -> str | None:
    """The folder's file a relative address names, read from the file that writes it; None for an address outside
    the folder or one that names no file of it. A script's import may leave `.js` out."""
    u = re.split(r"[?#]", str(url or "").strip(), maxsplit=1)[0]
    if not u or re.match(r"^(?:[a-z][a-z0-9+.-]*:|//)", u, re.I):
        return None
    parts = [] if u.startswith("/") else base.split("/")[:-1]
    for seg in u.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(seg)
    p = "/".join(parts)
    for cand in (p, p + ".js", p + ".mjs", p + "/index.js", p + "/index.html"):
        if cand in paths:
            return cand
    return None


def _short(url: str, n: int = 80) -> str:
    return url if len(url) <= n else url[:n - 1] + "…"


def _dep_slug(text: str) -> str:
    s = re.sub(r"-{3,}", "--", _code.slug(re.sub(r"^[a-z][a-z0-9+.-]*://", "", text)))
    return s[:60].strip("-") or hashlib.sha256(text.encode("utf-8")).hexdigest()[:6]


# ---------------------------------------------------------------------------
# survey: the outline of a web app, rules only
# ---------------------------------------------------------------------------

def survey_branch(ctx: Any, repo: Value, mods: dict) -> Any:
    """`survey`'s web branch: a folder of pages, scripts and sheets; None for any other value."""
    return survey(ctx, repo) if is_web_folder(repo) else None


def _holds(lang: str, ol: dict) -> Any:
    if ol.get("ok") is False:
        return {"pending": f"it could not be read as {TITLE[lang]}: line {ol.get('line')}: {ol.get('message')}"}
    if lang == "html":
        n, m = len(ol.get("controls") or []), len(ol.get("forms") or [])
        title = f"the page {ol['title']!r}" if ol.get("title") else "a page"
        return f"{title}: {n} control{'' if n == 1 else 's'}, {m} form{'' if m == 1 else 's'}"
    if lang == "css":
        n, c = len(ol.get("rules") or []), len(ol.get("custom") or [])
        return f"{n} rule{'' if n == 1 else 's'}" + (f", {c} custom propert{'y' if c == 1 else 'ies'}" if c else "")
    names = [d["name"] for d in ol.get("defs") or [] if d.get("kind") != "method" and d.get("scope") != "closure"]
    names += [c["name"] for c in ol.get("constants") or [] if c["name"].isupper()]
    s = ", ".join(names)
    return (s if len(s) <= 300 else s[:299] + "…") if s else (ol.get("doc") or "no definitions")


def _unread_words(ol: dict) -> str:
    rows = ol.get("unread") or []
    if not rows:
        return ""
    said = [f"{u['what']} (line {u['line']}: {u['why']})" for u in rows[:UNREAD_SHOWN]]
    more = len(rows) - len(said)
    return " Not read: " + "; ".join(said) + (f"; and {more} more" if more > 0 else "") + "."


def _takes(params: list[dict]) -> list[dict]:
    out = []
    for p in params or []:
        row: dict = {"name": str(p.get("name"))}
        if p.get("kind") == "rest":
            row["type"] = "the rest of the arguments"
        elif p.get("kind") == "pattern":
            row["type"] = "a pattern, taken apart"
        if "default" in p:
            row["default"] = p["default"]
        row["required"] = "default" not in p and p.get("kind") != "rest"
        out.append(row)
    return out


def _control_name(c: dict) -> str:
    return str(c.get("id") or c.get("name") or c.get("text") or c.get("label") or c.get("href")
               or f"{c.get('tag')} (line {c.get('line')})")


def _control_words(c: dict) -> str:
    tag = c.get("tag")
    if tag == "input":
        return f"{c.get('type', 'text')} input"
    if tag == "button":
        return "button" if c.get("type", "button") == "button" else f"{c.get('type')} button"
    return {"a": "link", "select": "choice", "textarea": "text area", "summary": "summary", "dialog": "dialog"}.get(
        str(tag), str(tag))


def page_signature(path: str, ol: dict) -> str:
    """A page as one line: its title, each form with its fields (a required one starred) and what sends it, and the
    controls outside any form."""
    forms = []
    in_form: set[int] = set()
    for fm in ol.get("forms") or []:
        key = fm.get("id") or fm.get("name") or f"line {fm.get('line')}"
        mine = [c for c in ol.get("controls") or [] if c.get("form") == key and not c.get("in-template")]
        in_form |= {id(c) for c in mine}
        fields = [(_control_name(c) + ("*" if c.get("required") else "")) if c.get("tag") != "button"
                  else f"[{c.get('text') or _control_name(c)}]" for c in mine]
        where = f" -> {fm.get('method', 'get').upper()} {fm['action']}" if fm.get("action") else ""
        forms.append(f"form {'#' + fm['id'] if fm.get('id') else key}({', '.join(fields)}){where}")
    loose = []
    for c in ol.get("controls") or []:
        if id(c) in in_form or c.get("in-template"):
            continue
        if c.get("tag") == "a":
            loose.append(f"link {c.get('href')}")
        elif c.get("tag") == "button":
            loose.append(f"[{c.get('text') or _control_name(c)}]")
        else:
            loose.append(f"{_control_words(c)} {_control_name(c)}")
    head = f"page {path}" + (f" {ol['title']!r}" if ol.get("title") else "")
    body = "; ".join(forms + loose)
    sig = f"{head}: {body}" if body else head
    return sig if len(sig) <= 600 else sig[:599] + "…"


def _page_takes(ol: dict) -> list[dict]:
    out, seen = [], set()
    for c in ol.get("controls") or []:
        if c.get("in-template"):
            continue
        name = _control_name(c)
        if name in seen:
            continue
        seen.add(name)
        row: dict = {"name": name, "type": _control_words(c)}
        if c.get("tag") in ("input", "select", "textarea"):
            row["required"] = bool(c.get("required"))
        said = c.get("label") or c.get("text") or c.get("placeholder") or c.get("aria-label") or c.get("title")
        if said and said != name:
            row["means"] = str(said)
        out.append(row)
    return out[:80]


def _chosen_defs(ol: dict, wired: set[str], called: set[str]) -> list[tuple[dict, bool, str]]:
    """The definitions of a script that are interfaces, each with whether it is reachable from outside the file and
    why: an export, a name a classic script gives the page, a handler an event is wired to, a function an inline
    handler calls. A function inside a function is none."""
    module = bool(ol.get("module"))
    exported = {str(e.get("name")) for e in ol.get("exports") or []}
    exported |= {str(e.get("of")) for e in ol.get("exports") or [] if e.get("of")}
    out = []
    classes: dict[str, bool] = {}
    for d in ol.get("defs") or []:
        qual, kind, scope = str(d.get("qual")), d.get("kind"), d.get("scope")
        root = qual.split(".", 1)[0]
        private = str(d.get("name", "")).startswith(("_", "#")) or d.get("private")
        if kind == "method" or "." in qual:
            if root in classes and not private:
                out.append((d, classes[root], ""))
            elif d.get("member-of") and not private and (root in exported or (scope == "global" and (
                    not module or root not in {str(x.get("qual")) for x in ol.get("defs") or []}))):
                # a member of an object the file exports, or gives the page (a classic script's own, or one a
                # wrapper hands over with `window.Name = Name`)
                out.append((d, True, "" if root in exported else
                            f" A member of {root}, which every script of the page can reach."))
            continue
        if d.get("exported") or qual in exported:
            ok, why = True, ""
        elif not module and scope == "global" and not private:
            ok, why = True, " A classic script's name: every script of the page can call it."
        elif qual in wired:
            ok, why = False, " An event is wired to it."
        elif qual in called:
            ok, why = True, " A page's inline handler calls it."
        else:
            continue
        if kind == "class" or d.get("member-of") is None:
            classes[qual] = ok
        out.append((d, ok, why))
    return out


def _event_target(ev: dict) -> str:
    return str(ev.get("selects") or ev.get("on") or "the page")


class _Survey:
    """One survey: the outline being built, and what the files say of each other."""

    def __init__(self, f: Folder, outlines: dict[str, dict], carried: set[str]) -> None:
        self.f = f
        self.o = _code._Outline()
        self.outlines = outlines
        self.carried = carried
        self.paths = [e.path for e in f.entries]
        self.all = set(self.paths)
        slugs = _code._file_slugs(self.paths)
        self.fid = {p: f"C:file/{slugs[p]}" for p in self.paths}
        self.mod = {p: _code.module_name(p, set()) for p in outlines}
        self.cid = {p: f"C:component/{_code.name_slug(self.mod[p])}" for p in outlines
                    if isinstance(outlines[p], dict) and outlines[p].get("ok")}
        self.uses: dict[str, list[str]] = {p: [] for p in self.cid}
        self.exposes: dict[str, list[str]] = {p: [] for p in self.cid}
        self.iface: dict[tuple[str, str], str] = {}                        # (path, qual) -> interface id
        self.loads: dict[str, list[str]] = {}                             # page -> the local files it loads
        self.storage: dict[tuple[str, str], dict] = {}

    # ---- files

    def files(self) -> None:
        for e in self.f.entries:
            it = _code._file_item(self.f, e, self.fid[e.path], None)
            lang = None if e.binary else language_of(e.path)
            if lang:
                it["language"] = lang
                ol = self.outlines.get(e.path)
                if e.path in self.carried:
                    it["holds"] = CARRIED
                    it["summary"] = f"{e.path}: {CARRIED}."
                elif isinstance(ol, dict):
                    it["holds"] = holds = _holds(lang, ol)
                    doc = ol.get("doc") if ol.get("ok") else None
                    said = doc or (holds if isinstance(holds, str) else f"a {WHAT[lang]} that could not be read")
                    it["summary"] = f"{e.path}: {said}".rstrip(".") + "." + (_unread_words(ol) if ol.get("ok") else "")
            self.o.add(it)

    # ---- components

    def components(self) -> None:
        for p, cid in self.cid.items():
            ol, lang = self.outlines[p], language_of(p) or ""
            doc = ol.get("doc")
            it = {"id": cid, "type": "component", "name": self.mod[p],
                  "summary": f"The {WHAT[lang]} {p}" + (f": {doc}" if doc else "."), "stance": "observed",
                  "files": [self.fid[p]],
                  "does": {"pending": f"what is {self.mod[p]} responsible for? ({_code.NOT_READ})"}}
            if ol.get("lines"):
                it["span"] = _code.span(p, 1, int(ol["lines"]))
            it["provenance"] = _code.prov([p])
            self.o.add(it)
            self.o.items[self.fid[p]]["component"] = cid

    def use(self, p: str, target: str) -> None:
        if target not in self.uses[p]:
            self.uses[p].append(target)

    def local(self, p: str, url: str) -> str | None:
        return resolve(p, url, self.all)

    # ---- what each file loads from the folder

    def links(self) -> None:
        for p in self.cid:
            ol, lang = self.outlines[p], language_of(p)
            wanted: list[str] = []
            if lang == "html":
                wanted = [r["url"] for r in ol.get("resources") or [] if r.get("kind") in ("script", "stylesheet")]
            wanted += [str(i.get("module") or i.get("url") or "") for i in ol.get("imports") or []]
            got = []
            for url in wanted:
                t = self.local(p, url)
                if t and t != p and t not in got:
                    got.append(t)
            self.loads[p] = got
            for t in got:
                if t in self.cid:
                    self.use(p, self.cid[t])

    # ---- interfaces

    def interfaces(self) -> None:
        # what the pages' inline handlers call, in the scripts each page loads
        called: dict[str, set[str]] = {p: set() for p in self.cid}
        for p in self.cid:
            if language_of(p) != "html":
                continue
            names = {n for h in self.outlines[p].get("handlers") or [] for n in h.get("calls") or []}
            for t in [p] + self.loads.get(p, []):
                if t in called:
                    called[t] |= {n.split(".", 1)[0] for n in names} | names
        for p in self.cid:
            ol, lang = self.outlines[p], language_of(p)
            if lang == "html":
                self.page(p, ol)
            if lang in ("html", "javascript"):
                wired = {str(ev.get("handler")) for ev in ol.get("events") or []}
                for d, exported, why in _chosen_defs(ol, wired, called[p]):
                    self.definition(p, d, exported, why)

    def page(self, p: str, ol: dict) -> None:
        mod = self.mod[p]
        iid = f"C:interface/{_code.name_slug(mod)}"
        title = f", titled {ol['title']!r}" if ol.get("title") else ""
        it: dict = {"id": iid, "type": "interface", "name": p,
                    "summary": f"The page {p}{title}: what a person sees and can work in a browser.",
                    "stance": "observed", "surface": "format", "signature": page_signature(p, ol),
                    "defined-in": self.fid[p]}
        takes = _page_takes(ol)
        if takes:
            it["takes"] = takes
        it["exported"] = True
        it["span"] = _code.span(p, 1, int(ol.get("lines") or 1))
        it["provenance"] = _code.prov([p])
        self.o.add(it)
        self.exposes[p].append(it["id"])
        self.iface[(p, "")] = it["id"]

    def definition(self, p: str, d: dict, exported: bool, why: str) -> None:
        mod, qual, kind = self.mod[p], str(d.get("qual")), d.get("kind")
        surface = {"function": "function", "class": "class", "method": "method"}.get(str(kind), "function")
        notes = "".join(f" It is {k}." for k in ("async",) if d.get(k)) + (" A generator." if d.get("generator")
                                                                             else "") + why
        it: dict = {"id": f"C:interface/{_code.name_slug(f'{mod}.{qual}')}", "type": "interface", "name": qual,
                    "summary": (d.get("doc") or f"The {surface} {qual} of {mod}.") + notes, "stance": "observed",
                    "surface": surface, "signature": str(d.get("signature")), "defined-in": self.fid[p]}
        if kind != "class":
            takes = _takes(d.get("params") or [])
            if takes:
                it["takes"] = takes
        it["exported"] = exported
        it["span"] = _code.span(p, d["line"], d.get("end"))
        it["provenance"] = _code.prov([_code.loc(p, d.get("line"), d.get("end"))])
        self.o.add(it)
        self.exposes[p].append(it["id"])
        self.iface[(p, qual)] = it["id"]

    # ---- behaviours: what rules can say of an event

    def handler_owner(self, p: str, name: str) -> str | None:
        """The interface an event's handler is, in this file or in a script the same page loads."""
        for t in [p] + self.loads.get(p, []):
            if (t, name) in self.iface:
                return self.iface[(t, name)]
        return None

    def behaviours(self) -> None:
        for p, cid in self.cid.items():
            ol, mod = self.outlines[p], self.mod[p]
            for ev in ol.get("events") or []:
                if not ev.get("event"):
                    continue
                target, handler = _event_target(ev), str(ev.get("handler") or "")
                owner = self.handler_owner(p, handler)
                if owner:
                    does = f"Calls {handler}."
                elif ev.get("handler-lines"):
                    a, b = ev["handler-lines"]
                    does = f"Runs the function written in place at line{'' if a == b else 's'} " + (
                        f"{a}" if a == b else f"{a} to {b}") + "."
                else:
                    does = f"Calls {handler}, which this file does not define." if handler else \
                        "Runs a handler the text does not name."
                self.o.add({
                    "id": f"C:behaviour/{_code.name_slug(mod)}.on-{_code.slug(str(ev['event']))}-"
                          f"{_code.slug(target)[:40].strip('-') or 'page'}",
                    "type": "behaviour", "name": f"On {ev['event']} of {target}",
                    "summary": f"{mod} listens for {ev['event']} on {target}.", "stance": "observed",
                    "of": [owner or cid], "when": f"{ev['event']} on {target}", "does": does,
                    "span": _code.span(p, ev["line"]), "provenance": _code.prov([_code.loc(p, ev["line"])])})
            for h in ol.get("handlers") or []:
                target = f"#{h['id']}" if h.get("id") else f"the {h.get('tag')} on line {h.get('line')}"
                owners = [x for x in (self.handler_owner(p, n) for n in h.get("calls") or []) if x]
                self.o.add({
                    "id": f"C:behaviour/{_code.name_slug(mod)}.on-{_code.slug(str(h['event']))}-"
                          f"{_code.slug(target)[:40].strip('-') or 'page'}",
                    "type": "behaviour", "name": f"On {h['event']} of {target}",
                    "summary": f"{p} handles {h['event']} on {target} in the element's own attribute.",
                    "stance": "observed", "of": owners or [cid], "when": f"{h['event']} on {target}",
                    "does": f"Runs: {h.get('code')}",
                    "span": _code.span(p, h["line"]), "provenance": _code.prov([_code.loc(p, h["line"])])})
            for fm in ol.get("forms") or []:
                name = f"#{fm['id']}" if fm.get("id") else (fm.get("name") or f"the form on line {fm.get('line')}")
                fields = [x for x in fm.get("fields") or [] if not str(x).startswith("button (")]
                to = fm.get("action") or "the page's own address"
                self.o.add({
                    "id": f"C:behaviour/{_code.name_slug(mod)}.sends-{_code.slug(str(name))[:40].strip('-')}",
                    "type": "behaviour", "name": f"Sending the form {name}",
                    "summary": f"What the browser does when the form {name} of {p} is sent, as its tag says.",
                    "stance": "observed", "of": [self.iface.get((p, ""), cid)],
                    "when": f"the form {name} is sent",
                    "does": f"Unless a script stops it, the browser sends the form's fields"
                            + (f" ({', '.join(str(x) for x in fields)})" if fields else "")
                            + f" by {str(fm.get('method') or 'get').upper()} to {to}"
                            + (", checking nothing first (novalidate)." if fm.get("novalidate") else
                               ", after checking the required ones."),
                    "span": _code.span(p, fm["line"], fm.get("end")),
                    "provenance": _code.prov([_code.loc(p, fm["line"], fm.get("end"))])})

    # ---- dependencies

    def dependency(self, key: str, p: str, line: int, **fields: Any) -> None:
        did = f"C:dependency/{key}"
        cid = self.cid.get(p)
        if did in self.o.items:
            it = self.o.items[did]
            if cid and cid not in it.setdefault("used-by", []):
                it["used-by"].append(cid)
            src = _code.loc(p, line)
            if src not in it["provenance"]["sources"]:
                it["provenance"]["sources"].append(src)
        else:
            it = {"id": did, "type": "dependency", **fields, "stance": "observed", "scope": "run-time"}
            if cid:
                it["used-by"] = [cid]
            it["span"] = _code.span(p, line)
            it["provenance"] = _code.prov([_code.loc(p, line)])
            self.o.add(it)
        if cid:
            self.use(p, did)

    def dependencies(self) -> None:
        read = sorted(self.cid)
        if read:
            langs = sorted({TITLE[language_of(p) or "html"] for p in read}, key=list(TITLE.values()).index)
            self.o.add({"id": "C:dependency/browser", "type": "dependency", "name": "A web browser",
                        "summary": "The program runs in a web browser, which reads its " + _and(langs) + ".",
                        "stance": "observed", "package": "browser",
                        "version": {"pending": "which browsers is it meant to run in?"}, "scope": "standard",
                        "needed-for": "everything", "used-by": [self.cid[p] for p in read],
                        "provenance": _code.prov(read[:6])})
            for p in read:
                self.use(p, "C:dependency/browser")
        for p in self.cid:
            ol, lang = self.outlines[p], language_of(p)
            # what a page or a sheet asks other addresses for; a library carried in the folder
            rows = list(ol.get("resources") or []) if lang == "html" else []
            rows += [{"kind": "stylesheet", **i} for i in ol.get("imports") or [] if "url" in i]
            rows += [{"kind": "resource", **u} for u in (ol.get("urls") or []) + (
                (ol.get("style") or {}).get("urls") or [])]
            for r in rows:
                url = str(r.get("url") or "")
                if not url or url == "data:":
                    continue
                t = self.local(p, url)
                if t is not None:
                    if t in self.carried:
                        name = t.rsplit("/", 1)[-1]
                        self.dependency(_dep_slug(name), p, int(r.get("line") or 1), name=name, package=name,
                                        address=t, summary=f"{name}, a library the folder carries at {t}: it is "
                                        "neither read nor rebuilt.", **{"needed-for": f"a {r.get('kind')} of {p}"})
                    continue
                if r.get("local") is not False:
                    continue                                               # a local address that names no file here
                self.dependency(_dep_slug(url), p, int(r.get("line") or 1), name=_short(url),
                                package=re.split(r"[?#]", url)[0].rstrip("/").rsplit("/", 1)[-1] or url,
                                address=url, summary=f"{p} loads {_short(url)} from another address, as a "
                                f"{r.get('kind')}" + (f", with the integrity value {r['integrity']}"
                                                      if r.get("integrity") else "") + ".",
                                **{"needed-for": f"a {r.get('kind')} of {p}"})
            # what a script asks for when it runs
            for q in ol.get("requests") or []:
                url = q.get("url")
                if not url:
                    continue
                method = str(q.get("method") or "GET").upper()
                self.dependency(_dep_slug(f"{method}-{url}"), p, int(q.get("line") or 1), name=f"{method} {_short(url)}",
                                package=str(url), address=str(url),
                                summary=f"{self.mod[p]} {_METHOD_WORDS.get(method, 'asks')} {_short(url)} when it "
                                        f"runs ({q.get('via')}, {method})" + (
                                            "; part of the address is filled in when it runs." if q.get("template")
                                            else "."),
                                **{"needed-for": f"a request ({q.get('via')}, {method})"})
            for fm in ol.get("forms") or []:
                if fm.get("action"):
                    method = str(fm.get("method") or "get").upper()
                    self.dependency(_dep_slug(f"{method}-{fm['action']}"), p, int(fm.get("line") or 1),
                                    name=f"{method} {_short(fm['action'])}", package=str(fm["action"]),
                                    address=str(fm["action"]),
                                    summary=f"{p} sends a form to {_short(fm['action'])} by {method}.",
                                    **{"needed-for": f"a form of {p}"})
            # a bare module name: something outside the folder answers for it
            for i in ol.get("imports") or []:
                m = str(i.get("module") or "")
                if m and not m.startswith((".", "/")) and not re.match(r"^[a-z][a-z0-9+.-]*:", m, re.I) \
                        and self.local(p, m) is None and lang != "css":
                    self.dependency(_dep_slug(m), p, int(i.get("line") or 1), name=m, package=m,
                                    summary=f"{self.mod[p]} imports {m} by a bare name: an import map or a build "
                                            "tool says where it is.", **{"needed-for": f"an import of {p}"})
                elif re.match(r"^(?:[a-z][a-z0-9+.-]*:|//)", m, re.I):
                    self.dependency(_dep_slug(m), p, int(i.get("line") or 1), name=_short(m),
                                    package=re.split(r"[?#]", m)[0].rstrip("/").rsplit("/", 1)[-1] or m, address=m,
                                    summary=f"{self.mod[p]} imports {_short(m)} from another address.",
                                    **{"needed-for": f"an import of {p}"})

    # ---- settings and structures

    def settings(self) -> None:
        for p in self.cid:
            ol, lang, mod = self.outlines[p], language_of(p), self.mod[p]
            custom = (ol.get("custom") or []) if lang == "css" else ((ol.get("style") or {}).get("custom") or [])
            made: dict[str, dict] = {}
            for c in custom:
                sel = str(c.get("selector") or "")
                if not re.fullmatch(r"(?::root|html|body|\*)(?:\s*,\s*(?::root|html|body|\*))*", sel):
                    continue
                name = str(c["name"])
                under = f" under {c['in']}" if c.get("in") else ""
                if name in made:
                    made[name]["summary"] = made[name]["summary"].rstrip(".") + f"; to {c['value']}{under}."
                    continue
                it = {"id": f"C:setting/{_code.name_slug(f'{mod}.{name}')}", "type": "setting", "name": name,
                      "summary": f"The custom property {name} of {mod}, set to {c['value']} on {sel}{under}.",
                      "stance": "observed", "key": name, "set-in": "constant", "default": c["value"],
                      "span": _code.span(p, c["line"]), "provenance": _code.prov([_code.loc(p, c["line"])])}
                made[name] = self.o.add(it)
            for c in ol.get("constants") or []:
                name = str(c["name"])
                if c.get("scope") == "closure" or not c.get("literal") or not (
                        re.fullmatch(r"[A-Z][A-Z0-9_]*", name) or c.get("exported")):
                    continue
                self.o.add({"id": f"C:setting/{_code.name_slug(f'{mod}.{name}')}", "type": "setting", "name": name,
                            "summary": f"The constant {name} of {mod}, set to {c['value']}." + (
                                " It is exported." if c.get("exported") else ""),
                            "stance": "observed", "key": name, "set-in": "constant", "default": c["value"],
                            "span": _code.span(p, c["line"]), "provenance": _code.prov([_code.loc(p, c["line"])])})
            seen: set[str] = set()
            for q in ol.get("params") or []:
                name = str(q.get("name") or "")
                if not name or name in seen:
                    continue
                seen.add(name)
                it = {"id": f"C:setting/{_code.name_slug(mod)}.query.{_code.slug(name)}", "type": "setting",
                      "name": name, "summary": f"The query parameter {name} of the page's address, read by {mod}.",
                      "stance": "observed", "key": name, "set-in": "option",
                      "span": _code.span(p, q["line"]), "provenance": _code.prov([_code.loc(p, q["line"])])}
                owner = self.iface.get((p, str(q.get("in") or "")))
                if owner:
                    it["read-by"] = [owner]
                self.o.add(it)
            for s in ol.get("storage") or []:
                key = s.get("key")
                if not key:
                    continue
                k = (str(s.get("store")), str(key))
                if k in self.storage:
                    it = self.storage[k]
                    src = _code.loc(p, s["line"])
                    if src not in it["provenance"]["sources"]:
                        it["provenance"]["sources"].append(src)
                    if mod not in it["summary"]:
                        it["summary"] = it["summary"].rstrip(".") + f"; {mod} uses it too."
                    continue
                self.storage[k] = self.o.add({
                    "id": f"C:structure/{_code.name_slug(mod)}.{_code.slug(k[0])}.{_code.slug(k[1])}",
                    "type": "structure", "name": f"{k[0]}: {k[1]}",
                    "summary": f"What {mod} keeps in the browser's {k[0]} under the key {k[1]!r}.",
                    "stance": "observed", "defined-in": self.fid[p],
                    "shape": f"a value kept in the browser's {k[0]} under the key {k[1]!r}",
                    "span": _code.span(p, s["line"]), "provenance": _code.prov([_code.loc(p, s["line"])])})

    def means(self) -> None:
        for lang in LEADS:
            files = sorted(p for p in self.cid if language_of(p) == lang)
            if files:
                self.o.add({"id": f"R:means/{lang}", "type": "means", "name": TITLE[lang],
                            "summary": f"The program's {WHAT[lang]}s are written in {TITLE[lang]}.",
                            "stance": "observed", "what": TITLE[lang], "used-for": USED_FOR[lang],
                            "provenance": _code.prov(files[:3])})

    def finish(self) -> None:
        for p, cid in self.cid.items():
            if self.uses[p]:
                self.o.items[cid]["uses"] = self.uses[p]
            if self.exposes[p]:
                self.o.items[cid]["exposes"] = self.exposes[p]


def _and(words: list[str]) -> str:
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def survey(ctx: Any, repo: Value) -> Value:
    """A folder of pages, scripts and sheets read by its text into a fabulac outline, nothing run, loaded or
    fetched (the table in the module's account)."""
    f = _code._folder_of(repo, "survey")
    web = [e for e in f.texts() if language_of(e.path)]
    carried = {e.path for e in web if is_vendored(e.path, f.text(e.path))}
    read = [e for e in web if e.path not in carried]
    if not read:
        raise MoveError("every page, script and sheet here is a library the folder carries: there is nothing of the "
                        "program's own to read")
    if len(read) > _code.BAND_FILES:
        raise MoveError("more than sixty pages, scripts and sheets: past what this build reads")
    if sum(lines_in(f.text(e.path)) for e in read) > _code.BAND_LINES:
        raise MoveError("more than six thousand lines of HTML, JavaScript and CSS: past what this build reads")
    syn, rp = engine(ctx, "syntax"), engine(ctx, "repo")
    counts = rp.tree(repo)
    if counts.get("tree") != f.tree:
        raise MoveError(f"{f.path} changed while it was surveyed: its tree is now {str(counts.get('tree'))[:12]}…")
    outlines = {e.path: syn.outline(e.path, f.text(e.path)) for e in read}
    s = _Survey(f, outlines, carried)
    s.files()
    s.components()
    s.links()
    s.interfaces()
    s.behaviours()
    s.dependencies()
    s.settings()
    licence = _code._survey_licence(s.o, f, {})
    s.means()
    s.finish()
    held = {language_of(e.path) for e in read}
    src: dict = {"path": f"{f.name}/", "kind": "folder", "language": next(x for x in LEADS if x in held),
                 "files": counts["files"], "bytes": counts["bytes"], "skipped": counts["skipped"], "tree": f.tree}
    if f.commit:
        src["commit"] = f.commit
    if f.origin:
        src["origin"] = f.origin
    src["licence"] = licence
    at = _code.stamp_at(ctx)
    run = {"program": _code._program(ctx), "run": getattr(ctx, "run", None), "at": at}
    cat = {"oes": "fabula/1", "macrocosm": mc.MACROCOSM_VERSION, "flavour": "fabulac",
           "id": f"fabula/{_code.slug(f.name)}", "name": f.name, "source": src,
           "derived": {"at": at, "by": "person", **({"program": run["program"]} if run["program"] else {}),
                       **({"run": run["run"]} if run["run"] else {}), "mode": "rules", "completeness": "outline",
                       "chunks": 0, "runs": [{k: v for k, v in run.items() if v}]},
           "atem": {k: {"pending": f"{_code.NOT_FOLDED}: what is its {k}?"} for k in ("line", "focus", "push", "pull")},
           "nodes": [_code._prov_last(it) for it in s.o.items.values()]}
    return Value("fabula", cat)


# ---------------------------------------------------------------------------
# derive t as code with f: what one web file's reading is shown
# ---------------------------------------------------------------------------

def definitions(ol: Any) -> str:
    """What the reader found in one web file, for the model that reads it: every function, class and method with its
    lines (private ones and those inside a wrapper too), then the events wired, the requests made, the keys kept and
    the query parameters read; for a page its controls, forms and what it loads; for a sheet its rules' selectors.
    Last, what the reader could not read."""
    if not isinstance(ol, dict) or not ol.get("ok"):
        return "(the file could not be read by its reader)"
    rows = [f"{d['line']}-{d.get('end', d['line'])} {d.get('qual')}: {d.get('signature')}" for d in ol.get("defs") or []]
    for c in ol.get("controls") or []:
        said = c.get("label") or c.get("text") or ""
        rows.append(f"{c['line']} control {_control_name(c)}: {_control_words(c)}" + (f" ({said})" if said else "")
                    + (f", in the form {c['form']}" if c.get("form") else ""))
    for fm in ol.get("forms") or []:
        rows.append(f"{fm['line']}-{fm.get('end', fm['line'])} form {fm.get('id') or fm.get('name') or ''}: "
                    f"{str(fm.get('method')).upper()} {fm.get('action') or '(the page itself)'}")
    for r in ol.get("resources") or []:
        rows.append(f"{r['line']} loads {r.get('kind')} {r.get('url')}")
    for h in ol.get("handlers") or []:
        rows.append(f"{h['line']} on{h['event']} of {h.get('id') or h.get('tag')}: {h.get('code')}")
    for ev in ol.get("events") or []:
        rows.append(f"{ev['line']} event {ev.get('event')} on {_event_target(ev)} -> {ev.get('handler')}")
    for q in ol.get("requests") or []:
        rows.append(f"{q['line']} request {q.get('method')} {q.get('url') or '(built when it runs)'} by {q.get('via')}")
    for s in ol.get("storage") or []:
        rows.append(f"{s['line']} {s.get('store')}.{s.get('op')} {s.get('key') or '(key built when it runs)'}")
    for q in ol.get("params") or []:
        rows.append(f"{q['line']} query parameter {q.get('name')}")
    for r in (ol.get("rules") or [])[:200]:
        rows.append(f"{r['line']}-{r.get('end', r['line'])} rule {r.get('selector')}" + (
            f" (in {r['in']})" if r.get("in") else ""))
    for a in ol.get("at") or []:
        rows.append(f"{a['line']}-{a.get('end', a['line'])} @{a.get('rule')} {a.get('prelude')}".rstrip())
    for u in ol.get("unread") or []:
        rows.append(f"{u['line']} NOT READ by the reader: {u['what']} ({u['why']})")

    def first(row: str) -> int:
        m = re.match(r"\d+", row)
        return int(m.group(0)) if m else 0
    return "\n".join(sorted(rows, key=first)) or "(none)"


def elsewhere(items: list[dict], path: str) -> list[dict]:
    """What a web file reaches in the other files, by what loads what: the interfaces and constants of the files its
    component uses; the page that loads it (its controls and forms are that page's interface), and the interfaces of
    the other scripts that page loads. `[{id, signature | default, in}]`."""
    by = _code._by_id(items)
    files = _code._file_items(items)
    fid = (files.get(path) or {}).get("id")
    comps = [c for c in items if item_kind(c) == "component"]
    mine = [c for c in comps if fid in (c.get("files") or [])]
    my_ids = {c["id"] for c in mine}
    used = [u for c in mine for u in c.get("uses") or [] if u.startswith("C:component/")]
    users = [c for c in comps if my_ids & set(c.get("uses") or [])]
    siblings = [u for c in users for u in c.get("uses") or [] if u.startswith("C:component/") and u not in my_ids]
    want_files: list[str] = []
    for cid in used + [c["id"] for c in users] + siblings:
        for x in (by.get(cid) or {}).get("files") or []:
            if x != fid and x not in want_files:
                want_files.append(x)
    out: list[dict] = []
    for x in want_files:
        p = (by.get(x) or {}).get("path")
        for it in items:
            k = item_kind(it)
            if k == "interface" and it.get("defined-in") == x:
                out.append({"id": it["id"], "signature": it.get("signature"), "in": p})
            elif k == "setting" and it.get("set-in") == "constant" and isinstance(it.get("span"), dict) \
                    and it["span"].get("file") == p:
                out.append({"id": it["id"], "default": it.get("default"), "in": p})
    return out[:80]


def unread_reading(cat: dict, items: list[dict], path: str) -> Value:
    """The reading of a file no model is asked about (a library the program carries): the outline's own item for
    the file, and nothing beyond."""
    local = [plain(it) for it in _code.local_outline(items, path)][:1]
    return Value("fabula", _code.reading_value(cat, items, path, local), origin={"reading": {"path": path}})


# ---------------------------------------------------------------------------
# entail f as code: the cshort of a web app
# ---------------------------------------------------------------------------

def rebuilt(items: list[dict]) -> tuple[list[dict], list[dict]]:
    """(the `C:file`s a web app's cshort rebuilds, the rest): every page, script and sheet the survey read, and the
    README. A library the folder carries is not rebuilt (`CSHORT.md` names it)."""
    files = [it for it in items if item_kind(it) == "file"]
    want = [it for it in files if (reads(it) and not not_read(it) and not _code.is_test(str(it.get("path"))))
            or _code.is_readme(str(it.get("path")))]
    rest = [it for it in files if it not in want]
    return sorted(want, key=lambda it: path_key(str(it["path"]))), rest


def entail_code(ctx: Any, fab: Value, **mods: Any) -> Value:
    """`entail f as code` for a web app: one request per file it rebuilds, the files assembled into a folder with
    `CSHORT.md`; no packaging file. Called again with what failed, it asks again only for the files the failures
    name."""
    cat, items = _code._fabula(fab, "entail … as code takes a fabulac")
    want, rest = rebuilt(items)
    if not [x for x in want if reads(x)]:
        raise MoveError("the fabulac names no page, script or sheet to rebuild")
    paths = [str(x["path"]) for x in want]
    prev = getattr(ctx, "previous", None)
    texts: dict[str, str] = {}
    meta: dict = {}
    if isinstance(prev, Value) and isinstance(prev.payload, Folder):
        texts = {p: prev.payload.text(p) for p in paths if prev.payload.entry(p) is not None}
        meta = dict((prev.origin or {}).get("cshort") or {})
    redo = _code._failed_paths(getattr(ctx, "failed", None) or [], paths) if texts else set(paths)
    if texts and not redo:
        redo = set(paths)
    name = str(cat.get("name") or "the program")
    language = str((cat.get("source") or {}).get("language") or "")
    for it in want:
        p = str(it["path"])
        if p not in redo and p in texts:
            continue
        brief = _code.file_brief(items, it)
        if not _code.is_readme(p):
            have = {r.get("id") for r in brief.get("elsewhere") or []}
            brief["elsewhere"] = list(brief.get("elsewhere") or []) + [r for r in elsewhere(items, p)
                                                                       if r["id"] not in have]
        inputs = {"fabulac": Value("string", "readme" if _code.is_readme(p) else "code"), "path": Value("string", p),
                  "name": Value("string", name), "brief": Value("string", _code._yaml(plain(brief))),
                  "atem": Value("string", _code._yaml(plain(cat.get("atem") or {}))),
                  "language": Value("string", language)}
        if _code.is_readme(p):
            inputs["commands"] = Value("string", "no")
        cand = ctx.ask({"schema": {"format": "markdown", "says": f"the whole of {p}, nothing else"}}, inputs)
        out = cand.get("output") if isinstance(cand, dict) else None
        texts[p] = _code._file_text(out)
        eng = str(cand.get("engine") or "") if isinstance(cand, dict) else ""
        if eng.startswith("model:") and eng[6:] not in ("", "unknown"):
            meta.setdefault("model", eng[6:])
        for k in ("route", "provider"):
            if isinstance(cand, dict) and cand.get(k):
                meta.setdefault(k, cand[k])
    syn = engine(ctx, "syntax")
    syntax = {}
    for p in paths:
        if language_of(p):
            syntax[p] = {"sha256": hashlib.sha256(texts[p].encode("utf-8")).hexdigest(),
                         "outline": syn.outline(p, texts[p])}
    rows = [(str(x["path"]), x["id"]) for x in want]
    texts["CSHORT.md"] = _code.cshort_md(ctx, cat, fab, rows, texts, rest, meta, no_packaging=NO_PACKAGING,
                                         language=title_of(cat))
    folder = _code.folder_of_texts(f"{_code.fabulac_file(cat, fab).rsplit('.fabulac.cosm', 1)[0]}.cshort/", texts)
    return Value("folder", folder, origin={"cshort": {**meta, "syntax": syntax, "day": utc_day(ctx)}})


# ---------------------------------------------------------------------------
# The cshort's checks, for a web app
# ---------------------------------------------------------------------------

def parses(f: Folder, output: Value, ctx: Any) -> tuple[bool, str]:
    """`parses` for a web app's cshort: every page, script and sheet is read by its language's reader without a
    fault. This is the reader's reading of the text's structure, not a browser's parse, and it runs nothing."""
    bad = []
    for e in f.entries:
        lang = language_of(e.path)
        if not lang:
            continue
        ol = _code._syntax_of(output, ctx, e.path, f.text(e.path))
        if ol.get("ok") is None:
            return False, f"{e.path} could not be read: {ol.get('why')}"
        if not ol.get("ok"):
            bad.append(f"{e.path}: line {ol.get('line')}: {ol.get('message')}")
    if bad:
        return False, "; ".join(bad[:5])
    return True, ""


def _def_present(it: dict, ol: dict) -> str | None:
    qual, want = str(it.get("name")), it.get("surface")
    d = next((x for x in ol.get("defs") or [] if x.get("qual") == qual), None)
    if d is None:
        return f"{qual} ({it['id']}) is not defined"
    if d.get("kind") != want:
        return f"{qual} is a {d.get('kind')}, and the fabulac says {want}"
    if want == "class":
        return None
    have = [str(p.get("name")) for p in d.get("params") or []]
    need = [str(t.get("name")) for t in it.get("takes") or [] if isinstance(t, dict) and t.get("name")]
    if have != need:
        return f"{qual} takes ({', '.join(have)}), and the fabulac says ({', '.join(need)})"
    return None


def _page_present(it: dict, ol: dict) -> str | None:
    """A page's interface is there when every control the fabulac names is on the rebuilt page, by the same name."""
    have = {_control_name(c) for c in ol.get("controls") or []}
    have |= {str(c.get(k)) for c in ol.get("controls") or [] for k in ("id", "name", "text", "href") if c.get(k)}
    missing = [str(t.get("name")) for t in it.get("takes") or [] if isinstance(t, dict) and t.get("name")
               and str(t["name"]) not in have]
    if missing:
        return f"the page has no control {', '.join(missing[:6])}" + (f" (and {len(missing) - 6} more)"
                                                                     if len(missing) > 6 else "")
    return None


def interfaces_present(f: Folder, items: list[dict], output: Value, ctx: Any) -> tuple[bool, str]:
    """`interfaces-present` for a web app's cshort: every function, class and method of the fabulac is defined in the
    file it is defined in, with the same name, kind and parameter names in order; every control a page's interface
    names is on the rebuilt page. Read from the readers' outlines."""
    by = _code._by_id(items)
    problems = []
    for it in items:
        if item_kind(it) != "interface":
            continue
        fi = by.get(str(it.get("defined-in"))) or {}
        path = str(fi.get("path") or "")
        if not path or not reads(fi) or not_read(fi) or _code.is_test(path):
            continue
        if f.entry(path) is None:
            problems.append(f"{path}: the file is missing, so {it['id']} is not there")
            continue
        ol = _code._syntax_of(output, ctx, path, f.text(path))
        if not ol.get("ok"):
            problems.append(f"{path}: it could not be read, so {it['id']} cannot be found")
            continue
        surface = it.get("surface")
        why = _page_present(it, ol) if surface == "format" else _def_present(it, ol) if surface in (
            "function", "method", "class") else None
        if why:
            problems.append(f"{path}: {why}")
    if problems:
        return False, "; ".join(problems[:6]) + (f" (and {len(problems) - 6} more)" if len(problems) > 6 else "")
    return True, ""


def files_present(f: Folder, items: list[dict]) -> tuple[bool, str]:
    """`files-present` for a web app's cshort: every file it is required to rebuild, at its path, with `CSHORT.md`,
    whose digests are the files'."""
    want = [str(x["path"]) for x in rebuilt(items)[0]]
    missing = [p for p in want if f.entry(p) is None]
    if missing:
        return False, f"{', '.join(missing)} {'is' if len(missing) == 1 else 'are'} missing"
    if f.entry("CSHORT.md") is None:
        return False, "CSHORT.md is missing"
    listed = re.findall(r"^\| (.+?) \| .+? \| ([0-9a-f]{64}) \|$", f.text("CSHORT.md"), re.M)
    for p, sha in listed:
        e = f.entry(p)
        if e is None:
            return False, f"CSHORT.md lists {p}, which is not there"
        if e.sha256 != sha:
            return False, f"CSHORT.md lists {p} with another sha256 than the file's"
    if {p for p, _ in listed} != set(want):
        return False, "CSHORT.md does not list exactly the files rebuilt"
    return True, ""


__all__ = ["CARRIED", "LANG", "LEADS", "TITLE", "definitions", "elsewhere", "entail_code", "files_present",
           "interfaces_present", "is_vendored", "is_web", "is_web_fabula", "is_web_folder", "language_of", "not_read",
           "page_signature", "parses", "reads", "rebuilt", "resolve", "survey", "survey_branch", "title_of",
           "unread_reading"]
