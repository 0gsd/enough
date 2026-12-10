"""A web app told as a fabulac and entailed back (0.9.3, lane H): `survey`, `derive t as code with f`, the fold and
`entail f as code` on `tests/fixtures/thym/inputs/tiny-page/`, a page with a module script, a second script and a
style sheet, through the shipped programs `decompile-html.thym` and `compile-html.thym`.

No model: the scripted coprocessor of `tests/test_thym_code.py` answers each request by its step and its file, with
recorded answers, as Thym's replay fixtures do. The engines are enough's own, so every reader's call is recorded and
every run replays with the folder deleted. Nothing of tiny-page is ever opened in a browser, loaded or run.

What a model-free test can hold of the round trip, and holds here: the outline the rules raise; that every file is
read against it and every interface covered; that the cshort holds every file at its path, each read by its reader
without a fault, each interface there by name, kind and parameters, each control of the page there by name; and that
the rebuilt folder, surveyed again, gives the same interfaces, behaviours-by-rule, settings and structures. What it
cannot hold: that a model's reading is true to the code, and that the rebuilt page behaves the same in a browser
(the outside rebuild test's work).
"""
from __future__ import annotations

import datetime as dt
import shutil
from pathlib import Path

import pytest

from enough import fabula as FAB
from enough import fabulac_prompts as FP
from enough import languages as LG
from enough import macrocosm as mc
from enough import repo_engine as RE
from enough import web_prompts as WP
from enough.thym import Refusal
from enough.thym import run as RUN
from enough.thym import trace as T
from enough.thym.moves import code as CODE
from enough.thym.moves import web as WEB
from enough.thym.values import Value
from tests.test_thym_code import Scripted, _t, engines, fabula_of, landed, run_stage

REPO = Path(__file__).resolve().parents[1]
PAGE = REPO / "tests" / "fixtures" / "thym" / "inputs" / "tiny-page"
DECOMPILE = REPO / "defaults" / "thym" / "decompile-html.thym"
COMPILE = REPO / "defaults" / "thym" / "compile-html.thym"
STAGES = ["survey-the-repo", "read-the-history", "read-every-file", "fold-the-whole", "raise-the-questions"]

# ---------------------------------------------------------------------------
# The recorded readings of tiny-page's four files, its fold and its manual
# ---------------------------------------------------------------------------

READ = {
    "index.html": """
enrich:
  - {id: C:component/index.html, does: 'Shows the list, the form that adds to it and the button that clears the done things.'}
behaviours:
  - slug: as-it-opens
    name: The page as it opens
    summary: The page shows a heading, a form, an empty list, a count line and a button.
    of: [C:interface/index.html]
    when: the page is opened
    does: 'Shows the heading "Tiny list"; the form #new with the label "What needs doing?", the text input #title
      (required, at most 80 characters, placeholder "buy milk") and the button "Add"; the empty list #items; the line
      #count reading "Nothing to do."; and the button #clear reading "Clear done". Loads style.css and the module
      app.js.'
    lines: "11-21"
""",
    "app.js": """
enrich:
  - {id: C:component/app.js, does: 'Draws the list and answers the page''s controls.'}
  - id: C:interface/app.js.addItem
    takes: [{name: list, means: the things so far}, {name: title, means: the text typed}]
    gives: {means: 'a new list with the thing at its end, or the same list'}
    lines: "15-19"
behaviours:
  - slug: count
    name: The count line
    summary: countLine says how many things are left to do.
    of: [C:interface/app.js.countLine]
    when: countLine(list) is called
    does: 'Counts the things that are not done. Gives "Nothing to do." for none, "1 thing to do." for one, and
      "N things to do." for more.'
    lines: "8-12"
  - slug: add
    name: Adding a thing
    summary: addItem adds a thing to the end of the list.
    of: [C:interface/app.js.addItem]
    when: addItem(list, title) is called
    does: 'Trims the title. Gives a new list with {title, done: false} at its end.'
    edges: [{given: an empty title or only spaces, then: the same list}, {given: a list of 50 things, then: the same list}]
    lines: "15-19"
  - slug: submit
    name: Sending the form
    summary: Sending the form adds what was typed and draws the list again.
    of: [C:interface/app.js.onSubmit]
    when: 'the form #new is sent'
    does: 'Stops the browser sending the form; adds the text of #title with addItem; empties #title; saves the list;
      draws it again, each thing a list row of #items with the class done when it is done, and the count line in
      #count.'
    lines: "40-47"
  - slug: toggle
    name: Clicking a thing
    summary: Clicking a row marks the thing done, or open again.
    of: [C:component/app.js]
    when: a row of the list is clicked
    does: Flips the thing between done and open, saves the list and draws it again.
    lines: "34-38"
  - slug: clear
    name: Clearing the done things
    summary: The button Clear done removes the done things.
    of: [C:component/app.js]
    when: '#clear is clicked'
    does: Removes every done thing, saves the list and draws it again.
    lines: "50-54"
  - slug: only-open
    name: Hiding the done things
    summary: The address can ask for the open things only.
    of: [C:component/app.js]
    when: the page's address ends in ?only=open
    does: 'Adds the class only-open to the body, which the style sheet uses to hide the done things.'
    lines: "56-57"
cases:
  - slug: one-left
    name: One thing left
    summary: countLine says "1 thing to do." for one open thing.
    of: [C:interface/app.js.countLine]
    given: {calls: ['countLine([{title: "a", done: false}])']}
    expect: {value: '"1 thing to do."'}
    lines: "8-12"
terms:
  - {slug: thing, name: thing, word: thing, pos: noun, summary: What the list holds., sense: One line to do., lines: "15"}
""",
    "store.js": """
enrich:
  - {id: C:component/store.js, does: 'Keeps the list in the browser between visits.'}
  - {id: C:structure/store.js.localstorage.tiny-list, invariants: ['a JSON array of {title, done} objects']}
behaviours:
  - slug: load
    name: Loading the list
    summary: load gives the saved list.
    of: [C:interface/store.js.load]
    when: load() is called
    does: 'Reads the key tiny-list of localStorage and parses it as JSON.'
    edges: [{given: nothing saved, then: an empty list}, {given: text that is not JSON or not an array, then: an empty list}]
    lines: "5-12"
  - slug: save
    name: Saving the list
    summary: save keeps the list.
    of: [C:interface/store.js.save]
    when: save(list) is called
    does: 'Writes the list as JSON under the key tiny-list of localStorage.'
    lines: "15-17"
""",
    "style.css": """
enrich:
  - {id: C:component/style.css, does: 'Lays the page out in one narrow column and strikes done things through.'}
behaviours:
  - slug: done-things
    name: Done things
    summary: A done thing is grey and struck through, and hidden when only open things are asked for.
    of: [C:component/style.css]
    when: 'a row of #items has the class done'
    does: 'Shows it grey with a line through it; under the class only-open on the body it is not shown at all.'
    lines: "24-31"
  - slug: dark
    name: A dark colour scheme
    summary: The accent colour is lighter when the browser prefers dark.
    of: [C:component/style.css]
    when: the browser prefers a dark colour scheme
    does: 'Sets --accent to #6c9.'
    lines: "38-42"
""",
}

