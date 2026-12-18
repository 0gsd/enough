"""Solution To Problem in the girraph panel (0.9.4, lane PN): the ledger the owner chose at checkpoint B.

A strip of three steps, Map · Options · Chances, over the girraph panel. The page's own draw functions run under node
on what the app's routes really answer (`GET /api/stp`, `GET /api/girraph`) for the bakery (`tests/fixtures/stp/`,
lane SF's, read only), carried through the six states of the mockup by the routes alone (lane ST's): options before
any estimate, estimates partly given, a finished run, an option added after the run, a decision recorded, settled
with its solution. The panel stands on the routes and works out nothing the file does not say: chances, ranges,
what moves them and what is worth asking are the run's; what is missing is the lint's.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from enough import server, stp_ops
from enough.server import create_app

from test_stp_api import _ROUTE, _body
from test_stp_tools import BAKERY, FIX, REL

REPO = Path(__file__).resolve().parent.parent
HTML = (REPO / "enough" / "static" / "index.html").read_text(encoding="utf-8")
EN = json.loads((REPO / "enough/static/i18n/en/ui.json").read_text(encoding="utf-8"))["strings"]
MAP = "plans/bakery.girraph"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not on PATH")
BANNED = ("SIP", "SLURP", "metalog", "target", "choice")


def _fn(name: str) -> str:
    m = re.search(r"\n    (?:async )?function " + re.escape(name) + r"\(", HTML)
    assert m, name
    end = HTML.index("\n    }\n", m.end())
    return HTML[m.start():end + 6]


def _draws() -> str:
    """The panel's pure part: from its header comment to `stpShown` (the wiring after it needs a page)."""
    start = HTML.index("    // ---------- Solution To Problem in the girraph panel (0.9.4, lane PN) ----------")
    end = HTML.index("    // Shown: the strip is on and the panel is at the top girraph", start)
    return HTML[start:end]


def _page(body: str) -> object:
    """Run the draw functions under node, `t` giving the English defaults; `body` prints JSON."""
    js = "const t = (k, d) => d;\n" + _draws() + "\n" + body
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=30)  # type: ignore[list-item]
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(stp_ops, "_clock", lambda: datetime(2026, 12, 17, 18, 30, tzinfo=timezone.utc))

    async def emit(self, event: str, data) -> None:
        return None
    monkeypatch.setattr(server.Session, "emit", emit)


def _project(root: Path, *, whole: bool) -> Path:
    (root / "plans").mkdir(parents=True)
    for name in ("bakery.girraph",) + (("bakery.stp.cosm", "bakery.SIPmath") if whole else ()):
        shutil.copy(FIX / name, root / "plans" / name)
    return root


@pytest.fixture()
def solved(tmp_path: Path):
    app = create_app(_project(tmp_path / "p", whole=True), "http://127.0.0.1:1/v1", supervise=False)
    with TestClient(app) as c:
        yield c


def _answers(c: TestClient) -> tuple[dict | None, dict]:
    r = c.get("/api/stp", params={"path": REL})
    data = r.json() if r.status_code == 200 else None
    return data, c.get("/api/girraph", params={"path": MAP}).json()


def _draw(c: TestClient, step: str, *, ro: bool = False, sel: str = "", form: str = "") -> str:
    data, gmap = _answers(c)
    ui = {"step": step, "ro": ro, "sel": sel, "form": form, "error": "", "busy": False}
    return _page(f"const ix = stpIx({json.dumps(data)}, {json.dumps(gmap)});\n"  # type: ignore[return-value]
                 f"console.log(JSON.stringify(stpBodyHTML(ix, {json.dumps(ui)})));")


def _text(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).replace("&quot;", '"').replace("&amp;", "&")


def _send(c: TestClient, steps: list[tuple[str, dict]]) -> None:
    for name, params in steps:
        r = c.post(f"/api/stp/{_ROUTE[name]}", json={"path": REL, **_body(name, params)})
        assert r.status_code == 200, (name, r.text)


# ---------------------------------------------------------------------------
# The page is wired this way
# ---------------------------------------------------------------------------

def test_the_panel_is_wired_to_the_mode_the_routes_and_the_change_signal():
    enter = _fn("enterGirraphMode")
    assert "async function enterGirraphMode(path, opts)" in enter and "await stpAttach(path, opts);" in enter
    top = _fn("renderGirraphTop")
    assert "stpToolbarSync();" in top and "stpBodyHTML(stpIx(STP.data, STP.map), STP)" in top
    assert "stpConfirmHTML(stpIx(STP.data, STP.map), STP)" in top
    attach = _fn("stpAttach")
    assert "fetch('/api/stp-mode')" in attach and "STP.active = STP.on || !!STP.data;" in attach
    assert "STP.ro = !STP.on;" in attach
    # a missing problem is never asked for (a 404 in the console for every map): the mode says whether any exists
    assert "mode && mode.files" in attach and "/api/girraph/ref-candidates?name=" in attach
    assert "'/api/stp?path='" in _fn("stpLoad")
    # every write goes through lane ST's routes, the person's yes asked before Settle and a drop
    acts = _fn("stpAct") + _fn("stpSubmit")
    for route in ("/api/stp/map", "/api/stp/run", "/api/stp/estimate", "/api/stp/option", "/api/stp/passmark",
                  "/api/stp/link", "/api/stp/decision", "/api/stp/item?path="):
        assert f"'{route}" in acts, route
    assert acts.count("await confirmOverlay(") == 3 and "settle: true, id: ix.decision.id" in acts
    assert "stance: 'given'" in _fn("stpAct")
    # the change signal: the problem or (with the strip on) its map, our own echo skipped, an open form waits
    assert "es.addEventListener('file_changed'" in HTML
    heard = _fn("stpHeard")
    assert "d.sha256 === STP.sha" in heard and "STP.pending = true" in heard
    # a problem file opened in the tree opens its map at Chances
    assert "endsWith('.stp.cosm')) {" in HTML and "void stpOpenProblem(path);" in HTML
    assert "{ stp: path, step: 'chances' }" in _fn("stpOpenProblem")
    # the strip and the stage chip in the toolbar, hidden until stpToolbarSync shows them
    assert '<nav class="gp-steps" id="gp-steps" aria-label="Solution To Problem" data-i18n-aria="stp.steps.aria" hidden>' in HTML
    assert '<span class="gp-stage" id="gp-stage" hidden></span>' in HTML


