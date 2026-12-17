"""enough's route guards (0.9, pins section 5): the Origin gate on every route that changes state, the promise header
on the older model-run routes, a page save through a link to a shared file making the project's own copy, and the
composure door setting a batch's source itself."""
from __future__ import annotations

import inspect
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from enough import api_promise as P
from enough import composure as C
from enough import fabula_tools as FT
from enough import models, skeleton
from enough import origin_gate as G
from enough.routes import files as RF
from enough.server import create_app

PORT = 3456
FOREIGN = ("https://evil.example", "http://127.0.0.1:5173", "http://localhost:8080", "null",
           "http://127.0.0.1.evil.example:3456", "http://192.168.1.4:3456")
OWN = ("http://127.0.0.1:3456", "http://localhost:3456", "http://[::1]:3456", "http://testserver",
       "tauri://localhost", "http://tauri.localhost", "https://tauri.localhost")


def _make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, home: bool = False):
    live = tmp_path / "live-models.json"
    live.write_text(json.dumps({"current": "g40-04"}), encoding="utf-8")
    monkeypatch.setattr(models, "LIVE_STATE", live)
    proj = tmp_path / ("home-dir" if home else "project")
    proj.mkdir()
    if not home:
        skeleton.ensure_skeleton(proj)
    return create_app(proj, "http://127.0.0.1:9", supervise=False, home=home, port=PORT), proj


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, _ = _make(tmp_path, monkeypatch)
    yield a
    FT.configure()


@pytest.fixture
def home_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, _ = _make(tmp_path, monkeypatch, home=True)
    yield a


def _state_changing(app) -> list[tuple[str, str, str]]:
    """(method, path with its parameters filled, module) for every registered route that changes state."""
    out = []
    for r in app.router.routes:
        for m in sorted(getattr(r, "methods", None) or ()):
            path = getattr(r, "path", "")
            if not G.guarded(m, path):
                continue
            ep = getattr(r, "endpoint", None)
            mod = inspect.getmodule(ep).__name__ if ep else "?"
            out.append((m, re.sub(r"\{[^}]+\}", "x", path), mod))
    return out


# ---------------------------------------------------------------- 1. the Origin gate

def test_own_origins_and_foreign_ones_by_the_rule():
    server = ("127.0.0.1", PORT)
    for o in OWN[:3] + OWN[4:]:
        assert G.own_origin(o, server), o
    assert G.own_origin("http://testserver", ("testserver", 80))
    for o in FOREIGN:
        assert not G.own_origin(o, server), o
    # The port is the socket's, or the one the app was made for: never one a page names.
    assert not G.own_origin("http://127.0.0.1:3457", server)
    assert G.own_origin("http://127.0.0.1:4000", ("testserver", 80), port=4000)


def test_what_is_guarded():
    for m in ("POST", "PUT", "PATCH", "DELETE"):
        assert G.guarded(m, "/api/anything")
    assert not G.guarded("GET", "/api/stream") and not G.guarded("GET", "/static/index.html")
    # A HEAD runs the GET's handler, so a HEAD of a GET that changes state is guarded as the GET is.
    assert G.guarded("HEAD", "/api/reset") and not G.guarded("HEAD", "/api/project")
    assert not G.guarded("OPTIONS", "/api/chat")
    for p in ("/api/reset", "/api/update-enough", "/api/reveal"):
        assert G.guarded("GET", p)


def test_every_state_changing_route_refuses_a_foreign_origin(app, home_app):
    """The sweep: every registered route that changes state, in project mode and in home mode, every route module."""
    for a in (app, home_app):
        routes = _state_changing(a)
        assert len(routes) > 100 if a is app else routes
        with TestClient(a) as c:
            for method, path, mod in routes:
                for origin in ("https://evil.example", "null"):
                    got = c.request(method, path, headers={"Origin": origin, P.HEADER: "1"})
                    assert got.status_code == 403, (method, path, mod, got.status_code)
                    assert got.json()["detail"] == G.REFUSED.format(origin=origin), (method, path)


