"""The scaffold's undo edges (0.9.2, lane S, tracker `scaffold-undo-edges`), the server part.

- After an undo or a redo, a readvisor's plec (and `as`) does not read as the person's. Every batch over HTTP is the
  page's (`ui`) and names no author; the server answers from its own record of who wrote each box's plec and `as`
  (`composure._note_authors` / `_restore_authors`). A page can only send words: they read as the readvisor's only
  when they are the words the readvisor wrote on that same box.
- A carried lock keeps its own time: a locked state brought in keeps `locked` as the file says.
- The server clamp (the owner: "Clamp on load too"): a box is kept on its frame by an op that moves or resizes it,
  and when a scaffold is read; the read says how many (`clamped`) and does not write the file.
- A box's `as` the person set is kept through a readvisor's plectrum update (the owner: "Keep the person's `as`").
- Undo restores the plectrum beside the composure: the bring's reply carries it before and after, and
  `POST /api/composure/scaffold/plectrum` puts either back.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from enough import broker
from enough import composure as C
from enough import scaffolder as SC
from enough.server import create_app

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scaffold_fixtures as F  # noqa: E402

DECK_REL = "rness/io/composure/a-garden-on-mill-lane.comp"
FRESH_REL = "rness/io/composure/fresh.comp"


@pytest.fixture()
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    (home / "enough" / "config").mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("HOME", str(home))
    for var, rel in (("ENOUGH_PROJECTS_STATE", "state/projects.json"),
                     ("ENOUGH_CANON_ROOT", "cacheawl"),
                     ("ENOUGH_INFOWORLD_ROOT", "no-infoworld"),
                     ("ENOUGH_WIKISINK_CONFIG", "wikisink.json"),
                     ("ENOUGH_UI_CONFIG", "ui.json")):
        monkeypatch.setenv(var, str(tmp_path / rel))
    monkeypatch.setattr(broker, "CONFIG_PATH", home / "enough" / "config" / "broker.json")
    proj = tmp_path / "project"
    (proj / "rness" / "io" / "composure").mkdir(parents=True)
    return proj


@pytest.fixture()
def client(project: Path):
    app = create_app(project, "http://127.0.0.1:1/v1", supervise=False)
    with TestClient(app, headers={"X-Enough-Api": "1"}) as c:
        yield c


@pytest.fixture()
def deck(project: Path) -> Path:
    return F.deck(project)


def _ops(client: TestClient, rel: str, ops: list[dict]) -> dict:
    r = client.post("/api/composure/ops", json={"path": rel, "base_rev": None, "ops": ops})
    assert r.status_code == 200, r.text
    return r.json()


def _state(client: TestClient, rel: str) -> str:
    r = client.get("/api/composure/scaffold/state", params={"path": rel})
    assert r.status_code == 200, r.text
    return r.json()["text"]


def _fresh(client: TestClient) -> None:
    r = client.post("/api/composure/ops", json={
        "path": FRESH_REL, "base_rev": 0, "create": True, "form": "scaffold", "title": "Fresh",
        "ops": [{"op": "set_meta", "title": "Fresh"}]})
    assert r.status_code == 200, r.text


def _box(path: Path, pid: str) -> C.Module:
    m = C.load(path).module(SC.module_id(pid))
    assert m is not None
    return m


# ---------------------------------------------------------------------------
# 1. Who wrote a plec, after an undo or a redo
# ---------------------------------------------------------------------------

def test_undo_and_redo_of_a_bring_keep_the_readvisors_plecs_the_readvisors(client: TestClient, deck: Path,
                                                                          project: Path):
    text = _state(client, DECK_REL)
    _fresh(client)
    r = client.post("/api/composure/scaffold/state/in", json={"path": FRESH_REL, "text": text, "apply": True})
    assert r.status_code == 200, r.text
    done = r.json()
    fresh = project / FRESH_REL
    assert _box(fresh, "cover-title").plec_by == "readvisor"
    _ops(client, FRESH_REL, done["undo"])
    assert C.load(fresh).module(SC.module_id("cover-title")) is None
    _ops(client, FRESH_REL, done["ops"])
    # the redo is the page's batch (`ui`), and the plecs it puts back are still the readvisor's
    S = SC.state_module()
    again = S.loads(_state(client, FRESH_REL))
    first = S.loads(text)
    assert [b["plec_by"] for b in again.boxes()] == [b["plec_by"] for b in first.boxes()]
    assert "readvisor" in {b["plec_by"] for b in again.boxes()}


def test_an_undone_delete_brings_back_the_readvisors_plec_as_the_readvisors(client: TestClient, deck: Path):
    m = _box(deck, "plot-headline")
    assert m.plec and m.plec_by == "readvisor"
    restore = {"op": "add_module", "type": C.BOX, "id": m.id, "frame": m.frame, "title": m.title,
               "kind": m.kind or "text", "as": m.as_, "plec": m.plec, "target": m.target,
               "x": m.x, "y": m.y, "w": m.w, "h": m.h, "rich": m.pages[0].rich}
    _ops(client, DECK_REL, [{"op": "remove_module", "id": m.id}])
    _ops(client, DECK_REL, [restore])
    back = _box(deck, "plot-headline")
    assert back.plec == m.plec and back.plec_by == "readvisor"
    assert back.as_ == m.as_ and back.as_by == "readvisor"


def test_the_persons_own_plec_undone_gives_the_readvisors_back_and_redo_the_persons(client: TestClient,
                                                                                   deck: Path):
    m = _box(deck, "plot-headline")
    _ops(client, DECK_REL, [{"op": "update_module", "id": m.id, "plec": "[my own brief]"}])
    assert _box(deck, "plot-headline").plec_by == "person"
    _ops(client, DECK_REL, [{"op": "update_module", "id": m.id, "plec": m.plec}])      # undo
    assert _box(deck, "plot-headline").plec_by == "readvisor"
    _ops(client, DECK_REL, [{"op": "update_module", "id": m.id, "plec": "[my own brief]"}])  # redo
    assert _box(deck, "plot-headline").plec_by == "person"


def test_a_page_cannot_make_its_own_words_read_as_the_readvisors(client: TestClient, deck: Path):
    m = _box(deck, "plot-headline")
    # new words on the box are the person's, whatever the body says
    _ops(client, DECK_REL, [{"op": "update_module", "id": m.id, "plec": "[a brief the page made up]"}])
    assert _box(deck, "plot-headline").plec_by == "person"
    for key in ("plec_by", "as_by"):
        r = client.post("/api/composure/ops", json={"path": DECK_REL, "base_rev": None, "ops": [
            {"op": "update_module", "id": m.id, key: "readvisor"}]})
        assert r.status_code == 400 and key in r.text
    r = client.post("/api/composure/ops", json={"path": DECK_REL, "base_rev": None, "source": "readvisor",
                                                "ops": [{"op": "update_module", "id": m.id, "plec": "[x]"}]})
    assert r.status_code == 403
    # the readvisor's words on ANOTHER box do not carry its name here
    other = _box(deck, "gets-headline")
    _ops(client, DECK_REL, [{"op": "update_module", "id": m.id, "plec": other.plec}])
    assert _box(deck, "plot-headline").plec_by == "person"


# ---------------------------------------------------------------------------
# 2. A carried lock keeps its own time
# ---------------------------------------------------------------------------

def test_a_locked_state_keeps_the_time_it_was_locked(client: TestClient, deck: Path, project: Path):
    C.apply_ops(deck, None, [{"op": "lock_scaffold", "empty": C.empty_boxes(C.load(deck))}], source="ui")
    text = re.sub(r"(?m)^locked: .*$", "locked: 2026-01-02T03:04:05Z", _state(client, DECK_REL))
    assert "locked: 2026-01-02T03:04:05Z" in text
    _fresh(client)
    r = client.post("/api/composure/scaffold/state/in", json={"path": FRESH_REL, "text": text, "apply": True})
    assert r.status_code == 200, r.text
    lock = (C.load(project / FRESH_REL).scaffold or {})["locked"]
    assert lock["at"] == "2026-01-02T03:04:05Z" and lock["by"] == "ui"


def test_the_page_cannot_set_a_locks_time(client: TestClient, deck: Path):
    _ops(client, DECK_REL, [{"op": "lock_scaffold", "empty": C.empty_boxes(C.load(deck)),
                             "at": "2000-01-01T00:00:00Z"}])
    assert C.load(deck).scaffold["locked"]["at"] != "2000-01-01T00:00:00Z"


# ---------------------------------------------------------------------------
# 3. The server clamp
# ---------------------------------------------------------------------------

def _frame(path: Path, m: C.Module) -> C.Module:
    f = C.load(path).module(m.frame)
    assert f is not None and f.type == C.FRAME
    return f


def test_a_move_past_the_frame_stops_at_its_edge(deck: Path):
    m = _box(deck, "plot-headline")
    f = _frame(deck, m)
    res = C.apply_ops(deck, None, [{"op": "update_module", "id": m.id, "x": f.x + 9000, "y": f.y - 9000}],
                      source="readvisor")
    b = _box(deck, "plot-headline")
    assert (b.x, b.y) == (round(f.x + f.w - m.w, 2), f.y) and (b.w, b.h) == (m.w, m.h)
    assert m.id in res.changed


def test_a_resize_grows_only_to_the_frames_edge_and_may_always_shrink(deck: Path):
    m = _box(deck, "plot-headline")
    f = _frame(deck, m)
    C.apply_ops(deck, None, [{"op": "update_module", "id": m.id, "w": m.w + 9000}], source="ui")
    b = _box(deck, "plot-headline")
    assert b.x == m.x and b.w == round(f.x + f.w - m.x, 2)
    # the west handle: the right edge stays, the left stops at the frame
    right = b.x + b.w
    C.apply_ops(deck, None, [{"op": "update_module", "id": m.id, "x": b.x - 9000, "w": b.w + 9000}], source="ui")
    b = _box(deck, "plot-headline")
    assert b.x == f.x and round(b.x + b.w, 2) == round(right, 2)
    C.apply_ops(deck, None, [{"op": "update_module", "id": m.id, "w": 120}], source="ui")
    assert _box(deck, "plot-headline").w == 120


def _hand_edit(path: Path, mid: str, **attrs: str) -> None:
    text = path.read_text(encoding="utf-8")
    start = text.index(f'data-id="{mid}"')
    end = text.index(">", start)
    head = text[start:end]
    for k, v in attrs.items():
        head = re.sub(rf'data-{k}="[^"]*"', f'data-{k}="{v}"', head)
    path.write_text(text[:start] + head + text[end:], encoding="utf-8")


def test_a_box_outside_its_frame_is_brought_inside_on_open_and_told_once(client: TestClient, deck: Path):
    m = _box(deck, "plot-headline")
    f = _frame(deck, m)
    _hand_edit(deck, m.id, x=str(f.x + 50000), y=str(f.y + 50000))
    on_disk = deck.read_bytes()
    r = client.get("/api/composure", params={"path": DECK_REL})
    model = r.json()["model"]
    assert model["clamped"] == 1
    got = next(x for x in model["modules"] if x["id"] == m.id)
    assert (got["x"], got["y"]) == (round(f.x + f.w - m.w, 2), round(f.y + f.h - m.h, 2))
    assert deck.read_bytes() == on_disk  # a read never writes
    # the next batch writes the clamped place and names the box as changed
    out = _ops(client, DECK_REL, [{"op": "set_meta", "title": "A garden on Mill Lane"}])
    assert m.id in out["changed"]
    assert client.get("/api/composure", params={"path": DECK_REL}).json()["model"]["clamped"] == 0
    assert _box(deck, "plot-headline").x == got["x"]


def test_an_old_box_wider_than_its_frame_sits_at_its_left_and_keeps_its_size(deck: Path):
    m = _box(deck, "plot-headline")
    f = _frame(deck, m)
    _hand_edit(deck, m.id, x=str(f.x - 7000), w=str(f.w + 500))
    comp = C.load(deck)
    b = comp.module(m.id)
    assert comp.clamped == [m.id] and b.x == f.x and b.w == f.w + 500
    assert any("brought inside" in w for w in comp.warnings)


def test_a_locked_scaffold_is_never_clamped(deck: Path):
    m = _box(deck, "plot-headline")
    f = _frame(deck, m)
    C.apply_ops(deck, None, [{"op": "lock_scaffold", "empty": C.empty_boxes(C.load(deck))}], source="ui")
    _hand_edit(deck, m.id, x=str(f.x + 50000))
    comp = C.load(deck)
    assert comp.clamped == [] and comp.module(m.id).x == f.x + 50000


# ---------------------------------------------------------------------------
# 4. The person's `as`
# ---------------------------------------------------------------------------

def _rerun_plectrum(path: Path) -> SC.Plan:
    model = SC.side_plectrum(path)
    plan = SC.plectrum_ops(model, C.load(path))
    if plan.ops:
        C.apply_ops(path, None, plan.ops, source="readvisor")
    return plan


def test_an_as_the_person_set_stays_through_the_readvisors_plectrum(client: TestClient, deck: Path):
    m = _box(deck, "plot-headline")
    assert m.as_by == "readvisor"
    _ops(client, DECK_REL, [{"op": "update_module", "id": m.id, "as": "quote"}])
    assert (_box(deck, "plot-headline").as_, _box(deck, "plot-headline").as_by) == ("quote", "person")
    plan = _rerun_plectrum(deck)
    assert m.title in plan.kept_as
    assert _box(deck, "plot-headline").as_ == "quote"
    assert 'data-as-by="person"' in deck.read_text(encoding="utf-8")
    # undo of the person's change gives the plectrum's `as` back as the readvisor's
    _ops(client, DECK_REL, [{"op": "update_module", "id": m.id, "as": m.as_}])
    assert (_box(deck, "plot-headline").as_, _box(deck, "plot-headline").as_by) == (m.as_, "readvisor")


def test_an_old_files_as_has_no_author_and_follows_the_plectrum(deck: Path):
    m = _box(deck, "plot-headline")
    C.apply_ops(deck, None, [{"op": "update_module", "id": m.id, "as": "quote"}], source="ui")
    text = deck.read_text(encoding="utf-8").replace(' data-as-by="person"', "").replace(
        ' data-as-by="readvisor"', "")
    deck.write_text(text, encoding="utf-8")
    assert _box(deck, "plot-headline").as_by == ""
    plan = _rerun_plectrum(deck)
    assert plan.kept_as == []
    assert _box(deck, "plot-headline").as_ == m.as_


def test_an_as_brought_from_a_state_file_reads_as_nobodys(client: TestClient, deck: Path, project: Path):
    text = _state(client, DECK_REL)
    _fresh(client)
    r = client.post("/api/composure/scaffold/state/in", json={"path": FRESH_REL, "text": text, "apply": True})
    assert r.status_code == 200, r.text
    b = _box(project / FRESH_REL, "plot-headline")
    assert b.as_ and b.as_by == ""


# ---------------------------------------------------------------------------
# 5. The plectrum beside the composure, undone and redone
# ---------------------------------------------------------------------------

def test_the_bring_carries_the_plectrum_before_and_after_and_the_page_can_put_either_back(
        client: TestClient, deck: Path, project: Path):
    text = _state(client, DECK_REL)
    _fresh(client)
    fresh = project / FRESH_REL
    side = SC.plectrum_path(fresh)
    assert not side.exists()
    r = client.post("/api/composure/scaffold/state/in", json={"path": FRESH_REL, "text": text, "apply": True})
    done = r.json()
    assert done["plectrum"]["before"] is None and done["plectrum"]["after"] == side.read_text(encoding="utf-8")
    # undo: there was none, so it goes
    r = client.post("/api/composure/scaffold/plectrum", json={"path": FRESH_REL, "text": None})
    assert r.status_code == 200 and r.json()["written"] is False and not side.exists()
    # redo: the state's plectrum again
    r = client.post("/api/composure/scaffold/plectrum", json={"path": FRESH_REL, "text": done["plectrum"]["after"]})
    assert r.status_code == 200 and r.json()["written"] is True
    assert side.read_text(encoding="utf-8") == done["plectrum"]["after"]
    assert r.json()["path"].endswith(".plectrum.md")


def test_the_plectrum_door_takes_only_a_plectrum(client: TestClient, deck: Path):
    side = SC.plectrum_path(deck)
    before = side.read_bytes()
    for bad in (_state(client, DECK_REL), "not a plectrum at all", 7):
        r = client.post("/api/composure/scaffold/plectrum", json={"path": DECK_REL, "text": bad})
        assert r.status_code == 400, r.text
    r = client.post("/api/composure/scaffold/plectrum", json={"path": "rness/io/composure/none.comp",
                                                             "text": None})
    assert r.status_code == 404
    assert side.read_bytes() == before