def test_the_sidebars_mode_line_is_said_in_the_ui_language():
    """Lane PM's `mode-note` rows carry their state in `data-stp-mode`; the page says each one from the catalog,
    after every refresh of the two lists and on a language change, and a change of the mode reads the strip again."""
    routes = (REPO / "enough/routes/paradigm_skills.py").read_text(encoding="utf-8")
    note = routes[routes.index("def _stp_mode_note("):routes.index('@router.get("/api/stp-mode")')]
    states = set(re.findall(r'note, text = "([a-z-]+)"', note))
    assert states == {"on", "small-window", "want-skill", "want-readvisor", "want-both"}
    said = _fn("stpModeNoteText")
    for st in states:
        assert f"case '{st}':" in said, st
    assert "if (window.stpPaintModeNotes) window.stpPaintModeNotes();" in HTML
    assert "if (window.stpPaint) window.stpPaint();" in HTML
    assert "e.target.id !== 'skills-list' && e.target.id !== 'roles-list'" in HTML
    assert "on !== STP.on) void stpRefresh();" in HTML


def test_every_string_is_in_the_catalog_and_none_names_what_the_screen_must_not():
    said = dict(re.findall(r"t\('(stp\.[\w.]+)', '((?:[^'\\]|\\.)*)'\)", HTML))
    assert len(said) > 100
    assert {k: v for k, v in said.items() if EN.get(k) != v} == {}
    assert EN["stp.steps.aria"] == "Solution To Problem"
    for k, v in said.items():
        assert not any(re.search(r"\b" + b + r"\b", v) for b in BANNED), (k, v)
    # the owner's fixed words (checkpoint B)
    assert said["stp.opt.baselineName"] == "As it is"
    assert said["stp.run.rangeKey"].startswith("low · middle · high (")
    assert (said["stp.est.low"], said["stp.est.mid"], said["stp.est.high"]) == ("low", "middle", "high")
    assert (said["stp.est.assumed"], said["stp.est.given"]) == ("assumed", "given")
    assert said["stp.you"] == "you" and said["stp.est.pm"] == "Probability Manager"
    assert said["stp.dec.settle"] == "Settle" and said["stp.run.notYet"] == "Not run yet"
    assert (said["stp.step.map"], said["stp.step.options"], said["stp.step.chances"]) == ("Map", "Options", "Chances")



@needs_node
def test_a_turn_refused_for_a_small_window_is_said_where_the_error_shows():
    """A turn in Solution To Problem mode under a 16k window ends with an `error` of kind `stp_window`: the chat says
    it in the UI language, with the model's window read from the server's sentence, and offers the model window."""
    from enough import prompt as prompt_mod
    listener = HTML[HTML.index("es.addEventListener('error', (e) => {"):]
    listener = listener[:listener.index("\n    });\n")]
    assert "kind === 'stp_window' ? stpWindowRefusalText(message)" in listener
    assert "if (kind === 'stp_window') stpWindowAfterError(conversation.lastElementChild);" in listener
    assert "openModelModal()" in _fn("stpWindowAfterError")
    told = prompt_mod.STP_READVISOR
    server = (f"Solution To Problem needs a model window of 16k tokens or more, and this model's is 8,192. Choose a "
              f"larger window or another model in the model settings, or turn off {told} to talk without the mode.")
    js = ("const t = (k, d) => d;\n" + _fn("stpFill") + _fn("stpWindowRefusalText")
          + f"\nconsole.log(JSON.stringify([stpWindowRefusalText({json.dumps(server)}), stpWindowRefusalText('')]))")
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=30)  # type: ignore[list-item]
    assert r.returncode == 0, r.stderr
    said, bare = json.loads(r.stdout)
    assert said == server
    assert bare.startswith("Solution To Problem needs a model window of 16k tokens or more.") and told in bare

@needs_node
def test_figures_short_names_and_who():
    out = _page("console.log(JSON.stringify([stpFig(0.656, 'share'), stpFig(2.2, 'count'), stpFig(52.6323, 'count'),"
                " stpFig(-17828.2, 'USD'), stpFig(4.5, 'USD'), stpFig(-0.2, 'count'), stpFig(null, 'USD'),"
                " stpShort({name: 'Build direct connections to the ten largest banks'}),"
                " stpShort({name: 'Build direct connections to the ten largest banks', short: 'Direct connections'}),"
                " stpShort({name: 'As it is'}), stpOptName({name: 'Build direct connections to the ten largest banks'}),"
                " stpWho('the person'), stpWho(''), stpWho('probability-manager'), stpWho('the baker'),"
                " stpPathFor('plans/bakery.girraph'), stpKey(0), stpKey(1)]))")
    assert out == ["66%", "2.2", "53", "−17,828", "4.5", "−0.2", "…",
                   "Build direct connections to…", "Direct connections", "As it is",
                   '<span title="Build direct connections to the ten largest banks">Build direct connections to…</span>',
                   "you", "you", "Probability Manager", "the baker", "plans/bakery.stp.cosm", "P", "Q"]


# ---------------------------------------------------------------------------
# The solved bakery: every step, editable and read only
# ---------------------------------------------------------------------------