def test_the_sweep_reaches_every_route_module(app):
    mods = {mod for _m, _p, mod in _state_changing(app)}
    for want in ("enough.allograph_api", "enough.composure_api", "enough.council_api", "enough.dialectic_api",
                 "enough.dictionary_api", "enough.fabulac_job", "enough.fabulap_job", "enough.thym_api",
                 "enough.routes.canon", "enough.routes.chat", "enough.routes.convert", "enough.routes.docs",
                 "enough.routes.fabula", "enough.routes.fabulac", "enough.routes.files", "enough.routes.girraph",
                 "enough.routes.help", "enough.routes.home", "enough.routes.models",
                 "enough.routes.paradigm_skills", "enough.routes.project", "enough.routes.settings",
                 "enough.routes.stp", "enough.routes.wiki"):
        assert want in mods, want


#: One route from each module that is safe to send an empty request to: (method, path, body).
SAMPLE = (
    ("POST", "/api/connect/sign-out", {}),                    # allograph_api
    ("POST", "/api/composure/new", {"form": "blank"}),         # composure_api
    ("POST", "/api/council/pause", {}),                        # council_api
    ("POST", "/api/dialectic/check", {}),                      # dialectic_api
    ("DELETE", "/api/dict/user/zzzzunknown", None),            # dictionary_api
    ("POST", "/api/fabula/cancel", {}),                        # fabulac_job
    ("POST", "/api/fabula/verse/cancel", {}),                  # fabulap_job
    ("POST", "/api/thym/compile", {}),                         # thym_api
    ("POST", "/api/cosm/lint", {}),                            # routes.canon
    ("GET", "/api/reset", None),                               # routes.chat (a GET that changes state)
    ("POST", "/api/convert/resolve", {}),                      # routes.convert
    ("POST", "/api/docs/compile", {}),                         # routes.docs
    ("POST", "/api/canon/job/nothing/cancel", {}),             # routes.fabula
    ("POST", "/api/fabulac/stop", {"path": "nothing"}),        # routes.fabulac
    ("POST", "/api/file/dismiss-undo", {}),                    # routes.files
    ("DELETE", "/api/girraph/node", None),                     # routes.girraph
    ("POST", "/api/requests/done", {}),                        # routes.help
    ("POST", "/api/shutdown", {}),                             # routes.home (404 without the desktop shell)
    ("POST", "/api/models/download/nothing/cancel", {}),       # routes.models
    ("POST", "/api/roles/toggle", {}),                         # routes.paradigm_skills
    ("POST", "/api/project/ui", {}),                           # routes.project
    ("POST", "/api/readvisor/chief", {}),                      # routes.settings
    ("DELETE", "/api/stp/item", None),                         # routes.stp
    ("POST", "/api/wiki/unsave", {}),                          # routes.wiki
)


def _send(c: TestClient, method: str, path: str, body, headers: dict):
    if body is None:
        return c.request(method, path, headers=headers)
    return c.request(method, path, json=body, headers=headers)


@pytest.mark.parametrize("method,path,body", SAMPLE, ids=[p for _m, p, _b in SAMPLE])
def test_a_foreign_origin_is_refused_and_no_origin_and_own_origins_pass(app, method, path, body):
    refusals = {G.REFUSED.format(origin=o) for o in FOREIGN} | {G.REFUSED_SITE}
    with TestClient(app) as c:
        for origin in FOREIGN:
            got = _send(c, method, path, body, {"Origin": origin, P.HEADER: "1"})
            assert got.status_code == 403 and got.json()["detail"] == G.REFUSED.format(origin=origin), origin
        for headers in ({}, *({"Origin": o} for o in OWN), {"Sec-Fetch-Site": "same-origin"},
                        {"Sec-Fetch-Site": "none"}):
            got = _send(c, method, path, body, {**headers, P.HEADER: "1"})
            detail = got.json().get("detail") if got.headers.get("content-type", "").startswith(
                "application/json") else None
            assert str(detail) not in refusals, (headers, got.status_code, detail)


def test_a_link_from_another_site_without_origin_is_refused(app):
    with TestClient(app) as c:
        for site in ("cross-site", "same-site"):
            got = c.get("/api/reset", headers={"Sec-Fetch-Site": site})
            assert got.status_code == 403 and got.json()["detail"] == G.REFUSED_SITE
            got = c.post("/api/file/dismiss-undo", json={}, headers={"Sec-Fetch-Site": site})
            assert got.status_code == 403