FOLD = """
atem:
  line: Tiny list keeps a short list of things to do in one browser, where a person adds things and ticks them off.
  focus: One page, one list, kept where it is used.
  push: Add a thing and tick it off without an account.
  pull: Nothing leaves the browser, and the list stops at 50 things.
  cites: [N:use/keep-a-list]
audiences:
  - {slug: one-person, name: One person at one browser, summary: Someone who wants a list without signing in.,
     stance: deduced, confidence: 0.7, who: a person at a browser, needs: a list that is still there tomorrow,
     sources: [README.md#L1-L3]}
uses:
  - {slug: keep-a-list, name: Keep a list of things to do, summary: A person adds things and marks them done.,
     stance: observed, confidence: 0.9, for: N:audience/one-person, via: [C:interface/index.html],
     steps: ['type a thing and press Add', 'click a thing to mark it done', 'press Clear done'],
     gets: the list and how many are left, sources: [README.md#L5-L6]}
requirements:
  - {slug: stays-here, name: Nothing leaves the browser, summary: The list is kept in the browser's localStorage only.,
     stance: observed, confidence: 0.9, force: must, met-by: [C:structure/store.js.localstorage.tiny-list],
     sources: [README.md#L10]}
"""

MANUAL = """
intro: [{say: Tiny list keeps a short list of things to do in one browser., cites: [N:use/keep-a-list]}]
sections:
  - heading: Keep a list of things to do
    sentences:
      - {say: 'Type a thing and press Add; click a thing to mark it done.', cites: [N:use/keep-a-list]}
      - {say: 'The page `index.html` holds the form, the list and the button Clear done.', cites: [C:interface/index.html]}
"""


def code_answer(inputs) -> str:
    """The recorded cshort: tiny-page's own text for the file asked, as a model would fence it."""
    return f"```\n{(PAGE / _t(inputs, 'path')).read_text(encoding='utf-8')}```\n"


def answers(over: dict | None = None) -> dict:
    out = {("read", p): [a] for p, a in READ.items()}
    out[("fold", "fold")] = [FOLD]
    out[("code", "*")] = code_answer
    out[("readme", "*")] = code_answer
    out[("catem", "manual")] = [MANUAL]
    out.update(over or {})
    return out


def copy_page(tmp_path: Path, name: str = "tiny-page") -> Path:
    dest = tmp_path / name
    shutil.copytree(PAGE, dest)
    return dest


def survey(tmp_path: Path, name: str = "tiny-page", prog: Path = DECOMPILE):
    return run_stage(tmp_path, prog, "survey-the-repo", [{"name": "repo", "type": "folder", "path": name}])


