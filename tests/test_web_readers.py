"""The readers of HTML, JavaScript and CSS (0.9.3, lane H): `enough/html_reader.py`, `enough/js_reader.py`,
`enough/css_reader.py`, and the first entries of their ground catalogues.

Each reader reads text with the standard library and builds, loads and runs nothing. What these tests hold hardest is
the rule the readers were written to: what a reader could not read is said (`unread`, or `ok: False` with a line),
never guessed.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from enough import css_reader as CSS
from enough import html_reader as HTML
from enough import js_reader as JS
from enough import languages as L
from enough import repo_engine as RE
from enough.thym.moves import transconceive as TR

REPO = Path(__file__).resolve().parents[1]
PAGE = REPO / "tests" / "fixtures" / "thym" / "inputs" / "tiny-page"
LIBRARY_JSON = REPO / "tests" / "fixtures" / "languages" / "library.json"
ECMA = Path("/Users/m3u/METMcloud/cosmoes-site/library/ecmascript/ecma-262/17.0")


def unread(o: dict) -> str:
    return " | ".join(f"{u.get('what')} ({u.get('why')})" for u in o.get("unread") or [])


# ---------------------------------------------------------------------------
# The seam: standard library only, nothing run
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mod", [HTML, JS, CSS])
def test_a_reader_imports_the_standard_library_and_its_sibling_readers_only(mod):
    import sys
    tree = ast.parse(Path(mod.__file__).read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0] if node.level == 0 else "enough")
        elif isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("eval", "exec", "compile", "__import__"):
            raise AssertionError(f"{mod.__name__} calls {node.func.id}")
    outside = {n for n in names if n not in sys.stdlib_module_names and n not in ("enough", "__future__")}
    assert not outside, outside
    assert not names & {"subprocess", "socket", "urllib", "http", "webbrowser", "importlib", "ctypes"}


def test_reading_runs_nothing(tmp_path):
    canary = tmp_path / "canary"
    js = f"require('fs').writeFileSync({json.dumps(str(canary))}, 'ran'); fetch('https://example.invalid/x');\n"
    page = f'<script>{js}</script><img src="https://example.invalid/p.png" onerror="{js}">'
    for path, text in (("a.js", js), ("a.html", page), ("a.css", "@import url(https://example.invalid/a.css);")):
        assert RE.outline(path, text)["ok"] and RE.uses(path, text)["ok"] and RE.parse(path, text) == {"ok": True}
    assert not canary.exists()


# ---------------------------------------------------------------------------
# JavaScript
# ---------------------------------------------------------------------------

def test_javascript_functions_classes_imports_and_exports():
    o = JS.outline("m.js", """\
// A module.
import def, { a, b as c } from './x.js';
import * as ns from "lib";
export const LIMIT = 50;
/** Adds. */
export function add(x, y = 1, ...rest) { return x + y; }
export default class Box extends Base {
  static make() { return new Box(); }
  get size() { return 1; }
  async load(url) { return 1; }
  #hidden() {}
}
const twice = (n) => n * 2;
export { twice as double };
async function* walk(list) {}
""")
    assert o["ok"] and o["module"] is True and o["doc"] == "A module."
    assert [(i["module"], i.get("default"), i.get("names"), i.get("namespace")) for i in o["imports"]] == [
        ("./x.js", "def", ["a", "b"], None), ("lib", None, None, "ns")]
    defs = {d["qual"]: d for d in o["defs"]}
    assert defs["add"]["kind"] == "function" and defs["add"]["exported"] and defs["add"]["doc"] == "Adds."
    assert defs["add"]["signature"] == "export function add(x, y = 1, ...rest)"
    assert defs["add"]["params"] == [{"name": "x"}, {"name": "y", "default": "1"}, {"kind": "rest", "name": "rest"}]
    assert defs["Box"]["kind"] == "class" and defs["Box"]["exported"] and defs["Box"]["bases"] == ["Base"]
    assert {q: defs[q]["kind"] for q in ("Box.make", "Box.size", "Box.load", "Box.#hidden")} == {
        "Box.make": "method", "Box.size": "method", "Box.load": "method", "Box.#hidden": "method"}
    assert defs["Box.make"]["static"] and defs["Box.size"]["accessor"] == "get" and defs["Box.load"]["async"]
    # a name an export list names is exported, though the list stands after it
    assert defs["twice"]["arrow"] and defs["twice"]["exported"] and not defs["walk"]["exported"]
    assert defs["walk"]["async"] and (defs["add"]["line"], defs["add"]["end"]) == (6, 6)
    assert all(d["scope"] == "module" for d in o["defs"])
    assert [(c["name"], c["value"], c["exported"]) for c in o["constants"]] == [("LIMIT", "50", True)]
    assert [(e["name"], e.get("of")) for e in o["exports"]] == [("LIMIT", None), ("add", None), ("default", "Box"),
                                                              ("double", "twice")]


def test_javascript_event_wiring_requests_storage_and_what_a_page_is_asked_for():
    o = JS.outline("a.js", """\