@needs_node
def test_the_options_step_is_a_table_against_the_map(solved):
    h = _draw(solved, "options")
    txt = _text(h)
    assert 'class="stp-wrap stp-options"' in h and "Confirmed by the baker on 2026-12-17" in txt
    assert "<table class=\"stp-opts\">" in h and "Takes" in txt and "Leaves standing" in txt
    # each option with the position it takes, the supports that come with it and the objection it leaves
    row = h[h.index('data-stp-option="O:option/second-batch"'):h.index('data-stp-option="O:option/bigger-oven"')]
    assert "Bake a second batch at nine" in row and '<span class="stp-id">p2</span>' in row
    assert "➕ The oven is free after six, and a batch takes two hours" in row
    assert "➖ A second baker&#39;s wages" in row or "➖ A second baker's wages, every day of the year" in row
    assert 'data-stp-act="form:opt-rename:O:option/second-batch"' in row and 'data-stp-act="drop:O:option/second-batch"' in row
    assert 'data-stp-act="form:opt-merge:O:option/second-batch"' in row
    # the baseline cannot be dropped: a tag, no actions
    base = h[h.index('data-stp-option="O:option/as-it-is"'):h.index('data-stp-option="O:option/second-batch"')]
    assert 'class="stp-tag base"' in base and "Every chance is compared with this" in base and "data-stp-act" not in base
    # the open issues the estimates answer, and the positions no option takes
    assert "Open issues answered by an estimate" in txt
    assert "q2 How many loaves would people buy if there were enough? → Loaves people would buy" in txt
    assert "Positions no option takes: none" in txt
    assert 'data-stp-act="form:opt-add"' in h
    ro = _draw(solved, "options", ro=True)
    assert "Read only: turn on probability-manager" in ro and "data-stp-act" not in ro


@needs_node
def test_the_chances_step_puts_what_goes_in_beside_what_comes_out(solved):
    h = _draw(solved, "chances")
    txt = _text(h)
    left, right = h.split('<div class="stp-out">', 1)
    # in: passmarks keyed P and Q, the estimates with their marks, the link, the known figures
    assert '<span class="stp-key">P</span><span class="stp-pm-name">The option pays for itself within the year' in left
    assert "<code>gain &gt;= 0</code>" in left
    assert "Estimates 6 of 6 given or assumed" in _text(left)
    wages = left[left.index('<tr class="assumed" data-stp-row="E:estimate/wages"'):]
    wages = wages[:wages.index("</tr>")]
    assert 'class="assumed"' in wages and "under Bake a second batch at nine" in _text(wages)
    assert ">14,000<" in wages and ">18,000<" in wages and ">24,000<" in wages
    assert '<span class="stp-tag assumed">assumed</span> <span class="stp-muted">Probability Manager</span>' in wages
    assert 'data-stp-act="accept:E:estimate/wages"' in wages and 'data-stp-act="form:est:E:estimate/wages"' in wages
    demand = left[left.index('<tr class="given" data-stp-row="E:estimate/demand"'):]
    demand = demand[:demand.index("</tr>")]
    assert '<span class="stp-tag given">given</span> <span class="stp-muted">the baker</span>' in demand
    assert "accept:" not in demand
    assert "⟷ Price of the bigger oven (under Buy a bigger oven) · Extra power" in _text(left)
    assert "move together, medium" in _text(left) and "A bigger oven costs more to buy and more to run." in left
    assert "Known figures" in left and "Loaves the oven bakes in a day now 200" in _text(left)
    # out: Run again with the run's own words, the grid, one option opened, the decision and the solution
    assert 'data-stp-act="run"' in right and "Run again" in right
    assert "1,000 trials, the same for every option · 2026-12-17 · 1 of 6 estimates assumed" in _text(right)
    grid = right[right.index('<table class="stp-grid">'):right.index("</table>")]
    assert _text(grid).split() == (
        "P chance Q chance As it is — 27% Bake a second batch at nine 66% 77% Buy a bigger oven 81% 91%").split()
    assert 'title="not scored: the baseline fixes this measure"' in grid
    # opened: the decision's option, its ranges low · middle · high and what moves them most
    assert '<tr class="sel" data-stp-act="sel:O:option/second-batch" aria-selected="true">' in grid
    detail = _text(right[right.index('class="stp-detail"'):])
    assert "P range: −17,828 · 12,186 · 39,483 USD" in detail and "Q range: 0 · 0 · 57" in detail
    assert "moves it most: Loaves people would buy in a day if there were enough +0.91" in detail
    assert "A second baker's wages for the year −0.18" in detail
    assert "low · middle · high (1 in 10 below, half, 1 in 10 above)" in detail
    # settled: the solution first, then the decision in the person's words
    dec = right[right.index("<h3>Decision · Solution"):]
    assert dec.index('class="stp-solution"') < dec.index("<dl>")
    assert "Solution Bake a second batch at nine Settled by the baker on 2026-12-17" in _text(dec)
    assert "Over As it is, Buy a bigger oven" in _text(dec)
    assert "Wages are a proposal" not in dec and "A second baker's wages for the year : The wages are a proposal" in _text(dec)
    assert "Look again 2027-03" in _text(dec) and "Decided by the baker on 2026-12-17 · Rests on the run of 2026-12-17" in _text(dec)
    assert "data-stp-act=\"settle\"" not in dec
    # another option opened
    oven = _text(_draw(solved, "chances", sel="O:option/bigger-oven"))
    assert "Buy a bigger oven P range: −4,092 · 28,446 · 71,256 USD" in oven
    # read only: nothing to press but the grid's rows
    ro = _draw(solved, "chances", ro=True)
    assert set(re.findall(r'data-stp-act="([a-z]+):?', ro)) == {"sel"}
    assert "1,000 trials, the same for every option" in ro and "Run again" not in ro