def build(tmp_path: Path, repo: Path, cp: Scripted, upto: int = 4) -> tuple[Path, list]:
    t = survey(tmp_path, repo.name)
    f = landed(t, "f")
    runs = [t]
    for program in STAGES[1:upto]:
        rows = [{"name": "repo", "type": "folder", "path": repo.name},
                {"name": "f", "type": "fabula", "path": str(f.relative_to(tmp_path))}]
        t = run_stage(tmp_path, DECOMPILE, program, rows, cp)
        f = landed(t, "g")
        runs.append(t)
    return f, runs


def compile_run(tmp: Path, f: Path, cp: Scripted, **kw):
    return run_stage(tmp, COMPILE, None, [{"name": "f", "type": "fabula", "path": str(f.relative_to(tmp))}], cp, **kw)


# ---------------------------------------------------------------------------
# The registry: three entries, no branch
# ---------------------------------------------------------------------------

def test_the_three_languages_are_entries_of_the_registry_and_the_engine_hands_on_to_their_readers():
    for name, suffix, reader in (("html", "htm", "enough.html_reader"), ("javascript", "mjs", "enough.js_reader"),
                                 ("css", "css", "enough.css_reader")):
        lang = LG.require(name)
        assert (lang.reads, lang.parses, lang.runs, lang.target, lang.flavour) == (True, True, False, False, "fabulac")
        assert lang.reader == reader and LG.reader(name) == reader and lang.runtime == "browser"
        assert RE.language(f"a/b.{suffix}") == name and LG.of_path(f"x.{suffix.upper()}") is lang
        assert (REPO / "defaults" / "thym" / LG.program(name, "decompile")).is_file()
        assert (REPO / "defaults" / "thym" / LG.program(name, "compile")).is_file()
    assert RE.outline("a.js", "function f(a) {}")["defs"][0]["qual"] == "f"
    assert RE.outline("a.css", "a { color: red }")["rules"][0]["selector"] == "a"
    assert RE.outline("a.html", "<title>T</title>")["title"] == "T"
    # parse is each reader's reading of the text's structure, said as such; a language with no reader stays unparsed
    assert RE.parse("a.js", "x = {") == {"ok": False, "line": 1, "message": "a { opened on line 1 is never closed"}
    assert RE.parse("a.css", "a { color: red }") == {"ok": True} and RE.parse("a.html", "<p>hi") == {"ok": True}
    assert RE.parse("a.ts", "let x: number")["ok"] is None and RE.parse("a.py", "x = (")["ok"] is False
    assert RE.uses("a.js", "fetch('/x')")["calls"][0]["name"] == "fetch"


def test_a_folders_language_is_the_first_entry_that_owns_a_file():
    assert LG.of_folder(["index.html", "app.js", "style.css"]) == "html"
    assert LG.of_folder(["app.js", "style.css", "README.md"]) == "javascript"
    assert LG.of_folder(["style.css"]) == "css"
    assert LG.of_folder(["server.py", "templates/index.html"]) == "python"
    assert LG.of_folder(["README.md", "Proof.lean"]) is None


def test_no_branch_on_a_language_name_was_added_for_the_web():
    """The seam holds: the three languages are named in the registry and in the web's own modules, never in an
    `if language == …` elsewhere."""
    import re
    own = {"languages.py", "html_reader.py", "js_reader.py", "css_reader.py", "web_prompts.py"}
    bad = []
    for p in sorted((REPO / "enough").rglob("*.py")):
        if p.name in own or p.as_posix().endswith("thym/moves/web.py"):
            continue
        for n, line in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
            if re.search(r"""(?:==|!=|\bin\b)\s*\(?\s*["'](?:html|javascript|css)["']""", line) and "lang" in line:
                bad.append(f"{p.relative_to(REPO)}:{n}: {line.strip()}")
    assert not bad, bad


# ---------------------------------------------------------------------------
# survey
# ---------------------------------------------------------------------------

