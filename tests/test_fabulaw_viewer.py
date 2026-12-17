"""The fabulaw in the cosm viewer (0.9.4, lane LWa; the fabulaw design's W4): a `.fabulaw.cosm` opens with its gaps
and conflicts first, a party picker that shows what bears on the party picked, and its ranks in order.

The page's own functions run under node, fed what the app's routes really answer for the lending fixture
(`tests/fixtures/fabulaw/`, LR's, read only): `/api/cosm` for the volume and `/api/fabulaw/bearing` for a party. The
viewer stands on those routes and re-implements none of the reader: bearing, ranking and the residual law are the
server's.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from enough import fabula_tools as FT

REPO = Path(__file__).resolve().parent.parent
HTML = (REPO / "enough" / "static" / "index.html").read_text(encoding="utf-8")
FIX = REPO / "tests" / "fixtures" / "fabulaw"
REL = "law/lending.fabulaw.cosm"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not on PATH")

FNS = ("cosmEsc", "fwIndex", "fwSaid", "fwGo", "fwGoAll", "fwNum", "fwLawMarks", "fwMarksHTML", "fwStateWord",
       "fwSettledWord", "fwBreachHTML", "fwLawHTML", "fwBearingHTML", "fwViewerTopHTML")
CONSTS = ("cosmIsMap", "cosmIsPending", "FW")


def _fn(name: str) -> str:
    m = re.search(r"\n    (?:async )?function " + re.escape(name) + r"\(", HTML)
    assert m, name
    end = HTML.index("\n    }\n", m.end())
    return HTML[m.start():end + 6]


def _const(name: str) -> str:
    m = re.search(r"\n    const " + re.escape(name) + r" = ", HTML)
    assert m, name
    end = HTML.index(";\n", m.end())
    return HTML[m.start():end + 2]


def _page(body: str) -> object:
    """Run the page's functions under node, `t` giving the English defaults; `body` prints JSON."""
    js = ("const t = (k, d) => d;\n" + "".join(_const(c) for c in CONSTS) + "".join(_fn(f) for f in FNS)
          + f"\nconst COSM = {{path: {json.dumps(REL)}}};\n" + body)
    r = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=30)  # type: ignore[list-item]
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.fixture
def project(tmp_path):
    from enough import skeleton
    proj = tmp_path / "project"
    proj.mkdir()
    skeleton.ensure_skeleton(proj)
    (proj / "law").mkdir()
    shutil.copy(FIX / "lending.fabulaw.cosm", proj / REL)
    shutil.copy(FIX / "lending.txt", proj / "law" / "lending.txt")
    return proj