@needs_node
def test_the_forms_open_in_place(solved):
    h = _draw(solved, "chances", form="est:E:estimate/wages")
    assert '<form class="stp-form stp-form-est" data-stp-form="estimate" data-of="E:quantity/wages" ' \
           'data-under="O:option/second-batch" data-id="E:estimate/wages">' in h
    assert 'name="low" inputmode="decimal" required value="14000"' in h
    assert "accept:E:estimate/wages" not in h
    h = _draw(solved, "chances", form="pm-edit:E:passmark/pays")
    assert 'data-stp-form="passmark" data-id="E:passmark/pays"' in h and 'value="gain &gt;= 0"' in h
    h = _draw(solved, "options", form="opt-merge:O:option/second-batch")
    merge = h[h.index('data-stp-form="merge"'):]
    assert '<option value="O:option/bigger-oven">Buy a bigger oven</option>' in merge
    assert "O:option/as-it-is" not in merge[:merge.index("</select>")]
    assert 'data-stp-form="link"' in _draw(solved, "chances", form="link-add")


# ---------------------------------------------------------------------------
# The six states, through the routes alone
# ---------------------------------------------------------------------------

@needs_node
def test_the_six_states_from_an_unconfirmed_map_to_the_solution(tmp_path: Path):
    app = create_app(_project(tmp_path / "q", whole=False), "http://127.0.0.1:1/v1", supervise=False)
    with TestClient(app) as c:
        # no file yet: the map is not confirmed, and the mode on offers to confirm it
        h = _draw(c, "options")
        assert "The map is not confirmed yet." in h and 'data-stp-act="confirm"' in h
        assert "No options yet. Confirm the map first." in h
        r = c.post("/api/stp/map", json={"path": REL, "map": "bakery.girraph"})
        assert r.status_code == 200, r.text
        h = _draw(c, "options")
        assert "Confirmed by you on 2026-12-17" in h and "No options yet." in h
        form = _draw(c, "options", form="opt-add")
        assert 'name="name" required value="As it is"' in form and "It cannot be dropped." in form
        assert '<option value="p2">p2 Bake a second batch at 9am, with a baker on a later shift</option>' in form

        # 1 · before any estimates
        _send(c, BAKERY[:19])
        h = _draw(c, "chances")
        assert "Estimates 0 of 5 given or assumed" in _text(h)
        assert _text(h).count("no estimate yet") == 5 and 'data-stp-act="form:est:E:quantity/demand@"' in h
        assert '<button type="button" class="stp-btn primary" data-stp-act="run" disabled>Run</button>' in h
        assert "Cannot run yet: say what passing means with a passmark." in h
        assert "No solution yet: a problem has one when its decision is settled." in h and "Record a decision" not in h

        # 2 · estimates partly given (one assumed, waiting for Accept)
        _send(c, BAKERY[19:23])
        h = _draw(c, "chances")
        assert "Estimates 4 of 6 given or assumed" in _text(h)
        assert 'data-stp-act="accept:E:estimate/wages"' in h
        assert _text(h).count("no estimate yet") == 2
        _send(c, BAKERY[23:28])
        h = _draw(c, "chances")
        assert '<button type="button" class="stp-btn primary" data-stp-act="run">Run</button>' in h

        # 3 · a finished run
        _send(c, BAKERY[28:29])
        h = _draw(c, "chances")
        assert "Run again" in h and "66%" in h and "This run is out of date" not in h
        assert 'data-stp-act="form:dec"' in h and "The decision is yours. The panel never chooses." in h
        form = _draw(c, "chances", form="dec")
        assert 'data-stp-form="decision"' in form and 'placeholder="why, in your words"' in form
        assert '<option value="O:option/second-batch" selected>' in form and "Rests on the run of 2026-12-17" in form

        # 4 · an option added after the run: let in, Not run yet, the run out of date, a new run refused
        r = c.post("/api/stp/option", json={"path": REL, "name": "Ask the mill for a second delivery",
                                             "short": "Second delivery", "summary": "Flour at eight for a later bake.",
                                             "takes": ["map#p2"], "sets": "cost = wages"})
        assert r.status_code == 200, r.text
        oid = r.json()["item"]["id"]
        assert r.json()["item"]["short"] == "Second delivery"
        h = _draw(c, "options")
        new = h[h.index(f'data-stp-option="{oid}" class="is-new">'):]
        assert '<span class="stp-tag notrun">Not run yet</span>' in new[:400] and "(Second delivery)" in new[:400]
        # the grid shows the short, and the route says which options the run has not run
        assert _answers(c)[0]["not_run_yet"] == [oid]
        h = _draw(c, "chances", sel=oid)
        grid = h[h.index('<table class="stp-grid">'):]
        assert f'data-stp-act="sel:{oid}" aria-selected="true"><td><span title="Ask the mill for a second delivery">Second delivery</span></td>' in grid
        h = _draw(c, "chances", sel=oid)
        assert "This run is out of date: an option was added since. Run it again." in h
        assert '<span class="stp-tag notrun">Not run yet</span>' in h
        assert 'data-stp-act="run" disabled>Run again</button>' in h and "Cannot run yet:" in h
        assert 'Nothing gives "Loaves an option adds to a day&#39;s baking"' in h or \
               "Nothing gives &quot;Loaves an option adds to a day's baking&quot; a value under this option yet" in h
        r = c.delete("/api/stp/item", params={"path": REL, "id": oid})
        assert r.status_code == 200, r.text

        # 5 · a decision recorded, not settled
        _send(c, BAKERY[29:30])
        h = _draw(c, "chances")
        assert "Not settled. When you settle it, its option becomes the solution." in h and 'data-stp-act="settle"' in h
        assert 'class="stp-solution"' not in h and "No solution yet" not in h

        # 6 · settled, with its solution
        _send(c, BAKERY[30:31])
        h = _draw(c, "chances")
        assert 'class="stp-solution"' in h and "Settled by the baker on 2026-12-17" in _text(h)
        assert 'data-stp-act="settle"' not in h
        assert "Stage: <b>solved</b>" == _page(
            f"console.log(JSON.stringify(stpStageHTML(stpIx({json.dumps(_answers(c)[0])}, null))))")


# ---------------------------------------------------------------------------
# The two dates (lane XQ): a decision made earlier, and a settling made earlier
# ---------------------------------------------------------------------------