def test_survey_tells_a_web_app_by_rules_alone(tmp_path):
    repo = copy_page(tmp_path)
    t = survey(tmp_path)
    f = landed(t, "f")
    data, items = fabula_of(f)
    src = data["source"]
    assert (data["flavour"], src["language"], src["licence"], src["files"]) == ("fabulac", "html", "MIT", 6)
    assert src["tree"] == mc.tree_digest(repo)["tree"] and data["derived"]["mode"] == "rules"
    files = {it["path"]: it for it in items.values() if it["type"] == "file"}
    assert {p: files[p]["language"] for p in files} == {
        "LICENSE": "text", "README.md": "markdown", "app.js": "javascript", "index.html": "html",
        "store.js": "javascript", "style.css": "css"}
    assert files["index.html"]["holds"] == "the page 'Tiny list': 3 controls, 1 form"
    assert files["style.css"]["holds"] == "8 rules, 3 custom properties"
    # a component per page, script and sheet, each using the local files it loads
    assert items["C:component/index.html"]["uses"] == ["C:component/style.css", "C:component/app.js",
                                                       "C:dependency/browser"]
    assert items["C:component/app.js"]["uses"] == ["C:component/store.js", "C:dependency/browser"]
    assert mc.is_pending(items["C:component/style.css"]["does"])
    # the page is an interface a person works: its controls are what it takes
    page = items["C:interface/index.html"]
    assert page["surface"] == "format"
    assert page["signature"] == "page index.html 'Tiny list': form #new(title*, [Add]); [Clear done]"
    assert page["takes"] == [
        {"name": "title", "type": "text input", "required": True, "means": "What needs doing?"},
        {"name": "Add", "type": "submit button"},
        {"name": "clear", "type": "button", "means": "Clear done"}]
    # a script's interfaces: what it exports, and the handler an event is wired to; a private helper is none
    add = items["C:interface/app.js.addItem"]
    assert (add["surface"], add["signature"], add["exported"]) == ("function", "export function addItem(list, title)",
                                                                   True)
    assert add["takes"] == [{"name": "list", "required": True}, {"name": "title", "required": True}]
    assert add["span"] == {"file": "app.js", "lines": "15-19"}
    assert items["C:interface/app.js.onSubmit"]["exported"] is False
    assert "C:interface/app.js.render" not in items and "C:interface/app.js.toggle" not in items
    assert items["C:component/store.js"]["exposes"] == ["C:interface/store.js.load", "C:interface/store.js.save"]
    # behaviours by rule: each event wired, and what the form's tag says the browser does
    sub = items["C:behaviour/app.js.on-submit-new"]
    assert (sub["when"], sub["does"], sub["of"]) == ("submit on #new", "Calls onSubmit.",
                                                     ["C:interface/app.js.onSubmit"])
    assert items["C:behaviour/app.js.on-click-clear"]["does"] == "Runs the function written in place at lines 50 to 54."
    assert items["C:behaviour/index.html.sends-new"]["does"].startswith(
        "Unless a script stops it, the browser sends the form's fields (title) by GET to the page's own address")
    # settings: a custom property on the root, a constant, a query parameter; a structure for a stored key
    acc = items["C:setting/style.css.--accent"]
    assert (acc["set-in"], acc["default"]) == ("constant", "#2a6") and "to #6c9 under @media" in acc["summary"]
    assert items["C:setting/app.js.LIMIT"]["default"] == "50"
    assert items["C:setting/app.js.query.only"]["set-in"] == "option"
    st = items["C:structure/store.js.localstorage.tiny-list"]
    assert st["defined-in"] == "C:file/store-js" and st["provenance"]["sources"] == ["store.js#L7", "store.js#L16"]
    # the browser is what it runs in; the languages are its means
    assert items["C:dependency/browser"]["scope"] == "standard" and mc.is_pending(
        items["C:dependency/browser"]["version"])
    assert {"R:means/html", "R:means/javascript", "R:means/css", "R:licence/mit"} <= set(items)
    assert all(it.get("stance") == "observed" for it in items.values())
    rep = FAB.lint(f)
    assert not rep.errors and not rep.warnings, [str(p) for p in rep.errors + rep.warnings]
    assert {c["name"]: c["ok"] for c in t.records[-1]["checks"]} == {
        "files-found": True, "code-span": True, "licence-recorded": True, "fabula-checks": True, "provenance": True}
    # nothing was run: the only engines called are the tree's digest and the readers' outlines
    recs = [mc.yaml_load(p.read_text()) for p in sorted((t.dir / "candidates").glob("*-e*.1.cosm"))]
    assert sorted({r["engine"] for r in recs}) == ["repo.tree", "syntax.outline"]
    assert sum(r["engine"] == "syntax.outline" for r in recs) == 4