const KEY = 'tiny';
const form = document.getElementById('new');
form.addEventListener('submit', onSubmit);
document.querySelector('#clear').addEventListener('click', () => { clear(); });
$('#go').on('click', go);
btn.onclick = start;
async function send(item) {
  await fetch('/api/items', { method: 'POST', body: JSON.stringify(item) });
  await fetch(`/api/items/${item.id}`);
  const r = await fetch(base + '/x');
}
localStorage.setItem(KEY, '[]'); sessionStorage.getItem('seen');
const only = new URLSearchParams(location.search).get('only');
function onSubmit(e) {} function go() {} function start() {} function clear() {}
""")
    assert o["ok"]
    # an event is wired to what the script selected (a name set once from a selection is followed), by a listener,
    # a library's .on(…) or a property; a handler written in place is said to be so
    assert [(e["event"], e.get("selects"), e["via"], e.get("handler"), e["line"]) for e in o["events"]] == [
        ("submit", "#new", "addEventListener", "onSubmit", 3),
        ("click", "#clear", "addEventListener", "(written in place)", 4),
        ("click", None, "on", "go", 5), ("click", None, "property", "start", 6)]
    assert [(r["via"], r["method"], r["url"], r.get("template", False), r["in"]) for r in o["requests"]] == [
        ("fetch", "POST", "/api/items", False, "send"), ("fetch", "GET", "/api/items/${item.id}", True, "send"),
        # an address built when the program runs is not guessed: it is said
        ("fetch", "GET", None, False, "send")]
    assert unread(o) == "a request (fetch) (its address is built when the program runs)" and o["unread"][0]["line"] == 10
    # a key named by a constant set once to plain text is that text
    assert [(s["store"], s["op"], s["key"]) for s in o["storage"]] == [("localStorage", "setItem", "tiny"),
                                                                      ("sessionStorage", "getItem", "seen")]
    assert [p["name"] for p in o["params"]] == ["only"]
    assert [(x["how"], x["selector"]) for x in o["selects"]] == [("getElementById", "#new"),
                                                                 ("querySelector", "#clear")]


def test_javascript_says_what_it_could_not_read():
    o = JS.outline("a.js", """\