def _sent(body: str) -> list:
    """Run stpSubmit and stpAct under node with the page's helpers stubbed; what they would POST, in order."""
    js = ("const t = (k, d) => d;\nconst sent = [];\n"
          "let STP = { ro: false, busy: false, data: null, map: null, path: 'plans/bakery.stp.cosm' };\n"
          "const ix = { by: { 'S:decision/1': { id: 'S:decision/1', chose: 'O:option/second-batch' },"
          " 'O:option/second-batch': { name: 'Bake a second batch' } }, options: [], run: { id: 'R:run/1' },"
          " decision: { id: 'S:decision/1', chose: 'O:option/second-batch' } };\n"
          "const stpIx = () => ix;\nconst stpPaint = () => {};\n"
          "const stpSend = async (m, url, b) => { sent.push([url, b]); return {}; };\n"
          "class FormData { constructor(f) { this.f = f; } get(k) { return this.f.values[k]; } }\n"
          "let answer = true; const asked = [];\n"
          "const confirmOverlay = async (o) => { asked.push(o); return answer; };\n"
          + _fn("stpFill") + _fn("stpAct") + _fn("stpSubmit") + "\n(async () => {\n" + body
          + "\nconsole.log(JSON.stringify({ sent, asked }));\n})();")
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=30)  # type: ignore[list-item]
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@needs_node
def test_the_decision_form_and_the_settle_dialog_each_take_an_earlier_date(solved):
    data, gmap = _answers(solved)
    form = _page(f"const ix = stpIx({json.dumps(data)}, {json.dumps(gmap)});\n"
                 "console.log(JSON.stringify(stpDecisionFormHTML(ix, '')));")
    assert '<label>Decided on (if earlier)<input name="on" autocomplete="off" placeholder="YYYY-MM-DD, or YYYY-MM">' \
           '</label>' in form
    assert EN["stp.dec.madeOn"] == "Decided on (if earlier)" and EN["stp.dec.settledOn"] == "Settled on (if earlier)"
    # the overlay carries one optional line, hidden unless asked for, and gives back what was typed
    assert '<label class="confirm-field" id="confirm-field" hidden>' in HTML
    assert "fieldEl.hidden = !opts.field;" in _fn("confirmOverlay")
    assert "{ value: document.getElementById('confirm-field-input').value.trim() }" in _fn("_closeConfirm")


@needs_node
def test_a_date_is_sent_only_when_filled():
    dec = {"dataset": {"stpForm": "decision"}, "values": {"chose": "O:option/second-batch", "because": "It pays.",
                                                          "ws": "", "review": "", "on": ""}}
    out = _sent(f"await stpSubmit({json.dumps(dec)});\n"
                f"const d2 = {json.dumps(dec)}; d2.values.on = ' 2017-10 '; await stpSubmit(d2);\n"
                "await stpAct('settle');\n"
                "answer = { value: '' }; await stpAct('settle');\n"
                "answer = { value: '2017-11-02' }; await stpAct('settle');\n"
                "answer = false; await stpAct('settle');")
    sent = out["sent"]
    assert [u for u, _ in sent] == ["/api/stp/decision"] * 5
    assert "on" not in sent[0][1] and sent[1][1]["on"] == "2017-10"
    assert sent[2][1] == {"settle": True, "id": "S:decision/1"} == sent[3][1]
    assert sent[4][1] == {"settle": True, "id": "S:decision/1", "at": "2017-11-02"}
    assert out["asked"][0]["field"] == {"label": "Settled on (if earlier)", "placeholder": "YYYY-MM-DD, or YYYY-MM"}
    assert out["asked"][0]["confirmLabel"] == "Settle"


@needs_node
def test_a_date_the_route_refuses_is_said_where_the_panel_says_refusals(solved):
    r = solved.post("/api/stp/decision", json={"path": REL, "chose": "O:option/second-batch",
                                                "because": "It pays for itself 66% of the time.", "on": "2099-01-02"})
    assert r.status_code == 400
    said = r.json()["detail"]
    assert said == "The decision's date (on) is 2099-01-02, which is after today (2026-12-17): a decision is dated " \
                   "when it was made."
    r = solved.post("/api/stp/decision", json={"path": REL, "chose": "O:option/second-batch",
                                                "because": "It pays for itself 66% of the time."})
    assert r.status_code == 200 and r.json()["item"]["id"] == "S:decision/2"
    r = solved.post("/api/stp/decision", json={"path": REL, "settle": True, "id": "S:decision/2", "at": "2026-11-30"})
    assert r.status_code == 400 and r.json()["detail"] == "The settling's date (at) is 2026-11-30, before " \
                                                          "S:decision/2 was made (2026-12-17)."
    r = solved.post("/api/stp/decision", json={"path": REL, "settle": True, "id": "S:decision/1"})   # lane XR
    assert r.status_code == 400 and "S:decision/1 is already settled" in r.json()["detail"]
    data, gmap = _answers(solved)
    ui = {"step": "chances", "ro": False, "sel": "", "form": "", "error": said, "busy": False}
    h = _page(f"const ix = stpIx({json.dumps(data)}, {json.dumps(gmap)});\n"
              f"console.log(JSON.stringify(stpBodyHTML(ix, {json.dumps(ui)})));")
    assert '<div class="stp-note warn" role="alert">⚠ The decision&#39;s date (on) is 2099-01-02' in h \
        or "<div class=\"stp-note warn\" role=\"alert\">⚠ The decision's date (on) is 2099-01-02" in h


# ---------------------------------------------------------------------------
# An estimate fitted from data (lane PN2): the run's figures, where the data come from, and a range over data asked
# ---------------------------------------------------------------------------

TILL = [180, 205, 230, 244, 250, 258, 271, 300, 322, 349]


def _with_data(tmp_path: Path):
    root = _project(tmp_path / "d", whole=True)
    app = create_app(root, "http://127.0.0.1:1/v1", supervise=False)
    return root, app