def test_what_a_reader_could_not_read_is_said_on_the_file_and_never_guessed(tmp_path):
    d = tmp_path / "odd"
    d.mkdir()
    (d / "index.html").write_text(
        '<!DOCTYPE html>\n<title>Odd</title>\n<script type="application/json" id="seed">{"a": 1}</script>\n'
        '<button id="go" onclick="start(1)">Go</button>\n<script src="main.js"></script>\n'
        '<script src="https://cdn.example/lib.js" integrity="sha384-abc"></script>\n')
    (d / "main.js").write_text(
        "function start(n) { fetch(base + '/go'); eval(n); }\nfunction helper_() {}\n"
        "var x = new XMLHttpRequest(); x.open('POST', '/save');\n")
    (d / "broken.js").write_text("function a( {\n")
    _data, items = fabula_of(landed(survey(tmp_path, "odd"), "f"))
    files = {it["path"]: it for it in items.values() if it["type"] == "file"}
    assert "Not read: a data script (application/json) (line 3" in files["index.html"]["summary"]
    assert "a request (fetch) (line 1: its address is built when the program runs)" in files["main.js"]["summary"]
    assert "eval(…)" in files["main.js"]["summary"]
    assert files["broken.js"]["holds"] == {"pending": "it could not be read as JavaScript: line 1: a { opened on "
                                                      "line 1 is never closed"}
    assert "C:component/broken.js" not in items
    # a request whose address is written is a dependency; one built at run time is not guessed
    assert items["C:dependency/post--save"]["address"] == "/save"
    assert not [i for i in items if i.startswith("C:dependency/") and "go" in i]
    lib = items["C:dependency/cdn-example--lib-js"]
    assert lib["address"] == "https://cdn.example/lib.js" and "integrity value sha384-abc" in lib["summary"]
    # a classic script's function the page's handler calls is an interface, and the handler a behaviour of it
    assert items["C:interface/main.js.start"]["exported"] is True
    assert items["C:behaviour/index.html.on-click-go"]["of"] == ["C:interface/main.js.start"]
    assert items["C:behaviour/index.html.on-click-go"]["does"] == "Runs: start(1)"


def test_an_object_a_wrapper_hands_the_page_is_told_by_its_members(tmp_path):
    d = tmp_path / "shop"
    d.mkdir()
    (d / "index.html").write_text('<!DOCTYPE html>\n<title>Shop</title>\n<script src="cart.js"></script>\n'
                                  '<button id="pay" onclick="Cart.pay()">Pay</button>\n')
    (d / "cart.js").write_text("(function () {\n  var Cart = {\n    pay: function (how) { return fetch('/pay'); },\n"
                               "    _secret: function () {}\n  };\n  function helper() {}\n"
                               "  window.Cart = Cart;\n})();\n")
    _data, items = fabula_of(landed(survey(tmp_path, "shop"), "f"))
    pay = items["C:interface/cart.js.Cart.pay"]
    assert pay["surface"] == "function" and pay["takes"] == [{"name": "how", "required": True}]
    assert pay["summary"].endswith("A member of Cart, which every script of the page can reach.")
    assert "C:interface/cart.js.Cart._secret" not in items and "C:interface/cart.js.helper" not in items
    assert items["C:behaviour/index.html.on-click-pay"]["of"] == ["C:interface/cart.js.Cart.pay"]
    assert items["C:component/cart.js"]["exposes"] == ["C:interface/cart.js.Cart.pay"]


def test_a_carried_library_is_a_file_and_a_dependency_and_is_neither_read_nor_rebuilt(tmp_path):
    repo = copy_page(tmp_path)
    (repo / "vendor").mkdir()
    (repo / "vendor" / "tiny.min.js").write_text("var T=function(){return 1};" * 5 + "\n")
    page = repo / "index.html"
    page.write_text(page.read_text().replace('<script type="module"', '<script src="vendor/tiny.min.js"></script>\n'
                                             '  <script type="module"'))
    f = landed(survey(tmp_path), "f")
    _data, items = fabula_of(f)
    lib = items["C:file/vendor--tiny-min-js"]
    assert lib["holds"] == WEB.CARRIED and "component" not in lib
    dep = items["C:dependency/tiny-min-js"]
    assert (dep["address"], dep["scope"], dep["used-by"]) == ("vendor/tiny.min.js", "run-time",
                                                              ["C:component/index.html"])
    assert [str(x["path"]) for x in WEB.rebuilt(list(items.values()))[0]] == [
        "README.md", "app.js", "index.html", "store.js", "style.css"]
    # reading it asks no model: the outline's own item for the file comes back
    cat = {k: v for k, v in _data.items() if k != "nodes"}
    got = WEB.unread_reading(cat, list(items.values()), "vendor/tiny.min.js")
    assert [n["id"] for n in got.payload["nodes"]] == ["C:file/vendor--tiny-min-js"]


@pytest.mark.parametrize("make, prog, words", [
    (lambda d: [(d / f"p{i}.html").write_text("<p>x</p>\n") for i in range(61)], "html",
     "more than sixty pages, scripts and sheets"),
    (lambda d: (d / "big.js").write_text("var x = 1;\n" * 6001), "javascript", "more than six thousand lines"),
    (lambda d: (d / "notes.md").write_text("# notes\n"), "css", "there is no style sheet here"),
])
def test_the_band_is_refused_in_the_programs_words(tmp_path, make, prog, words):
    d = tmp_path / "big"
    d.mkdir()
    make(d)
    t = survey(tmp_path, "big", REPO / "defaults" / "thym" / f"decompile-{prog}.thym")
    assert isinstance(t, T.Trace) and not t.landed and words in t.refusal.message