eval(code); new Function('a', 'return a');
import('./late.js'); import(name);
el['on' + kind] = handler;
const C = require(path);
el.addEventListener(kind, h);
with (obj) { run(); }
""")
    assert o["ok"]
    said = unread(o)
    for words in ("eval(…) (code built from text when the program runs)", "new Function(…)",
                  "a dynamic import() (the module is named when the program runs)",
                  "a module asked for by require (it is named when the program runs)",
                  "an event listener (the event's name is not written as text)", "a with statement"):
        assert words in said, (words, said)
    assert said.count("a dynamic import()") == 1               # import('./late.js') is an import, read as one
    assert {"module": "./late.js", "line": 2, "dynamic": True} in o["imports"]
    # JSX is not this reader's language, and it says so instead of reading it wrong
    assert "JSX is not JavaScript" in unread(JS.outline("a.js", "const x = <div className='a'>hi</div>;\n"))
    assert "the bare module name lib" in unread(JS.outline("a.js", "import x from 'lib';\n"))


@pytest.mark.parametrize("text, line, words", [
    ("const a = 'never closed\n", 1, "a string is not closed on its line"),
    ("/* never closed\nlet a;\n", 1, "a comment opened with /* is never closed"),
    ("function f() {\n  if (a) {\n}\n", 1, "a { opened on line 1 is never closed"),
    ("let a = `x ${b\n", 1, "a ${ in a template is never closed"),
    ("f(1));\n", 1, "a ) with no ( before it"),
    ("let a;\nf([1, 2)];\n", 2, "a ) closes the [ opened on line 2"),
])
def test_javascript_that_cannot_be_cut_into_tokens_is_a_fault_with_its_line(text, line, words):
    for got in (JS.outline("a.js", text), JS.parse("a.js", text), JS.uses("a.js", text)):
        assert got["ok"] is False and got["line"] == line and words in got["message"], got


def test_javascript_tells_a_regular_expression_from_a_division_and_reads_templates():
    o = JS.uses("a.js", "const r = /a\\/b[/]c/g.test(s); const q = a / b / c; const t = `x ${a ? `y ${b}` : '}'} z`;\n"
                        "if (x) /re/.test(y);\nconst n = 1.5e3 + 0x1f + 10n; x ??= y?.z;\n")
    assert o["ok"]
    forms = {f["form"] for f in o["forms"]}
    assert {"regex-literal", "division", "template-literal", "float-literal", "bigint", "optional-chain"} <= forms
    assert [f["form"] for f in o["forms"]].count("regex-literal") == 1      # a form is said once for a definition


def test_javascript_uses_is_what_the_ground_reads():
    u = JS.uses("a.js", """\
import { x } from './x.js';
if (a == b || c === d) list.sort(); parseInt(s); JSON.parse(t);
const n = localStorage.getItem('k') ?? 0; fetch('/x', { method: 'POST' });
""")
    assert u["ok"] and u["imports"] == [{"module": "./x.js", "line": 1}]
    forms = [f["form"] for f in u["forms"]]
    assert forms[0] == "module" and {"loose-equality", "strict-equality", "or-default", "sort-no-comparator",
                                     "parseint-no-radix", "nullish-default"} <= set(forms)
    calls = {c["name"]: c for c in u["calls"] if c.get("name")}
    assert {"parseInt", "JSON.parse", "localStorage.getItem", "fetch"} <= set(calls)
    assert calls["localStorage.getItem"]["arg0"] == "k" and calls["fetch"]["kwv"] == {"method": "POST"}
    assert "./x.js" in u["strings"] and "k" in u["strings"]
    assert JS.calls_in("add(this); return go(1, x.y()); Cart.pay(); this.z(); f().g()") == ["add", "go", "x.y",
                                                                                                "Cart.pay", "f"]
    # a wrapper that hands its object to the page (`window.Cart = Cart`) makes the object's members the page's
    o = JS.outline("cart.js", "(function () {\n  var Cart = { pay: function () {}, total() { return 1; } };\n"
                              "  function helper() {}\n  window.Cart = Cart;\n})();\n")
    assert [(d["qual"], d["scope"], d.get("member-of")) for d in o["defs"]] == [
        ("Cart.pay", "global", "Cart"), ("Cart.total", "global", "Cart"), ("helper", "closure", None)]


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------

def test_css_rules_custom_properties_and_at_rules():
    o = CSS.outline("s.css", """\
