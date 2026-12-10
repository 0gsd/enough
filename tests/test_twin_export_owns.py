"""A twin save's automatic export never writes over a shared original (0.9.3, tracker
`twin-export-over-linked-original`).

0.9.2 made the project's own copy before every write into a linked folder or through a link to a shared file
(`tools.own_linked_folders`, `own_linked_file`), except one: a twin whose manifest opted into "keep the original in
sync" (`convert.sync_after_save`) exported over its original even when the original was a link into this install's
`defaults/`, so the export wrote the shared file every project sees. The page save and the agent's `write_file` now
make the original the project's own first, and the export refuses an original that still lands in a shared folder.
Built like 0.9.2's P4 tests in `test_route_guards.py`.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from enough import convert, models, skeleton
from enough import fabula_tools as FT
from enough import tools as T
from enough.server import create_app

REL = "docs/memo.docx"


@pytest.fixture(autouse=True)
def scratch_state(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("ENOUGH_EXTRAS_STATE", str(tmp_path / "state" / "extras.json"))
    monkeypatch.setenv("ENOUGH_WEIGHTS_DIR", str(tmp_path / "state" / "weights"))
    convert.reset_engines()
    yield
    convert.reset_engines()
    FT.configure()


def _project_with_a_linked_syncing_twin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, make_docx):
    """A project whose `docs/memo.docx` is a link to a .docx in this install's `defaults/`, converted, with "keep
    the original in sync" on. The twin and its manifest are the project's (they sit beside the link)."""
    live = tmp_path / "live-models.json"
    live.write_text(json.dumps({"current": "g40-04"}), encoding="utf-8")
    monkeypatch.setattr(models, "LIVE_STATE", live)
    proj = tmp_path / "project"
    proj.mkdir()
    skeleton.ensure_skeleton(proj)
    defaults = tmp_path / "install" / "defaults"
    shared = make_docx(defaults / "shared-docs" / "memo.docx")
    monkeypatch.setattr(skeleton, "_install_defaults_root", lambda: defaults)
    link = proj / REL
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(shared)
    convert.run_convert(link)
    convert.set_sync(link, True)
    twin = convert.twin_path(link)
    assert twin.is_file() and not twin.is_symlink() and convert.manifest_path(link).is_file()
    return proj, shared, link, twin


def _no_leftovers(defaults: Path) -> list[str]:
    return sorted(p.name for p in defaults.rglob("*") if p.name.startswith("."))


def test_a_page_save_of_a_syncing_twin_makes_the_original_the_projects_own(tmp_path: Path,
                                                                          monkeypatch: pytest.MonkeyPatch,
                                                                          make_docx):
    proj, shared, link, twin = _project_with_a_linked_syncing_twin(tmp_path, monkeypatch, make_docx)
    before = shared.read_bytes()
    a = create_app(proj, "http://127.0.0.1:9", supervise=False, port=3456)
    with TestClient(a) as c:
        r = c.post("/api/file", data={"path": f"{REL}.md", "content": twin.read_text() + "\n\nOurs alone.\n"})
    assert r.status_code == 200, r.text
    assert 'data-sync-state="synced"' in r.text
    assert shared.read_bytes() == before                  # the shared file is untouched
    assert not link.is_symlink() and link.is_file() and link.read_bytes() != before
    assert _no_leftovers(shared.parent) == []


def test_the_agents_write_file_to_a_syncing_twin_makes_the_original_the_projects_own(tmp_path: Path,
                                                                                    monkeypatch: pytest.MonkeyPatch,
                                                                                    make_docx):
    proj, shared, link, twin = _project_with_a_linked_syncing_twin(tmp_path, monkeypatch, make_docx)
    before = shared.read_bytes()
    call = T.ToolCall(name="write_file", path=f"{REL}.md", content=twin.read_text() + "\n\nThe agent's line.\n",
                      command=None, url=None, extra={}, raw="", span=(0, 0))
    res = T.run_write_file(proj, call)
    assert res.ok, res.body
    assert "exported it over memo.docx" in res.body
    assert shared.read_bytes() == before
    assert not link.is_symlink() and link.is_file() and link.read_bytes() != before


def test_without_an_own_step_the_export_refuses_a_shared_original(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                                 make_docx):
    proj, shared, link, twin = _project_with_a_linked_syncing_twin(tmp_path, monkeypatch, make_docx)
    before = shared.read_bytes()
    twin.write_text(twin.read_text() + "\n\nA caller that forgot.\n", encoding="utf-8")
    res = convert.sync_after_save(twin)
    assert res is not None and res["state"] == "failed" and "shares with every project" in res["detail"]
    assert shared.read_bytes() == before and link.is_symlink()


def test_an_own_step_that_fails_exports_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, make_docx):
    proj, shared, link, twin = _project_with_a_linked_syncing_twin(tmp_path, monkeypatch, make_docx)
    before = shared.read_bytes()

    def cannot(original: Path) -> None:
        raise T.LinkedFolderError("could not make docs/memo.docx the project's own (disk full); nothing was written")

    res = convert.sync_after_save(twin, own=cannot)
    assert res is not None and res["state"] == "failed" and "disk full" in res["detail"]
    assert shared.read_bytes() == before and link.is_symlink()