def test_a_folder_with_python_stays_pythons_and_its_pages_are_files_there():
    from enough.thym import folder as FO
    texts = {"app.py": "def f():\n    return 1\n", "templates/index.html": "<title>x</title>\n"}
    f = FO.Folder("x/", tuple(FO.Entry(p, "0" * 64, len(t)) for p, t in texts.items()), "1" * 64, _texts=texts)
    assert not WEB.is_web_folder(Value("folder", f)) and WEB.survey_branch(None, Value("folder", f), {}) is None


# ---------------------------------------------------------------------------
# read, fold, entail: the round trip
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def built(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("web")
    cp = Scripted(answers())
    f, runs = build(tmp, copy_page(tmp), cp, upto=4)
    return tmp, f, runs, cp


def test_every_web_file_is_read_against_the_outline_with_its_languages_words(built):
    tmp, f, runs, cp = built
    assert sorted(k for s, k, _c in cp.sent if s == "read") == ["app.js", "index.html", "store.js", "style.css"]
    data, items = fabula_of(f)
    assert data["derived"]["completeness"] == "full" and data["atem"]["line"].startswith("Tiny list keeps")
    # the reading enriched the outline's own items and added behaviours, a case and a term
    assert items["C:component/app.js"]["does"] == "Draws the list and answers the page's controls."
    assert items["C:structure/store.js.localstorage.tiny-list"]["invariants"] == [
        "a JSON array of {title, done} objects"]
    assert items["C:behaviour/app.js.add"]["edges"][1] == {"given": "a list of 50 things", "then": "the same list"}
    assert items["P:case/app.js.one-left"]["expect"] == {"value": '"1 thing to do."'}
    assert items["N:use/keep-a-list"]["via"] == ["C:interface/index.html"]
    rep = FAB.lint(f)
    assert not rep.errors, [str(p) for p in rep.errors]
    assert len(runs) == 4 and all(t.landed for t in runs)
    for t in runs:
        assert all(c["ok"] for r in t.records for c in r.get("checks") or []), t.dir.name


def test_the_requests_carry_each_languages_own_prompt_and_what_the_reader_found():
    v = lambda s: (Value("string", s), "0" * 64)  # noqa: E731
    base = {"fabulac": v("read"), "code": v("1| x"), "outline": v("[]"), "lines": v("1-1 of 1"),
            "elsewhere": v("[]"), "test": v("no"), "role": v("code"), "cover": v("[]"),
            "definitions": v("3 event submit on #new -> onSubmit\n9 NOT READ by the reader: eval(…) (…)")}
    for path, lang in (("index.html", "html"), ("js/app.mjs", "javascript"), ("style.css", "css")):
        msgs = FP.messages({}, {**base, "path": v(path)})
        assert msgs[0]["content"] == WP.READ_SYSTEMS[lang] and len(msgs[0]["content"]) < 2000
        assert "what it could not read" in msgs[1]["content"] and "NOT READ by the reader" in msgs[1]["content"]
        assert "C:interface/app.js.onSubmit" in msgs[1]["content"]          # the web's example, not Python's
        code = FP.messages({}, {"fabulac": v("code"), "path": v(path), "name": v("t"), "brief": v("{}"),
                                "atem": v("{}"), "language": v("html")})
        assert code[0]["content"] == WP.CODE_SYSTEMS[lang] and len(code[0]["content"]) < 2000
    for system in WP.READ_SYSTEMS.values():
        assert "never guess a value" in system and "could NOT read" in system
    # Python's requests are what they were
    py = FP.messages({}, {**base, "path": v("a.py")})
    assert py[0]["content"] == FP.READ_SYSTEM and "Every definition of the file, private ones too" in py[1]["content"]
    assert FP.messages({}, {"fabulac": v("code"), "path": v("a.py"), "name": v("t"), "brief": v("{}"),
                            "atem": v("{}")})[0]["content"] == FP.CODE_SYSTEM
    readme = FP.messages({}, {"fabulac": v("readme"), "path": v("README.md"), "name": v("t"), "brief": v("{}"),
                              "atem": v("{}"), "language": v("html"), "commands": v("no")})[0]["content"]
    assert "the browser and the outside addresses it needs" in readme and "Python" not in readme


def test_what_a_web_file_reaches_elsewhere_is_what_loads_what(built):
    _tmp, f, _runs, _cp = built
    _data, items = fabula_of(f)
    rows = list(items.values())
    # a script sees the modules it imports, and the page that loads it (the controls it works)
    app = {r["id"] for r in WEB.elsewhere(rows, "app.js")}
    assert {"C:interface/store.js.load", "C:interface/store.js.save", "C:setting/store.js.KEY",
            "C:interface/index.html"} <= app
    # a sheet sees the page it styles and the scripts that set classes on it
    css = {r["id"] for r in WEB.elsewhere(rows, "style.css")}
    assert "C:interface/index.html" in css and "C:interface/app.js.addItem" in css
    page = {r["id"] for r in WEB.elsewhere(rows, "index.html")}
    assert {"C:interface/app.js.onSubmit", "C:setting/style.css.--accent"} <= page


def test_a_web_app_is_entailed_back_file_by_file_and_the_rebuilt_folder_surveys_the_same(built, tmp_path):
    tmp, f, _runs, _cp = built
    cp = Scripted(answers())
    t = compile_run(tmp, f, cp)
    assert isinstance(t, T.Trace) and t.landed, t.refusal
    out = t.dir / "outputs" / "code"
    assert sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()) == [
        "CSHORT.md", "README.md", "app.js", "index.html", "store.js", "style.css"]
    lines = (out / "CSHORT.md").read_text().strip().split("\n")
    assert lines[0] == "*a cshort of g.cosm, in HTML, compiled on 2026-11-05 by scripted-1; never run*"
    assert lines[-1] == "Licence of the source: MIT" and "Not rebuilt: LICENSE." in lines
    assert f"No packaging file was written: {WEB.NO_PACKAGING}." in lines
    assert [s for s, _k, _c in cp.sent].count("code") == 4 and [s for s, _k, _c in cp.sent].count("readme") == 1
    rec = next(r for r in t.records if r.get("name") == "entail f as code")
    assert [c["name"] for c in rec["checks"]] == ["parses", "interfaces-present", "files-present", "footer",
                                                  "cases-entailed", "provenance"] and all(c["ok"] for c in rec["checks"])
    # the round trip, as far as rules can hold it: the rebuilt folder, surveyed again, gives the same interfaces,
    # behaviours-by-rule, settings, structures and dependencies as the source's survey did
    again = tmp_path / "tiny-page"
    shutil.copytree(out, again)
    (again / "CSHORT.md").unlink()
    shutil.copy(PAGE / "LICENSE", again / "LICENSE")
    _d2, second = fabula_of(landed(survey(tmp_path), "f"))
    _d1, first = fabula_of(landed(survey(tmp), "f"))
    kinds = ("interface", "behaviour", "setting", "structure", "dependency", "component")

    def told(items: dict) -> dict:
        return {i: {k: v for k, v in it.items() if k not in ("made", "provenance")}
                for i, it in items.items() if it["type"] in kinds}
    assert told(second) == told(first), {i for i in set(first) | set(second) if told(first).get(i) != told(second).get(i)}
    assert len(told(first)) == 21