@needs_node
def test_an_estimate_fitted_from_data_shows_the_figures_the_run_uses(tmp_path: Path):
    root, app = _with_data(tmp_path)
    with TestClient(app) as c:
        r = c.post("/api/stp/estimate", json={"path": REL, "of": "E:quantity/demand", "data": TILL,
                                               "from": {"source": "The till rolls", "where": "2026, weekdays"}})
        assert r.status_code == 200, r.text
        r = c.post("/api/stp/estimate", json={"path": REL, "of": "E:quantity/wages", "under": "O:option/second-batch",
                                               "data": [14000, 15500, 16000, 17200, 18000, 21000, 23500],
                                               "stance": "given"})
        assert r.status_code == 200, r.text
        data, _ = _answers(c)
        # the route reads the figures the run uses from the library beside the file: its p10, p50 and p90
        lib = json.loads((root / "plans" / "bakery.SIPmath").read_text(encoding="utf-8"))
        meta = {s["name"]: s["metadata"] for s in lib["sips"]}
        items = {i["id"]: i for i in data["items"]}
        demand, wages = items["E:estimate/demand"], items["E:estimate/wages"]
        assert demand["fitted"] == {"low": meta["demand"]["p10"], "mid": meta["demand"]["p50"],
                                    "high": meta["demand"]["p90"]}
        assert wages["fitted"]["mid"] == meta["wages"]["p50"]
        assert demand["stance"] == "observed" and "low" not in demand
        assert "fitted" not in items["E:estimate/extra-oven"]          # a range keeps its own figures
        h = _draw(c, "chances")
    row = h[h.index('data-stp-row="E:estimate/demand"'):]
    row = row[:row.index("</tr>")]
    fig = lambda x: f"{int(x + 0.5):,}"   # noqa: E731  (loaves are a count: whole, as stpFig writes it)
    cells = re.findall(r'<td class="n">([^<]*)</td>', row)
    assert cells == [fig(demand["fitted"][k]) for k in ("low", "mid", "high")] and "…" not in cells
    assert "fitted from 10 figures of data" in _text(row)
    # observed: neither of the two marks, but where its data come from
    assert '<span class="stp-cite">from data: The till rolls (2026, weekdays)</span>' in row
    assert "stp-tag" not in row and "accept:" not in row and 'data-stp-act="form:est:E:estimate/demand"' in row
    wrow = h[h.index('data-stp-row="E:estimate/wages"'):]
    wrow = wrow[:wrow.index("</tr>")]
    assert '<span class="stp-tag given">given</span>' in wrow and "fitted from 7 figures of data" in _text(wrow)
    assert "from data" not in _text(wrow)
    # the form says what a range does to the data
    with TestClient(app) as c:
        form = _draw(c, "chances", form="est:E:estimate/demand")
    assert ('<div class="stp-note warn stp-replaces">These figures are fitted from 10 figures of data. A range saved '
            'here replaces them: enough drops the data and where they come from.</div>') in form


@needs_node
def test_a_range_over_data_is_asked_first_and_not_sent_without_a_yes():
    js = ("const t = (k, d) => d;\nconst sent = [];\n"
          "let STP = { ro: false, busy: false, data: null, map: null, path: 'plans/bakery.stp.cosm' };\n"
          "const ix = { by: { 'E:estimate/demand': { id: 'E:estimate/demand', of: 'E:quantity/demand', data: [1, 2, 3, 4] },"
          " 'E:estimate/extra-oven': { id: 'E:estimate/extra-oven', low: 1, mid: 2, high: 3 } }, options: [] };\n"
          "const stpIx = () => ix;\nconst stpPaint = () => {};\n"
          "const stpSend = async (m, url, b) => { sent.push([url, b]); return {}; };\n"
          "class FormData { constructor(f) { this.f = f; } get(k) { return this.f.values[k]; } }\n"
          "let answer = false; const asked = [];\n"
          "const confirmOverlay = async (o) => { asked.push(o); return answer; };\n"
          + _fn("stpFill") + _fn("stpNum") + _fn("stpFromData") + _fn("stpSubmit") + "\n(async () => {\n"
          "const f = (id, of) => ({ dataset: { stpForm: 'estimate', id, of, under: '' }, values: { low: '200', mid: '250', high: '320' } });\n"
          "await stpSubmit(f('E:estimate/demand', 'E:quantity/demand'));\n"
          "answer = true; await stpSubmit(f('E:estimate/demand', 'E:quantity/demand'));\n"
          "await stpSubmit(f('E:estimate/extra-oven', 'E:quantity/extra'));\n"
          "console.log(JSON.stringify({ sent, asked }));\n})();")
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=30)  # type: ignore[list-item]
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    # asked twice for the estimate with data (no, then yes), never for the one that is a range
    assert [a["message"] for a in out["asked"]] == [
        "Replace the 4 figures of data with this range? enough drops the data and where they come from."] * 2
    assert out["asked"][0]["confirmLabel"] == "Replace"
    assert [b["id"] for _, b in out["sent"]] == ["E:estimate/demand", "E:estimate/extra-oven"]
    assert out["sent"][0][1] == {"of": "E:quantity/demand", "under": "", "low": 200, "mid": 250, "high": 320,
                                 "stance": "given", "id": "E:estimate/demand"}


def test_a_cited_estimate_says_where_its_data_come_from_without_a_new_mark():
    for k in ("stp.est.fromData", "stp.est.fromDataCompany", "stp.est.fromDataUncited", "stp.est.fitted",
              "stp.est.replaceNote", "stp.est.replaceAsk", "stp.est.replace"):
        assert k in EN, k
    js = "".join(_fn(f) for f in ("stpFill", "stpCiteText"))
    out = _page(js + "console.log(JSON.stringify([stpCiteText({ from: { source: 'Census', where: 'table 3' } }),"
                     " stpCiteText({ from: { ref: 'company', field: 'sales' } }), stpCiteText({})]));")
    assert out == ["from data: Census (table 3)", "from data: the company's sales", "from data, not cited"]
    # the two ruled marks stay the only marks
    marks = set(re.findall(r'class="stp-tag (\w+)"', _fn("stpEstTableHTML")))
    assert marks == {"assumed", "given"}