/* The sheet. */
@import url("base.css") screen;
:root { --accent: #2a6; --gap: 0.5rem; }
#new input, .row > li.done:hover { color: var(--accent); padding: calc(var(--gap) * 2) !important; }
@media (max-width: 600px) { .row { display: none; } }
@font-face { font-family: "Mine"; src: url(fonts/mine.woff2); }
@keyframes spin { from { transform: rotate(0); } to { transform: rotate(360deg); } }
a[href^="http"]::after { content: " }{ "; background: url('img/out.png'); }
""")
    assert o["ok"] and o["doc"] == "The sheet." and o["lines"] == 8
    assert o["imports"] == [{"url": "base.css", "line": 2, "local": True, "media": "screen"}]
    assert [(c["name"], c["value"], c["selector"]) for c in o["custom"]] == [("--accent", "#2a6", ":root"),
                                                                           ("--gap", "0.5rem", ":root")]
    rules = {r["selector"]: r for r in o["rules"]}
    assert rules["#new input, .row > li.done:hover"]["properties"] == ["color", "padding"]
    assert rules[".row"]["in"] == "@media (max-width: 600px)" and rules[".row"]["line"] == 5
    assert rules['a[href^="http"]::after']["properties"] == ["background", "content"]   # a brace in a string is text
    assert {"new"} <= set(o["ids"]) and {"row", "done"} <= set(o["classes"]) and "li" in o["elements"]
    assert [(k["name"], k["steps"]) for k in o["keyframes"]] == [("spin", ["from", "to"])]
    assert [f["family"] for f in o["fonts"]] == ["Mine"] and o["attributes"] == ["href"]
    assert [(a["rule"], a["prelude"]) for a in o["at"]] == [("media", "(max-width: 600px)"), ("font-face", ""),
                                                            ("keyframes", "spin")]
    assert [(u["url"], u["local"]) for u in o["urls"]] == [("fonts/mine.woff2", True), ("img/out.png", True)]
    u = CSS.uses("s.css", "a { color: var(--x); width: calc(1rem + 2vw); -webkit-box-flex: 1; margin: 0 !important }")
    assert {"var", "calc", "relative-unit", "viewport-unit", "vendor-prefix", "important"} <= {f["form"] for f in
                                                                                                u["forms"]}
    assert {c["name"] for c in u["calls"]} == {"var", "calc"} and "color" in {a["name"] for a in u["attrs"]}


@pytest.mark.parametrize("text, words", [
    ("a { color: red;\n", "a { opened on line 1 is never closed"),
    ("a { color: red } }\n", "a } closes nothing"),
    ("/* never\n", "a comment is never closed"),
    ('a { content: "never\n }\n', "a string is not closed on its line"),
])
def test_css_that_does_not_close_is_a_fault_with_its_line(text, words):
    for got in (CSS.outline("s.css", text), CSS.parse("s.css", text)):
        assert got["ok"] is False and got["line"] == 1 and words in got["message"], got


def test_css_says_what_it_could_not_read():
    said = unread(CSS.outline("s.css", "$accent: red;\n@mixin m { color: red }\n.a { .b & { color: $accent } }\n"))
    assert "Sass or Less" in said
    said = unread(CSS.outline("s.css", "@unknown-thing x { a { color: red } }\na { width: expression(1 + 1) }\n"))
    assert "@unknown-thing (an at-rule this reader does not know: its block is not read)" in said
    assert "expression(…)" in said


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------

def test_html_the_page_its_controls_forms_and_what_it_loads():
    o = HTML.outline("index.html", (PAGE / "index.html").read_text(encoding="utf-8"))
    assert o["ok"] and (o["doctype"], o["lang"], o["title"]) == ("DOCTYPE html", "en", "Tiny list")
    assert [(c["tag"], c.get("id"), c.get("name"), c.get("type")) for c in o["controls"]] == [
        ("input", "title", "title", "text"), ("button", None, None, "submit"), ("button", "clear", None, "button")]
    title = o["controls"][0]
    assert (title["label"], title["required"], title["placeholder"], title["form"]) == (
        "What needs doing?", True, "buy milk", "new")
    assert [(f["id"], f["method"], f["action"], f["fields"], f["line"], f["end"]) for f in o["forms"]] == [
        ("new", "get", "", ["title", "button (line 16)"], 13, 17)]
    assert [(r["kind"], r["url"], r["local"]) for r in o["resources"]] == [("stylesheet", "style.css", True),
                                                                          ("script", "app.js", True)]
    assert {"new", "title", "items", "count", "clear"} == {i["id"] for i in o["ids"]}
    assert o["unread"] == []


def test_html_inline_scripts_and_styles_are_read_by_their_readers_at_the_pages_own_lines():
    o = HTML.outline("p.html", """\
<!DOCTYPE html>
<title>P</title>
<style>
  :root { --a: 1px; }
  #go { color: red; }
</style>
<button id="go" onclick="start(1)">Go</button>
<script>
  function start(n) {
    fetch('/go', { method: 'POST' });
  }
  document.getElementById('go').addEventListener('click', start);
</script>
""")
    assert o["ok"]
    assert [(d["qual"], d["line"], d["end"]) for d in o["defs"]] == [("start", 9, 11)]
    assert [(r["method"], r["url"], r["line"]) for r in o["requests"]] == [("POST", "/go", 10)]
    assert [(e["event"], e["selects"], e["handler"], e["line"]) for e in o["events"]] == [("click", "#go", "start", 12)]
    assert o["handlers"] == [{"tag": "button", "id": "go", "event": "click", "code": "start(1)", "line": 7,
                              "calls": ["start"]}]
    assert o["style"]["custom"][0]["line"] == 4 and o["style"]["ids"] == ["go"]
    u = HTML.uses("p.html", "<form><input required></form><script>parseInt(x)</script><style>a{color:var(--a)}</style>")
    forms = {f["form"] for f in u["forms"]}
    assert {"form", "form-get", "input-required", "script-inline", "style-inline", "parseint-no-radix", "var",
            "no-doctype"} <= forms


def test_html_says_what_it_could_not_read():
    o = HTML.outline("p.html", """\
<!DOCTYPE html><title>{{ title }}</title>
<base href="/app/">
<script type="application/json" id="seed">{"a": 1}</script>
<script type="text/x-template">not script</script>
<template><button id="late">Late</button></template>
<my-widget x-data="{open: false}" hx-get="/part"></my-widget>
<img srcset="a.png 1x, b.png 2x"><iframe srcdoc="<p>x</p>"></iframe>
<p id="twice"></p><p id="twice"></p>
""")
    assert o["ok"]
    said = unread(o)
    for words in ("a data script (application/json) (it is data for a script, not a script: not read)",
                  "a script of type 'text/x-template'", "a <template>'s inside", "<my-widget> (a custom element",
                  "an attribute a library reads (x-data)", "text a server or a library fills in", "a <base> address",
                  "an image's srcset", "an <iframe>'s srcdoc", "the id 'twice' a second time"):
        assert words in said, (words, said)
    assert [i for i in o["ids"] if i["id"] == "late"][0].get("in-template") is True


@pytest.mark.parametrize("text, words", [
    ("<p>hi<!-- never closed\n", "a comment is never closed"),
    ("<script>\nvar a = 1;\n", "a <script> opened on line 1 is never closed"),
    ("<style>\na { color: red }\n", "a <style> opened on line 1 is never closed"),
    ("<p>x</p>\n<script>\nvar a = 1;\nfunction f() {\n</script>\n", "the <script> on line 2: a { opened on line 4"),
    ("<style>\na { color: red\n</style>\n", "the <style> on line 1: a { opened on line 2"),
])
def test_html_that_cannot_be_read_is_a_fault_and_a_misnested_page_is_not(text, words):
    for got in (HTML.outline("p.html", text), HTML.parse("p.html", text)):
        assert got["ok"] is False and words in got["message"], got
    # a browser repairs tags that do not nest; the reader reads them as written and makes no fault of it
    assert HTML.parse("p.html", "<p><b>bold<i>both</b>italic</i><li>one<li>two") == {"ok": True}


# ---------------------------------------------------------------------------
# The ground catalogues: first entries
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name, least", [("javascript", 25), ("html", 8), ("css", 8)])
def test_each_catalogue_lints_agrees_with_the_library_and_names_conditions_its_reader_raises(name, least):
    doc = L.catalogue(name)
    assert L.lint_catalogue(doc) == []
    assert L.catalogue_agrees(doc, json.loads(LIBRARY_JSON.read_text(encoding="utf-8"))) == []
    es = L.entries(name)
    assert len(es) >= least and len({e["id"] for e in es}) == len(es)
    for e in es:
        assert e["gives"].strip() and e["example"].strip() and e["shows-as"], e["id"]
        # plain words that name neither the language nor the browser's parts by their code names
        assert not any(w in e["gives"] for w in ("JavaScript", "ECMAScript", "HTML", "CSS")), e["id"]
    ok = RE.catalogue(name)
    assert ok["ok"] is True and ok["language"]["runtime"] == "browser" and len(ok["catalogue"]["entries"]) == len(es)


def test_what_is_not_aboard_yet_says_so_and_names_a_text_the_head_waits_for():
    seen = set()
    for name in ("html", "css", "javascript"):
        doc = L.catalogue(name)
        waiting = {t["name"] for t in doc["texts"] if t["aboard"] is False}
        for e in L.entries(name):
            for s in e["stated"]:
                if "nowhere" in s:
                    assert s["nowhere"].startswith(L.NOT_ABOARD) and L.not_aboard(s) in waiting, (e["id"], s)
                    seen.add(L.not_aboard(s))
                else:
                    assert name == "javascript" and e["on"] == "language", e["id"]
            if name != "javascript" or e["on"] == "platform":
                assert all("nowhere" in s for s in e["stated"]), e["id"]
        assert doc["pins"] == [] or name == "javascript"
    assert seen == {"HTML Standard", "DOM Standard", "Fetch Standard", "URL Standard", "HTTP Semantics (RFC 9110)",
                    "CSS Snapshot"}
    assert L.not_aboard({"nowhere": "the exact wording"}) is None and L.not_aboard({"in": "x"}) is None
    # the lint holds an entry's waiting to the head
    bad = json.loads(json.dumps(L.catalogue("css")))
    bad["entries"][0]["stated"] = [{"nowhere": "not aboard yet: Some Other Text, somewhere"}]
    assert any("waits for 'Some Other Text'" in p for p in L.lint_catalogue(bad))
    bad["pins"] = None
    assert any("the head carries no pins" in p for p in L.lint_catalogue(bad))


@pytest.mark.skipif(not (ECMA / "files" / "index.html").is_file(), reason="the language library's ECMA-262 is not here")
def test_every_javascript_citation_names_a_section_of_the_kept_text_with_its_digest():
    import hashlib
    raw = (ECMA / "files" / "index.html").read_bytes()
    digest, page = hashlib.sha256(raw).hexdigest()[:12], raw.decode("utf-8", errors="replace")
    cited = 0
    for e in L.entries("javascript"):
        for s in e["stated"]:
            if "at" in s:
                file, anchor = s["at"].split("#", 1)
                assert (s["in"], s["version"], s["digest"], file) == ("ecmascript", "17.0", digest, "index.html"), e["id"]
                assert f'id="{anchor}"' in page, (e["id"], anchor)
                cited += 1
    assert cited >= 30


def test_the_catalogues_show_on_the_fixture_what_its_files_lean_on():
    uses = {p.name: RE.uses(p.name, p.read_text(encoding="utf-8")) for p in sorted(PAGE.iterdir())
            if L.of_path(p.name) is not None}

    def shown(name: str) -> dict[str, list]:
        own = {p: u for p, u in uses.items() if L.require(name).owns(p)}
        return {e["id"]: TR.shown(e, own) for e in L.entries(name) if TR.shown(e, own)}
    js = shown("javascript")
    assert {"strict-equality", "falsy-values", "json-read", "json-write", "modules-run-once-strict", "local-storage",
            "event-listeners", "prevent-default", "element-by-id", "query-parameters"} <= set(js)
    assert {s["path"] for s in js["local-storage"]} == {"store.js"} and js["json-read"][0]["line"] == 7
    assert "sort-compares-as-text" not in js and "fetch-resolves-on-any-answer" not in js
    assert {"form-sends-by-get", "required-fields", "module-scripts-wait", "a-sheet-holds-the-page"} <= set(
        shown("html"))
    assert {"specificity", "custom-properties", "relative-lengths", "media-queries", "flex-rows",
            "display-none"} == set(shown("css"))