def test_a_rebuilt_file_its_reader_cannot_read_is_asked_again_alone(built):
    tmp, f, _runs, _cp = built
    cp = Scripted(answers({("code", "app.js"): ["```\nfunction addItem(list, title) {\n```\n", code_answer]}))
    t = compile_run(tmp, f, cp)
    assert isinstance(t, T.Trace) and t.landed, t.refusal
    assert [k for s, k, _c in cp.sent if s == "code"].count("app.js") == 2
    assert [k for s, k, _c in cp.sent if s == "code"].count("store.js") == 1


def test_a_cshort_missing_a_function_or_a_control_is_refused(built):
    tmp, f, _runs, _cp = built
    app = (PAGE / "app.js").read_text().replace("export function addItem(list, title)",
                                                "export function addItem(title, list)")
    page = (PAGE / "index.html").read_text().replace('<button id="clear" type="button">Clear done</button>', "")
    cp = Scripted(answers({("code", "app.js"): [f"```\n{app}```\n"], ("code", "index.html"): [f"```\n{page}```\n"]}))
    t = compile_run(tmp, f, cp)
    assert isinstance(t, T.Trace) and not t.landed
    why = t.refusal.message
    assert "addItem takes (title, list), and the fabulac says (list, title)" in why
    assert "the page has no control clear" in why


def test_the_cshorts_checks_read_each_file_by_its_own_reader():
    from enough.thym import folder as FO

    def folder(texts: dict) -> FO.Folder:
        return CODE.folder_of_texts("x.cshort/", texts)
    items = [{"id": "C:file/a-js", "type": "file", "path": "a.js", "language": "javascript", "holds": "f"},
             {"id": "C:file/s-css", "type": "file", "path": "s.css", "language": "css", "holds": "1 rule"},
             {"id": "C:interface/a.js.f", "type": "interface", "name": "f", "surface": "function",
              "defined-in": "C:file/a-js", "takes": [{"name": "x", "required": True}]}]
    ctx = type("C", (), {"engines": {"syntax": RE.SYNTAX}})()
    good = Value("folder", folder({"a.js": "function f(x) {}\n", "s.css": "a { color: red }\n"}))
    assert WEB.parses(good.payload, good, ctx) == (True, "")
    assert WEB.interfaces_present(good.payload, items, good, ctx) == (True, "")
    bad = Value("folder", folder({"a.js": "class f {}\n", "s.css": "a { color: red\n"}))
    ok, why = WEB.parses(bad.payload, bad, ctx)
    assert not ok and why == "s.css: line 1: a { opened on line 1 is never closed"
    ok, why = WEB.interfaces_present(bad.payload, items, bad, ctx)
    assert not ok and "f is a class, and the fabulac says function" in why
    assert WEB.files_present(folder({"a.js": "x"}), items) == (False, "s.css is missing")