def test_the_strip_and_chances_carry_help_bubbles_that_point_into_chapter_22():
    assert '<span class="mode-help-anchor" id="gp-stp-help" data-help="stp-steps" hidden></span>' in HTML
    assert "document.getElementById('gp-stp-help').hidden = !shown;" in _fn("stpToolbarSync")
    assert "applyHelpBubbles();" in _fn("stpPaint") and "applyHelpBubbles();" in _fn("renderGirraphTop")
    assert "#girraph-mode [data-help]" in HTML[HTML.index("const HELP_ANCHORS"):HTML.index("function applyHelpBubbles")]
    chances = _fn("stpChancesHTML") + _fn("stpDecisionHTML")
    for hid in ("stp-estimates", "stp-run", "stp-decision"):
        assert f'<span class="mode-help-anchor" data-help="{hid}"></span>' in chances, hid
    assert '<span class="mode-help-anchor" data-help="stp-mode"></span>' in _fn("stpPaintModeNotes")
    sections = {"stp-mode": "22.1", "stp-steps": "22.2", "stp-estimates": "22.3", "stp-run": "22.4",
                "stp-decision": "22.5", "fabulaw": "12.12"}
    for lang in ("en", "de", "fr", "es", "ja", "zh"):
        path = REPO / "enough/static" / ("help-docs.md" if lang == "en" else f"i18n/{lang}/help-docs.md")
        text = path.read_text(encoding="utf-8")
        for hid, sec in sections.items():
            body = text[text.index(f"\n## {hid}\n"):]
            body = body[:body.find("\n## ", 5) if "\n## " in body[5:] else len(body)]
            assert re.search(rf"(?<![\d.]){re.escape(sec)}(?![\d.]|\.\d)", body), (lang, hid)
            for word in ("SIP", "SLURP", "metalog", "target", "choice"):
                assert not re.search(rf"\b{word}\b", body), (lang, hid, word)


# ---------------------------------------------------------------------------
# Checkpoint C (lane PN4): Merge asks which position wins (20), `around` on an estimate (22), renames (21)
# ---------------------------------------------------------------------------

def _merge_run(body: str) -> dict:
    """Run stpMerge under node: stpSend answers from `answers` in turn, confirmOverlay with `answer`."""
    js = ("const t = (k, d) => d;\nconst sent = [];\n"
          "let STP = { ro: false, busy: false, data: null, map: null, path: 'plans/bakery.stp.cosm' };\n"
          "const ix = { by: { 'O:option/a': { id: 'O:option/a', name: 'Alpha' }, 'O:option/b': { id: 'O:option/b', name: 'Beta', short: 'B' } },"
          " nodes: { q1: { id: 'q1', label: 'Which oven?' }, p2: { id: 'p2', label: 'Keep it' }, p3: { id: 'p3', label: 'Buy one' },"
          " q4: { id: 'q4', label: 'Who bakes?' }, p5: { id: 'p5', label: 'The baker' }, p6: { id: 'p6', label: 'A second baker' } },"
          " options: [] };\n"
          "const stpIx = () => ix;\nlet answers = []; let answer = false; const asked = [];\n"
          "const stpSend = async (m, url, b) => { sent.push([m, url, b]); return answers.shift(); };\n"
          "const confirmOverlay = async (o) => { asked.push(o); return answer; };\n"
          + "".join(_fn(f) for f in ("stpFill", "stpRef", "stpList", "stpShort", "stpNodeLabel", "stpMergeChoices",
                                     "stpMerge"))
          + "\n(async () => {\n" + body + "\nconsole.log(JSON.stringify({ sent, asked }));\n})();")
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=30)  # type: ignore[list-item]
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


TWO = [{"issue": "map#q1", "positions": {"O:option/a": "map#p2", "O:option/b": "map#p3"}},
       {"issue": "map#q4", "positions": {"O:option/a": "map#p5", "O:option/b": "map#p6"}}]


@needs_node
def test_merge_is_one_call_and_asks_which_position_wins_on_each_issue():
    # the form sends one call to the merge route, not an option update and a delete
    sub = _fn("stpSubmit")
    assert "await stpMerge(id, v('into'));" in sub and "union(" not in sub
    assert "'/api/stp/merge'" in _fn("stpMerge")
    # a 409 with the issues comes back to the caller, not as a refusal sentence
    send = _fn("stpSend")
    assert "r.status === 409 && d && Array.isArray(d.disagree)" in send
    # two issues: one question each, in the map's words, the positions labelled with who takes them; then `wins`
    out = _merge_run(f"answers = [{{ disagree: {json.dumps(TWO)} }}, {{}}];\n"
                     "answer = { choices: { 'map#q1': 'map#p3', 'map#q4': 'map#p5' } };\n"
                     "await stpMerge('O:option/b', 'O:option/a');")
    assert out["sent"] == [["POST", "/api/stp/merge", {"id": "O:option/b", "into": "O:option/a"}],
                           ["POST", "/api/stp/merge", {"id": "O:option/b", "into": "O:option/a",
                                                       "wins": {"map#q1": "map#p3", "map#q4": "map#p5"}}]]
    (ask,) = out["asked"]
    assert ask["title"] == "Merge into Alpha" and ask["confirmLabel"] == "merge"
    assert ask["message"] == EN["stp.opt.mergeNote"]
    assert ask["choices"] == [
        {"name": "map#q1", "legend": "Which oven?: which position does the merged option take?",
         "options": [{"value": "map#p2", "label": "Keep it", "note": "Alpha"},
                     {"value": "map#p3", "label": "Buy one", "note": "B"}]},
        {"name": "map#q4", "legend": "Who bakes?: which position does the merged option take?",
         "options": [{"value": "map#p5", "label": "The baker", "note": "Alpha"},
                     {"value": "map#p6", "label": "A second baker", "note": "B"}]}]
    # cancel: nothing more is sent, and both options are as they were
    out = _merge_run(f"answers = [{{ disagree: {json.dumps(TWO[:1])} }}];\nanswer = false;\n"
                     "await stpMerge('O:option/b', 'O:option/a');")
    assert len(out["sent"]) == 1 and len(out["asked"]) == 1 and len(out["asked"][0]["choices"]) == 1
    # merged at once (no disagreement), or refused for another reason (stpSend said it): no question
    for first in ("{}", "null"):
        out = _merge_run(f"answers = [{first}];\nawait stpMerge('O:option/b', 'O:option/a');")
        assert len(out["sent"]) == 1 and out["asked"] == []
    assert EN["stp.opt.mergeWins"] == "{0}: which position does the merged option take?"