def test_reads_the_stream_and_static_are_left_alone(app):
    with TestClient(app) as c:
        for path in ("/api/project", "/api/files", "/static/htmx.min.js", "/"):
            got = c.get(path, headers={"Origin": "https://evil.example"})
            assert got.status_code == 200, path
    assert G.refusal("GET", "/api/stream", "https://evil.example", "cross-site", ("127.0.0.1", PORT)) is None


# ---------------------------------------------------------------- 2. the promise header on the model-run routes

def test_every_model_run_route_is_the_apps(app):
    have = {(m, r.path) for r in app.router.routes for m in (getattr(r, "methods", None) or ())}
    for path in P.MODEL_RUNS:
        assert ("POST", path) in have, path
    council = {p for m, p in have if m == "POST" and p.startswith("/api/council/")}
    assert council - P.MODEL_RUN_OPEN and "/api/council/pause" in council


def _model_run_routes(app) -> list[str]:
    return sorted({r.path for r in app.router.routes
                   if "POST" in (getattr(r, "methods", None) or ()) and P.model_run("POST", r.path)})


def test_a_model_run_route_refuses_without_the_header(app):
    routes = _model_run_routes(app)
    assert set(P.MODEL_RUNS) <= set(routes) and "/api/council/convene" in routes
    with TestClient(app) as c:
        for path in routes:
            got = c.post(path, json={})
            assert got.status_code == 403 and got.json()["detail"] == P.MODEL_RUN_MISSING, path
            got = c.post(path, json={}, headers={P.HEADER: "2"})
            assert got.status_code == 403 and "keeps API promise 1" in got.json()["detail"], path
        # Stopping a council is always allowed, and loading a model is the Origin gate's alone (the shell posts it).
        assert c.post("/api/council/pause", json={}).json().get("detail") != P.MODEL_RUN_MISSING
        assert not P.model_run("POST", "/api/model") and not P.model_run("GET", "/api/chat")


def test_with_the_header_a_model_run_route_is_not_refused_by_the_gate(app):
    with TestClient(app) as c:
        for path in ("/api/thym/run", "/api/fabula/build", "/api/dialectic/settle", "/api/council/convene"):
            got = c.post(path, json={}, headers={P.HEADER: "1"})
            assert got.json().get("detail") not in (P.MODEL_RUN_MISSING, P.MISSING), (path, got.json())


def test_the_page_sends_the_header_on_every_api_call():
    page = (Path(__file__).resolve().parents[1] / "enough" / "static" / "index.html").read_text(encoding="utf-8")
    head = page[:page.index("</head>")]
    assert "window.fetch = function enoughFetch" in head and "ENOUGH_API_HEADER = 'X-Enough-Api'" in head
    assert "htmx:configRequest" in page and "e.detail.headers[ENOUGH_API_HEADER] = '1'" in page


# ---------------------------------------------------------------- 3. a save through a link to a shared file

def _save(c: TestClient, path: str, text: str):
    return c.post("/api/file", data={"path": path, "content": text})


def test_a_save_to_a_linked_paradigm_makes_a_project_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    shared = tmp_path / "global" / "paradigms" / "house.md"
    shared.parent.mkdir(parents=True)
    shared.write_text("the shared text\n", encoding="utf-8")
    link = proj / "rness" / "paradigms" / "house.md"
    link.symlink_to(shared)
    with TestClient(a) as c:
        got = _save(c, "rness/paradigms/house.md", "this project's text\n")
        assert got.status_code == 200, got.text
        assert got.headers.get(RF.UNLINKED_HEADER) == "1"
        assert 'class="file-unlinked"' in got.text
        assert shared.read_text(encoding="utf-8") == "the shared text\n"
        assert not link.is_symlink() and link.read_text(encoding="utf-8") == "this project's text\n"
        # A second save is an ordinary one, and undo goes back to the shared text, still in the project's own file.
        again = _save(c, "rness/paradigms/house.md", "and again\n")
        assert again.status_code == 200 and RF.UNLINKED_HEADER not in again.headers
        undo = c.post("/api/file/undo", data={"path": "rness/paradigms/house.md"})
        assert undo.status_code == 200
    assert shared.read_text(encoding="utf-8") == "the shared text\n"
    FT.configure()