def test_decompile_then_compile_end_to_end_and_every_run_replays_without_the_folder(tmp_path):
    repo = copy_page(tmp_path)
    f, runs = build(tmp_path, repo, Scripted(answers()), upto=4)
    t = run_stage(tmp_path, DECOMPILE, "raise-the-questions",
                  [{"name": "f", "type": "fabula", "path": str(f.relative_to(tmp_path))}],
                  Scripted({("question", "*"): ["questions: []"]}))
    if isinstance(t, T.Trace) and t.landed:
        runs.append(t)
    c = compile_run(tmp_path, f, Scripted(answers()))
    assert isinstance(c, T.Trace) and c.landed, c.refusal
    runs.append(c)
    shutil.rmtree(repo)
    for t in runs:
        again = RUN.replay(t.dir, inputs_root=tmp_path, root=tmp_path / "root", engines=engines())
        assert isinstance(again, T.Trace) and again.replay["identical"], (t.dir.name, getattr(again, "replay", again))


def test_the_shipped_programs_check_and_plan():
    from enough import thym
    from enough.thym import plan as pl
    for name in ("html", "javascript", "css"):
        dec = thym.check_file(REPO / "defaults" / "thym" / f"decompile-{name}.thym")
        com = thym.check_file(REPO / "defaults" / "thym" / f"compile-{name}.thym")
        assert not isinstance(dec, Refusal) and not isinstance(com, Refusal), (name, dec, com)
        p = pl.plan(dec, [{"name": "repo", "type": "folder", "path": str(PAGE)}], program="survey-the-repo")
        assert not isinstance(p, Refusal), (name, p)


def test_now_is_a_day_the_fixture_runs_on():
    """The stage runner's clock (tests/test_thym_code.py) is the day a footer names."""
    from tests.test_thym_code import NOW
    assert NOW == dt.datetime(2026, 11, 5, 12, 0, tzinfo=dt.timezone.utc)


# ---------------------------------------------------------------------------
# The builder's job (enough/fabulac_job.py): the program is the folder's language's
# ---------------------------------------------------------------------------

def test_the_builders_job_builds_and_compiles_a_web_app_with_the_web_programs(tmp_path):
    from enough import fabulac_job as FJ
    from tests.test_fabulac_job import NOW as AT
    from tests.test_fabulac_job import Model, runtime
    project = tmp_path / "project"
    project.mkdir()
    shutil.copytree(PAGE, project / "tiny-page")
    assert FJ.folder_language(project / "tiny-page") == "html"
    out = FJ.run_build(project, project / "tiny-page", mode="model", runtime=runtime(Model(answers())), now=AT)
    assert out["complete"], out
    fab = project / "tiny-page.fabulac.cosm"
    doc = mc.yaml_load(fab.read_text(encoding="utf-8"))
    assert (doc["flavour"], doc["source"]["language"], doc["derived"]["completeness"]) == ("fabulac", "html", "full")
    assert [r["program"] for r in FJ.build_runs(doc)] == list(FJ.STAGES)
    state = FJ.build_state(project, project / "tiny-page")
    assert state["complete"] and state["landed"] == 5
    assert FJ.fabulac_language(fab) == "html"
    done = FJ.run_compile(project, fab, what="code", mode="model", runtime=runtime(Model(answers())), now=AT)
    cshort = project / "tiny-page.cshort-2026-11-05-1200"
    assert done["cshort"] == {"path": "tiny-page.cshort-2026-11-05-1200/", "files": 5}
    assert (cshort / "CSHORT.md").read_text().startswith("*a cshort of tiny-page.fabulac.cosm, in HTML")
    assert (cshort / "index.html").read_text() == (PAGE / "index.html").read_text()
    short, = mc.yaml_load(fab.read_text(encoding="utf-8"))["shorts"]
    assert (short["language"], short["files"], short["order"]) == ("html", 5, "code")


def test_a_folders_language_is_chosen_by_names_alone_and_python_stays_first(tmp_path):
    from enough import fabulac_job as FJ
    d = tmp_path / "mixed"
    (d / "templates").mkdir(parents=True)
    (d / "node_modules" / "lib").mkdir(parents=True)
    (d / "node_modules" / "lib" / "index.js").write_text("x")
    (d / "notes.md").write_text("# n\n")
    assert FJ.folder_language(d) == "python"                      # nothing it reads: the default's program says so
    (d / "templates" / "page.html").write_text("<p>x</p>")
    assert FJ.folder_language(d) == "html"
    (d / "app.py").write_text("x = 1\n")
    assert FJ.folder_language(d) == "python"
    assert FJ.fabulac_language(tmp_path / "none.fabulac.cosm") == "python"