@needs_node
def test_the_merge_question_reads_the_routes_answer_and_the_maps_labels(solved):
    r = solved.post("/api/stp/merge", json={"path": REL, "id": "O:option/second-batch", "into": "O:option/bigger-oven"})
    assert r.status_code == 409
    dis = r.json()["detail"]["disagree"]
    data, gmap = _answers(solved)
    out = _page(f"const ix = stpIx({json.dumps(data)}, {json.dumps(gmap)});\n"
                f"console.log(JSON.stringify(stpMergeChoices(ix, {json.dumps(dis)}, "
                "['O:option/bigger-oven', 'O:option/second-batch'])));")
    assert out == [{"name": "map#q1",
                    "legend": "What should the bakery do about selling out of bread by ten?: which position does the "
                              "merged option take?",
                    "options": [{"value": "map#p3", "label": "Buy a bigger oven", "note": "Buy a bigger oven"},
                                {"value": "map#p2", "label": "Bake a second batch at 9am, with a baker on a later shift",
                                 "note": "Bake a second batch at nine"}]}]
    # the overlay draws them as radio groups with legends, and the confirm button waits for every answer
    assert '<div class="confirm-choices" id="confirm-choices" hidden></div>' in HTML
    over = _fn("confirmOverlay")
    assert "choicesEl.hidden = !qs.length;" in over and "okBtn.disabled = qs.length > 0;" in over
    assert "document.createElement('fieldset')" in over and "document.createElement('legend')" in over
    assert "inp.type = 'radio';" in over
    assert "r({ choices: picked })" in _fn("_closeConfirm")


@needs_node
def test_a_range_proposed_around_one_figure_says_the_figure_and_where_it_comes_from(solved):
    cited = {"source": "Bakers' wage survey", "where": "table 2", "value": 18000}
    r = solved.post("/api/stp/estimate", json={"path": REL, "of": "E:quantity/wages", "under": "O:option/second-batch",
                                                "id": "E:estimate/wages", "low": 14000, "mid": 18000, "high": 24000,
                                                "around": cited})
    assert r.status_code == 200, r.text
    h = _draw(solved, "chances")
    row = h[h.index('data-stp-row="E:estimate/wages"'):]
    row = row[:row.index("</tr>")]
    assert ('<div class="stp-muted small stp-around">proposed around 18,000 USD, from Bakers&#39; wage survey '
            '(table 2)</div>') in row or \
           '<div class="stp-muted small stp-around">proposed around 18,000 USD, from Bakers\' wage survey (table 2)</div>' in row
    assert '<span class="stp-tag assumed">assumed</span>' in row and 'data-stp-act="accept:E:estimate/wages"' in row
    # accepting keeps it
    r = solved.post("/api/stp/estimate", json={"path": REL, "of": "E:quantity/wages", "under": "O:option/second-batch",
                                                "id": "E:estimate/wages", "stance": "given"})
    assert r.status_code == 200 and r.json()["item"]["around"] == cited
    h = _draw(solved, "chances")
    row = h[h.index('data-stp-row="E:estimate/wages"'):]
    row = row[:row.index("</tr>")]
    assert "stp-around" in row and '<span class="stp-tag given">given</span>' in row
    # the change form says it too
    form = _draw(solved, "chances", form="est:E:estimate/wages")
    assert "stp-around" in form[form.index('data-stp-form="estimate"'):]
    # a company's figure, as last read; a published one with no place in it
    js = "".join(_fn(f) for f in ("stpFill", "stpFig", "stpAroundText"))
    out = _page(js + "console.log(JSON.stringify(["
                     "stpAroundText({ around: { ref: 'acme', field: 'sales', read: { value: 1250, etag: 'x', at: '2026-12-18' } } }, { unit: 'count' }),"
                     "stpAroundText({ around: { source: 'Census', value: 0.25 } }, { unit: 'share' }),"
                     "stpAroundText({ low: 1 }, {})]));")
    assert out == ["proposed around 1,250, the company's sales", "proposed around 25%, from Census", ""]
    # no way to type one on the panel: the form takes a low, a middle and a high only
    assert "around" not in _fn("stpSubmit")


def test_renaming_an_option_says_nothing_about_the_run(solved):
    # ruling 21: the route keeps the run current; the panel's own words never said a rename puts it out of date
    r = solved.post("/api/stp/option", json={"path": REL, "id": "O:option/second-batch", "name": "Bake again at nine",
                                             "short": "Again at nine"})
    assert r.status_code == 200, r.text
    data, _ = _answers(solved)
    assert not data["stale"].get("R:run/1") and not data.get("not_run_yet")
    for k, v in EN.items():
        if k.startswith("stp.") and k != "stp.opt.rename":           # the button itself
            assert not re.search(r"renam|short name", v, re.I) or k in ("stp.opt.short",), k
    # the baseline's tag stays "baseline" (ruling 19)
    assert EN["stp.opt.baseline"] == "baseline"