def test_a_save_to_a_linked_policy_in_the_install_defaults_makes_a_project_copy(tmp_path: Path,
                                                                                monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    fake_defaults = tmp_path / "install" / "defaults"
    shared = fake_defaults / "policies" / "house-rules.md"
    shared.parent.mkdir(parents=True)
    shared.write_text("shared rules\n", encoding="utf-8")
    monkeypatch.setattr(skeleton, "_install_defaults_root", lambda: fake_defaults)
    link = proj / "rness" / "policies" / "house-rules.md"
    link.symlink_to(shared)
    with TestClient(a) as c:
        got = _save(c, "rness/policies/house-rules.md", "our rules\n")
        assert got.status_code == 200 and got.headers.get(RF.UNLINKED_HEADER) == "1"
    assert shared.read_text(encoding="utf-8") == "shared rules\n"
    assert link.is_file() and not link.is_symlink() and link.read_text(encoding="utf-8") == "our rules\n"
    FT.configure()


def test_a_save_to_a_link_of_the_persons_own_writes_through_as_before(tmp_path: Path,
                                                                      monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    mine = tmp_path / "elsewhere" / "notes.md"
    mine.parent.mkdir()
    mine.write_text("old\n", encoding="utf-8")
    link = proj / "notes.md"
    link.symlink_to(mine)
    with TestClient(a) as c:
        got = _save(c, "notes.md", "new\n")
        assert got.status_code == 200 and RF.UNLINKED_HEADER not in got.headers
    assert link.is_symlink() and mine.read_text(encoding="utf-8") == "new\n"
    FT.configure()


def test_a_linked_skill_is_still_refused(app):
    with TestClient(app) as c:
        got = _save(c, "rness/skills/anything/SKILL.md", "x")
        assert got.status_code == 403 and "skill files" in got.json()["detail"]


# ---------------------------------------------------------------- 3b. a save inside a linked shared folder (0.9.2)
# The owner's ruling on linked-folder-save-ruling: "Make the project's own copy".

def _shared_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, proj: Path, name: str = "primers"):
    """A fake install `defaults/knowledge/<name>` with two files, linked at `rness/knowledge/<name>`."""
    defaults = tmp_path / "install" / "defaults"
    shared = defaults / "knowledge" / name
    shared.mkdir(parents=True)
    (shared / "README.md").write_text("shared readme\n", encoding="utf-8")
    (shared / "fr.md").write_text("shared french\n", encoding="utf-8")
    monkeypatch.setattr(skeleton, "_install_defaults_root", lambda: defaults)
    link = proj / "rness" / "knowledge" / name
    link.symlink_to(shared)
    return defaults, shared, link


def _no_leftovers(folder: Path) -> None:
    left = [p.name for p in folder.iterdir() if ".own-" in p.name or ".link-" in p.name]
    assert not left, left


def test_a_save_inside_a_linked_shared_folder_makes_the_folder_the_projects_own(tmp_path: Path,
                                                                                monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    _defaults, shared, link = _shared_folder(tmp_path, monkeypatch, proj)
    with TestClient(a) as c:
        got = _save(c, "rness/knowledge/primers/fr.md", "our french\n")
        assert got.status_code == 200, got.text
        assert got.headers.get(RF.UNLINKED_HEADER) == "1" and 'class="file-unlinked"' in got.text
        # The shared files are untouched; the project holds a real folder with copies and the new text.
        assert (shared / "fr.md").read_text(encoding="utf-8") == "shared french\n"
        assert sorted(p.name for p in shared.iterdir()) == ["README.md", "fr.md"]  # no stash left there
        assert link.is_dir() and not link.is_symlink()
        assert (link / "README.md").read_text(encoding="utf-8") == "shared readme\n"
        assert (link / "fr.md").read_text(encoding="utf-8") == "our french\n"
        # A second save is ordinary; undo goes back to the shared text, in the project's own file.
        again = _save(c, "rness/knowledge/primers/fr.md", "and again\n")
        assert again.status_code == 200 and RF.UNLINKED_HEADER not in again.headers
        assert c.post("/api/file/undo", data={"path": "rness/knowledge/primers/fr.md"}).status_code == 200
    assert (shared / "fr.md").read_text(encoding="utf-8") == "shared french\n"
    _no_leftovers(link.parent)
    FT.configure()


def test_a_new_file_highlight_and_old_stash_inside_a_linked_folder_follow_the_same_rule(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    _d, shared, link = _shared_folder(tmp_path, monkeypatch, proj)
    with TestClient(a) as c:
        got = c.post("/api/file/new-file", json={"parent": "rness/knowledge/primers", "name": "mine"})
        assert got.status_code == 200 and got.headers.get(RF.UNLINKED_HEADER) == "1"
    assert (link / "mine.md").is_file() and not (shared / "mine.md").exists() and not link.is_symlink()

    (tmp_path / "second").mkdir()
    a2, proj2 = _make(tmp_path / "second", monkeypatch)
    link2 = proj2 / "rness" / "knowledge" / "primers"
    link2.symlink_to(shared)
    with TestClient(a2) as c:
        hl = c.post("/api/highlights", data={"path": "rness/knowledge/primers/README.md", "color": "yellow",
                                              "snippet": "shared"})
        assert hl.status_code == 200, hl.text
        assert hl.headers.get(RF.UNLINKED_HEADER) == "1"
    assert not link2.is_symlink() and (link2 / ".README.md.highlights.json").is_file()
    assert not (shared / ".README.md.highlights.json").exists()

    # A stash a save before 0.9.2 left in the shared folder is restored into the project's own copy.
    (tmp_path / "third").mkdir()
    a3, proj3 = _make(tmp_path / "third", monkeypatch)
    (shared / ".fr.md.undo").write_text("older french\n", encoding="utf-8")
    link3 = proj3 / "rness" / "knowledge" / "primers"
    link3.symlink_to(shared)
    with TestClient(a3) as c:
        undo = c.post("/api/file/undo", data={"path": "rness/knowledge/primers/fr.md"})
        assert undo.status_code == 200 and undo.headers.get(RF.UNLINKED_HEADER) == "1"
    assert (link3 / "fr.md").read_text(encoding="utf-8") == "older french\n"
    assert (shared / "fr.md").read_text(encoding="utf-8") == "shared french\n"
    FT.configure()


def test_nested_links_and_links_inside_the_shared_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    defaults, shared, link = _shared_folder(tmp_path, monkeypatch, proj)
    other = defaults / "knowledge" / "other"
    other.mkdir()
    (other / "deep.md").write_text("deep shared\n", encoding="utf-8")
    (shared / "inner").symlink_to(other)                       # a nested linked folder, absolute
    (shared / "readme-again.md").symlink_to("README.md")       # a relative link inside the folder
    outside = tmp_path / "persons-own.md"
    outside.write_text("mine\n", encoding="utf-8")
    import os
    (shared / "away.md").symlink_to(os.path.relpath(outside, shared))  # a relative link out of the folder
    with TestClient(a) as c:
        assert _save(c, "rness/knowledge/primers/fr.md", "x\n").status_code == 200
        # The nested link stayed a link (to the same shared folder) until a save goes through it.
        assert (link / "inner").is_symlink() and (link / "inner").resolve() == other.resolve()
        assert os.readlink(link / "readme-again.md") == "README.md"
        assert Path(os.readlink(link / "away.md")).is_absolute()
        assert (link / "away.md").read_text(encoding="utf-8") == "mine\n"
        got = _save(c, "rness/knowledge/primers/inner/deep.md", "deep ours\n")
        assert got.status_code == 200 and got.headers.get(RF.UNLINKED_HEADER) == "1"
    assert not (link / "inner").is_symlink()
    assert (link / "inner" / "deep.md").read_text(encoding="utf-8") == "deep ours\n"
    assert (other / "deep.md").read_text(encoding="utf-8") == "deep shared\n"
    FT.configure()


def test_both_folders_of_a_nested_pair_are_made_own_by_one_save(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    defaults, shared, link = _shared_folder(tmp_path, monkeypatch, proj)
    other = defaults / "knowledge" / "other"
    other.mkdir()
    (shared / "inner").symlink_to(other)
    from enough import tools as T
    owned = T.own_linked_folders(proj, "rness/knowledge/primers/inner/new.md")
    assert owned == ["rness/knowledge/primers", "rness/knowledge/primers/inner"]
    assert not link.is_symlink() and not (link / "inner").is_symlink() and list(other.iterdir()) == []
    FT.configure()


def test_a_folder_link_outside_the_shared_roots_writes_through_as_before(tmp_path: Path,
                                                                         monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    defaults = tmp_path / "install" / "defaults"
    defaults.mkdir(parents=True)
    monkeypatch.setattr(skeleton, "_install_defaults_root", lambda: defaults)
    mine = tmp_path / "my-notes"
    mine.mkdir()
    (mine / "a.md").write_text("old\n", encoding="utf-8")
    link = proj / "notes"
    link.symlink_to(mine)
    with TestClient(a) as c:
        got = _save(c, "notes/a.md", "new\n")
        assert got.status_code == 200 and RF.UNLINKED_HEADER not in got.headers
    assert link.is_symlink() and (mine / "a.md").read_text(encoding="utf-8") == "new\n"
    FT.configure()


def test_a_link_chain_is_judged_by_where_it_ends(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    defaults, shared, _link = _shared_folder(tmp_path, monkeypatch, proj)
    hop = tmp_path / "hop"
    hop.symlink_to(shared)                    # project -> hop (outside) -> defaults: shared
    via = proj / "via"
    via.symlink_to(hop)
    mine = tmp_path / "mine"
    mine.mkdir()
    (defaults / "knowledge" / "gate").symlink_to(mine)   # project -> defaults/gate -> the person's own: not shared
    out = proj / "out"
    out.symlink_to(defaults / "knowledge" / "gate")
    with TestClient(a) as c:
        got = _save(c, "via/fr.md", "ours\n")
        assert got.status_code == 200 and got.headers.get(RF.UNLINKED_HEADER) == "1"
        got = _save(c, "out/x.md", "through\n")
        assert got.status_code == 200 and RF.UNLINKED_HEADER not in got.headers
    assert not via.is_symlink() and (via / "fr.md").read_text(encoding="utf-8") == "ours\n"
    assert (shared / "fr.md").read_text(encoding="utf-8") == "shared french\n" and hop.is_symlink()
    assert out.is_symlink() and (mine / "x.md").read_text(encoding="utf-8") == "through\n"
    FT.configure()


@pytest.mark.parametrize("where", ["copy", "swap", "limit"])
def test_a_failure_half_way_leaves_the_link_and_writes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                               where: str):
    a, proj = _make(tmp_path, monkeypatch)
    _d, shared, link = _shared_folder(tmp_path, monkeypatch, proj)
    from enough import tools as T
    if where == "copy":
        def broken(src, dst):
            dst.mkdir()
            (dst / "half").write_text("", encoding="utf-8")
            raise OSError("disk full")
        monkeypatch.setattr(T, "_copy_shared_folder", broken)
    elif where == "swap":
        real = T.os.rename
        def rename(src, dst):
            if ".own-" in str(src):
                raise OSError("busy")
            return real(src, dst)
        monkeypatch.setattr(T.os, "rename", rename)
    else:
        monkeypatch.setattr(T, "OWN_FOLDER_LIMIT_BYTES", 4)
    with TestClient(a) as c:
        got = _save(c, "rness/knowledge/primers/fr.md", "ours\n")
        assert got.status_code == 409, got.text
        assert "nothing was written" in got.json()["detail"]
    assert link.is_symlink() and link.resolve() == shared.resolve()
    assert (shared / "fr.md").read_text(encoding="utf-8") == "shared french\n"
    assert sorted(p.name for p in shared.iterdir()) == ["README.md", "fr.md"]
    _no_leftovers(link.parent)
    FT.configure()


def test_the_readvisors_write_file_makes_the_linked_folder_its_own(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    _d, shared, link = _shared_folder(tmp_path, monkeypatch, proj)
    from enough import tools as T
    call = T.ToolCall(name="write_file", path="rness/knowledge/primers/fr.md", content="agent french\n",
                      command=None, url=None, extra={}, raw="", span=(0, 0))
    res = T.run_write_file(proj, call)
    assert res.ok, res.body
    assert "now this project's own copy" in res.body
    assert (link / "fr.md").read_text(encoding="utf-8") == "agent french\n" and not link.is_symlink()
    assert (shared / "fr.md").read_text(encoding="utf-8") == "shared french\n"
    FT.configure()


def test_skills_stay_links_whatever_is_written(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    defaults, _shared, _link = _shared_folder(tmp_path, monkeypatch, proj)
    skill = defaults / "skills" / "tidy"
    skill.mkdir(parents=True)
    (proj / "rness" / "skills" / "tidy").symlink_to(skill)
    from enough import tools as T
    assert T.own_linked_folders(proj, "rness/skills/tidy/SKILL.md") == []
    assert (proj / "rness" / "skills" / "tidy").is_symlink()
    FT.configure()


@pytest.mark.parametrize("door", ["girraph", "composure", "stp"])
def test_a_girraph_or_composure_write_inside_a_linked_folder_makes_it_own(tmp_path: Path,
                                                                          monkeypatch: pytest.MonkeyPatch, door: str):
    a, proj = _make(tmp_path, monkeypatch)
    _d, shared, link = _shared_folder(tmp_path, monkeypatch, proj)
    with TestClient(a) as c:
        if door == "girraph":
            name = "map.girraph"
            r = c.post("/api/girraph/node", data={"path": f"rness/knowledge/primers/{name}", "label": "Why", "type": "issue"})
            assert r.status_code in (200, 201), r.text
        elif door == "stp":
            name = "map.stp.cosm"
            (shared / "map.girraph").write_text("%girraph 0.1\ntitle: Why?\nnext: q1\n\nq1 ? Why?\n", encoding="utf-8")
            r = c.post("/api/stp/map", json={"path": f"rness/knowledge/primers/{name}"})
            assert r.status_code == 200, r.text
        else:
            name = "plane.comp"
            _seed(c, rel=f"rness/knowledge/primers/{name}")
    assert not link.is_symlink() and (link / name).is_file() and not (shared / name).exists()
    FT.configure()


def _linked_shared_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, proj: Path, rel: str, text: str):
    defaults = tmp_path / "install" / "defaults"
    shared = defaults / "policies" / Path(rel).name
    shared.parent.mkdir(parents=True, exist_ok=True)
    shared.write_text(text, encoding="utf-8")
    monkeypatch.setattr(skeleton, "_install_defaults_root", lambda: defaults)
    link = proj / rel
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(shared)
    return defaults, shared, link


def test_a_highlight_on_a_linked_shared_file_keeps_its_sidecar_in_the_project(tmp_path: Path,
                                                                             monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    rel = "rness/policies/house-rules.md"
    defaults, shared, link = _linked_shared_file(tmp_path, monkeypatch, proj, rel, "keep the house tidy\n")
    with TestClient(a) as c:
        hl = c.post("/api/highlights", data={"path": rel, "color": "yellow", "snippet": "tidy"})
        assert hl.status_code == 200, hl.text
        hid = hl.json()["highlight"]["id"]
        # Nothing lands in defaults/; the sidecar sits beside the project's path; the file stays linked.
        assert [p for p in defaults.rglob("*") if p.name.startswith(".")] == []
        assert (link.parent / ".house-rules.md.highlights.json").is_file() and link.is_symlink()
        assert [h["id"] for h in c.get("/api/highlights", params={"path": rel}).json()["highlights"]] == [hid]
        assert c.patch("/api/highlights", data={"path": rel, "id": hid, "color": "green"}).status_code == 200
        # A later save makes the file the project's own copy at the same path: the highlight is still there.
        assert _save(c, rel, "keep the house tidy, please\n").headers.get(RF.UNLINKED_HEADER) == "1"
        got = c.get("/api/highlights", params={"path": rel}).json()["highlights"]
        assert [(h["id"], h["color"]) for h in got] == [(hid, "green")]
        assert c.delete("/api/highlights", params={"path": rel, "id": hid}).status_code == 200
    assert shared.read_text(encoding="utf-8") == "keep the house tidy\n"
    assert [p for p in defaults.rglob("*") if p.name.startswith(".")] == []
    FT.configure()


@pytest.mark.parametrize("door", ["girraph", "composure", "undo"])
def test_a_route_writing_a_linked_shared_files_content_makes_the_projects_copy(tmp_path: Path,
                                                                              monkeypatch: pytest.MonkeyPatch,
                                                                              door: str):
    a, proj = _make(tmp_path, monkeypatch)
    with TestClient(a) as c:
        if door == "composure":
            # Made once in the project, then moved into defaults and linked back: a shared composure.
            _seed(c, rel="rness/io/composure/shared.comp")
            text = (proj / "rness/io/composure/shared.comp").read_text(encoding="utf-8")
            (proj / "rness/io/composure/shared.comp").unlink()
            rel = "rness/io/composure/shared.comp"
        elif door == "girraph":
            rel = "maps/shared.girraph"
            c.post("/api/girraph/node", data={"path": "maps/seed.girraph", "label": "Why", "type": "issue"})
            text = (proj / "maps/seed.girraph").read_text(encoding="utf-8")
        else:
            rel = "rness/policies/undoable.md"
            text = "shared\n"
        defaults, shared, link = _linked_shared_file(tmp_path, monkeypatch, proj, rel, text)
        if door == "girraph":
            g = c.get("/api/girraph", params={"path": "maps/seed.girraph"})
            assert g.status_code == 200, g.text
            root = g.json()["nodes"][0]["id"]
            r = c.post("/api/girraph/node", data={"path": rel, "label": "And", "type": "note", "parent": root})
            assert r.status_code in (200, 201), r.text
        elif door == "composure":
            r = c.post("/api/composure/ops", json={"path": rel, "base_rev": 1,
                                                   "ops": [{"op": "set_meta", "title": "Ours"}]})
            assert r.status_code in (200, 409), r.text
        else:
            (link.parent / ".undoable.md.undo").write_text("older\n", encoding="utf-8")
            assert c.post("/api/file/undo", data={"path": rel}).status_code == 200
    assert shared.read_text(encoding="utf-8") == text
    assert not link.is_symlink() and link.is_file()
    FT.configure()


def test_a_council_in_a_linked_shared_folder_becomes_the_projects_own(tmp_path: Path,
                                                                     monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    _d, shared, link = _shared_folder(tmp_path, monkeypatch, proj)
    with TestClient(a) as c:
        r = c.post("/api/council/setup", json={"path": "rness/knowledge/primers/ask.comp", "input": "x"},
                   headers={P.HEADER: "1"})
        assert r.status_code == 200, r.text
    assert not link.is_symlink() and (link / "ask.comp").is_file() and not (shared / "ask.comp").exists()
    FT.configure()


def test_the_page_says_so_in_one_line_in_six_languages():
    root = Path(__file__).resolve().parents[1] / "enough" / "static"
    page = (root / "index.html").read_text(encoding="utf-8")
    assert "t('file.unlinked'," in page and "'enough:unlinked'" in page
    for lang in ("en", "fr", "es", "de", "zh", "ja"):
        strings = json.loads((root / "i18n" / lang / "ui.json").read_text(encoding="utf-8"))["strings"]
        assert strings.get("file.unlinked"), lang


# ---------------------------------------------------------------- 4. the composure door sets the source

REL = "rness/io/composure/plane.comp"


def _seed(c: TestClient, form: str = "blank", rel: str = REL) -> dict:
    r = c.post("/api/composure/ops", json={"path": rel, "base_rev": 0, "create": True, "form": form,
                                           "title": "Plane", "ops": [{"op": "set_meta", "title": "Plane"}]})
    assert r.status_code == 200, r.text
    return r.json()


def test_a_client_may_not_claim_a_source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    with TestClient(a) as c:
        _seed(c)
        before = len(C.load(proj / REL).modules)
        for claimed in ("readvisor", "council", "enough", "hacker", "UI"):
            got = c.post("/api/composure/ops", json={"path": REL, "source": claimed,
                                                     "ops": [{"op": "add_module", "type": "text"}]})
            assert got.status_code == 403, claimed
            assert "the server sets a batch's source" in got.json()["detail"], claimed
        for fine in ({}, {"source": "ui"}, {"source": None}):
            got = c.post("/api/composure/ops", json={"path": REL, **fine,
                                                     "ops": [{"op": "add_module", "type": "text"}]})
            assert got.status_code == 200, (fine, got.text)
    assert len(C.load(proj / REL).modules) == before + 3      # the refused five added nothing
    FT.configure()


def test_a_journal_module_with_a_filed_page_cannot_be_removed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    a, proj = _make(tmp_path, monkeypatch)
    rel = "rness/io/composure/journal.comp"
    with TestClient(a) as c:
        _seed(c, form="journal", rel=rel)
        mid = C.load(proj / rel).modules[0].id
        filed = c.post("/api/composure/ops", json={"path": rel, "ops": [{"op": "file_page", "module": mid, "n": 1}]})
        assert filed.status_code == 200, filed.text
        gone = c.post("/api/composure/ops", json={"path": rel, "ops": [{"op": "remove_module", "id": mid}]})
        assert gone.status_code == 400 and "filed page" in gone.json()["detail"]
    assert [m.id for m in C.load(proj / rel).modules] == [mid]
    FT.configure()