@pytest.fixture
def client(project, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from enough import models
    from enough.server import create_app
    live = tmp_path / "live-models.json"
    live.write_text(json.dumps({"current": "g40-04"}), encoding="utf-8")
    monkeypatch.setattr(models, "LIVE_STATE", live)
    app = create_app(project, "http://127.0.0.1:9", supervise=False)
    with TestClient(app) as c:
        yield c
    FT.configure()


def _top(client) -> str:
    vol = client.get("/api/cosm", params={"path": REL}).json()
    assert vol["refused"] is None and vol["catalog"]["flavour"] == "fabulaw"
    return _page(f"const data = {json.dumps(vol)};\nconsole.log(JSON.stringify(fwViewerTopHTML(data)));")  # type: ignore[return-value]


def _bearing(client, party: str, reaches: list[str] | None = None) -> tuple[dict, str]:
    vol = client.get("/api/cosm", params={"path": REL}).json()
    b = client.get("/api/fabulaw/bearing", params={"path": REL, "party": party, "reach": reaches or []}).json()
    html = _page(f"const data = {json.dumps(vol)};\nFW.party = {json.dumps(b['party'])}; FW.data = {json.dumps(b)};\n"
                 "console.log(JSON.stringify(fwBearingHTML(fwIndex(data))));")
    return b, html  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# The page is wired to open a fabulaw this way
# ---------------------------------------------------------------------------

def test_the_viewer_draws_a_fabulaws_top_and_asks_the_bearing_route():
    body = _fn("cosmBodyHTML")
    assert "flavour === 'fabulaw') h += fwViewerTopHTML(data)" in body
    pick = _fn("fwPick")
    assert "'/api/fabulaw/bearing?path='" in pick and "'&reach='" in pick and "'&party='" in pick
    # the party select and the reach boxes are heard by the cosm body, and a language change draws the top again
    assert "e.target.closest('[data-fw-party], [data-fw-reach]')" in HTML and "void fwPick()" in HTML
    assert "['fabulam', 'fabulaw'].includes((COSM.data.catalog || {}).flavour)" in HTML
    # every string the viewer shows is in the English catalog, word for word
    en = json.loads((REPO / "enough/static/i18n/en/ui.json").read_text(encoding="utf-8"))["strings"]
    said = dict(re.findall(r"t\('(fw\.[\w.]+)', '((?:[^'\\]|\\.)*)'\)", HTML))
    assert len(said) > 40 and all(en.get(k) == v for k, v in said.items())


# ---------------------------------------------------------------------------
# The top: gaps and conflicts first, the picker, the ranks in order
# ---------------------------------------------------------------------------

@needs_node
def test_the_top_puts_gaps_and_conflicts_first_then_the_picker_then_the_ranks(client):
    top = _top(client)
    assert top.startswith('<section class="fm-top fw-top" aria-label="the fabulaw at a glance">')
    assert "a fabulaw: the laws of one continuity" in top
    assert "The lending of books by one invented library to its patrons, from a loan to its return." in top
    assert "its clock: A loan is counted in days." in top
    # the catalog's counts, as written, never counted by the page
    assert ("15 laws in 3 ranks: 2 residual, 1 supplied, 1 ruled · 3 parties · 3 gaps, 1 open · 1 conflicts, 1 open"
            " · 2 worked cases · 3 questions, 2 open") in top
    gaps = top.index("gaps: what the canon leaves unsaid, open first")
    conflicts = top.index("conflicts, unsettled first")
    picker = top.index("what bears on a party")
    ranks = top.index("the ranks, in order: a lower number prevails")
    assert gaps < conflicts < picker < ranks
    # the gaps, open first, then supplied, then ruled; each with what it falls to meanwhile and what closed it
    order = [top.index(f'data-go="P:gap/{g}"') for g in ("renewals", "lost-books", "cards")]
    assert order == sorted(order)
    assert '<li data-fw-state="open">' in top and '<span class="fw-state">open</span>' in top
    assert 'meanwhile it falls to: <a href="#" class="fm-go" data-go="C:law/patron-residual">' in top
    assert 'closed by: <a href="#" class="fm-go" data-go="C:law/lost-book">' in top
    assert 'asked: <a href="#" class="fm-go" data-go="D:question/renewals">' in top
    assert 'data-go="D:question/renewals">Can a loan be renewed?</a>' in top     # a question by what it asks
    # the conflict: not settled, between its two laws, asked
    assert '<li data-fw-settled="no">' in top and '<span class="fw-state">not settled</span>' in top
    assert 'between: <a href="#" class="fm-go" data-go="C:law/quiet">' in top
    assert "when: a patron needs the librarian while in the reading room" in top
    # the picker: every party, every reach, and the hint until a party is picked
    assert '<select class="cosm-lens fw-party" data-fw-party aria-label="a party"><option value="">choose a party…</option>' in top
    for p in ("patron", "child", "librarian"):
        assert f'<option value="C:party/{p}">' in top
    for r in ("building", "reading-room", "desk"):
        assert f'<input type="checkbox" data-fw-reach value="C:reach/{r}">' in top
    assert "choose a party to see every law that bears on it, by rank, with its residual law last" in top
    # the ranks by number, each saying whether it can be broken, with its laws folded under it
    r1, r2, r3 = (top.index(f"rank {n} · ") for n in (1, 2, 3))
    assert ranks < r1 < r2 < r3
    assert top.index('data-go="C:rank/charter"') < top.index('data-go="C:rank/rules"') < top.index('data-go="C:rank/custom"')
    assert "cannot be broken" in top and "can be broken" in top
    assert '<details class="fw-rank-laws"><summary>' in top
    # a supplied law is marked so, and a law given by ruling too
    lost = top[top.index('<li><a href="#" class="fm-go" data-go="C:law/lost-book">'):]
    assert lost[:lost.index("</li>")].endswith('<code>must</code> · <span class="fw-mark">SUPPLIED</span>')
    card = top[top.index('<li><a href="#" class="fm-go" data-go="C:law/card-needed">'):]
    assert '<span class="fw-mark">RULED</span>' in card[:card.index("</li>")]
    for mark in ("✓", "✔", "verified", "badge", "cosm-ok"):
        assert mark not in top, mark


# ---------------------------------------------------------------------------
# What bears on a party: the server's answer, drawn by rank, the residual law last
# ---------------------------------------------------------------------------

@needs_node
def test_the_bearing_of_a_party_is_drawn_by_rank_with_its_residual_law_last(client):
    b, html = _bearing(client, "C:party/patron")
    ids = [e["id"] for e in b["laws"]]
    assert ids and b["residual"]["id"] == "C:law/patron-residual"
    assert f"{len(ids)} laws bear on Patron, by rank" in html
    # every law the server gave, in the server's order, and the residual law after them all, apart
    at = [html.index(f'data-go="{i}"') for i in ids]
    assert at == sorted(at)
    res = html.index("its residual law: what holds when no other law speaks")
    assert at[-1] < res < html.index('data-go="C:law/patron-residual"')
    # one heading per rank, in rank order
    heads = re.findall(r'<div class="thym-sec-h dict-sc fw-rank-h">rank (\d+) · ', html)
    assert heads == sorted(heads, key=int) and len(heads) == len(set(heads))
    # each law with its breach, its exceptions and what names it
    assert "on breach: the patron is asked to leave" in html
    assert "on breach: not said yet: What follows when a lost book is not paid for?" in html
    assert 'gaps near it: <a href="#" class="fm-go" data-go="P:gap/' in html
    assert 'conflicts that name it: <a href="#" class="fm-go" data-go="P:conflict/quiet-or-help">' in html
    assert 'worked cases: <a href="#" class="fm-go" data-go="P:case/' in html
    assert "bound also as:" not in html


@needs_node
def test_a_child_is_bound_as_a_patron_too_and_a_reach_narrows(client):
    b, html = _bearing(client, "child")
    assert b["party"] == "C:party/child" and "C:party/patron" in b["kin"]
    assert 'bound also as: <a href="#" class="fm-go" data-go="C:party/patron">Patron</a>' in html
    # the child names no residual law of its own and falls to the patron's (LR's reading, for the owner's ruling)
    assert 'data-go="C:law/patron-residual"' in html[html.index("its residual law"):]
    # asking about the building alone does not pull in the reading room's quiet; asking about the room does
    _b, building = _bearing(client, "patron", ["building"])
    _b, room = _bearing(client, "patron", ["reading-room"])
    assert 'data-go="C:law/quiet"' not in building and 'data-go="C:law/quiet"' in room
    assert "where and when, with what lies within:" in room


@needs_node
def test_the_bearing_box_says_when_it_waits_and_when_the_server_refuses():
    out = _page("const items = new Map();\n"
                "const said = [];\n"
                "said.push(fwBearingHTML(items));\n"
                "Object.assign(FW, {party: 'C:party/patron', busy: true}); said.push(fwBearingHTML(items));\n"
                "Object.assign(FW, {busy: false, error: 'no party named visitor'}); said.push(fwBearingHTML(items));\n"
                "console.log(JSON.stringify(said));")
    hint, wait, refused = out  # type: ignore[misc]
    assert "choose a party to see every law" in hint
    assert "reading…" in wait
    assert "couldn’t read what bears on this party: no party named visitor" in refused


@needs_node
def test_a_fabulaw_with_no_counts_is_not_counted_by_the_page_and_says_what_it_lacks():
    data = {"catalog": {"flavour": "fabulaw"}, "modules": []}
    top = _page(f"console.log(JSON.stringify(fwViewerTopHTML({json.dumps(data)})));")
    assert "no counts in the file yet: the check says what to write" in top  # type: ignore[operator]
    assert "no gaps are recorded" in top and "no conflicts are recorded" in top  # type: ignore[operator]
    assert "data-fw-party" not in top  # type: ignore[operator]
