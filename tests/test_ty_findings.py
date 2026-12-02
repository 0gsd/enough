"""The faults ty 1.0.0 found in enough during the 0.9.2 build (docs/v092-read-ty.md, section 4), each held by a test.

None was a crash on a path in use. Each was a wrong annotation or an edge: Thym's `bytes` annotations meant the class's
own `bytes` member, `check.fail` said it returns, the Thym router read a `TypeError` raised inside a route-aware
`canon_mode` as "this one takes no route" and ran it again without the route, highlights took a naive time from a
deprecated call, and the wiki updater's backoff had no response to return when asked for no tries.
"""
from __future__ import annotations

import datetime as dt
import typing
import warnings
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from enough import highlights, thym_api
from enough.thym import check as ck
from enough.thym.folder import Folder
from enough.thym.values import Value
from enough.wikisink import update as wupdate


# -- Thym: `bytes` in a class that has a member named bytes ---------------------------------------------------------

def test_thym_value_annotations_name_the_builtin_bytes():
    hints = typing.get_type_hints(Value)                 # a class's hints are read in its own namespace first
    assert hints["raw"] == (bytes | None)
    assert typing.get_type_hints(Value.bytes)["return"] is bytes
    assert typing.get_type_hints(Value.write_bytes)["return"] is bytes
    assert typing.get_type_hints(Folder.raw)["return"] is bytes


def test_thym_check_fail_never_returns():
    assert typing.get_type_hints(ck._Checker.fail)["return"] is typing.NoReturn


# -- the Thym router: canon_mode with a route or without ------------------------------------------------------------

def _plan(canon_mode) -> TestClient:
    app = FastAPI()
    app.include_router(thym_api.build_router(
        project_dir=Path("."), llm_url=None, jobs=None, canon_mode=canon_mode, start_job=lambda **kw: {},
        text_target=lambda rel: {}, catalog_after=lambda rel: None, model_complete=lambda *a, **kw: None,
        cosm_payload=lambda *a, **kw: {}))
    return TestClient(app)


def test_which_canon_mode_takes_a_route_is_read_from_its_signature():
    async def bare() -> tuple[str, str]:
        return "rules", ""

    async def routed(route: str | None = None) -> tuple[str, str]:
        return "rules", ""

    async def loose(*args, **kwargs) -> tuple[str, str]:
        return "rules", ""

    assert not thym_api.takes_route(bare)
    assert thym_api.takes_route(routed) and thym_api.takes_route(loose)


def test_a_canon_mode_with_a_route_is_asked_for_the_local_route():
    seen: list = []

    async def routed(route: str | None = None) -> tuple[str, str]:
        seen.append(route)
        return "rules", "no model here"

    r = _plan(routed).post("/api/thym/plan", json={"mode": "model"})
    assert r.status_code == 409 and "no model here" in r.json()["detail"]
    assert seen == ["local"]


def test_a_canon_mode_without_a_route_is_still_called_bare():
    seen: list = []

    async def bare() -> tuple[str, str]:
        seen.append("bare")
        return "rules", "no model here"

    r = _plan(bare).post("/api/thym/plan", json={"mode": "model"})
    assert r.status_code == 409 and "no model here" in r.json()["detail"]
    assert seen == ["bare"]


def test_a_type_error_inside_canon_mode_surfaces_and_is_not_run_again_without_the_route():
    seen: list = []

    async def faulty(route: str | None = None) -> tuple[str, str]:
        seen.append(route)
        if route == "local":
            raise TypeError("a fault inside canon_mode")
        return "rules", "the fault was swallowed"

    with pytest.raises(TypeError, match="a fault inside canon_mode"):
        _plan(faulty).post("/api/thym/plan", json={"mode": "model"})
    assert seen == ["local"]


# -- highlights: a time in UTC, by a call that is not deprecated ---------------------------------------------------

def test_a_highlight_is_stamped_in_utc_in_the_same_form(tmp_path: Path):
    (tmp_path / "doc.md").write_text("some words here", encoding="utf-8")
    before = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        entry = highlights.add_highlight(tmp_path, "doc.md", color="yellow", snippet="words")
    after = dt.datetime.now(dt.timezone.utc)
    stamp = entry["created_at"]
    assert len(stamp) == 20 and stamp.endswith("Z")
    when = dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    assert before <= when <= after


# -- the wiki updater's backoff ------------------------------------------------------------------------------------

class _Answer:
    def __init__(self, status_code: int):
        self.status_code = status_code


class _Client:
    def __init__(self, codes: list[int]):
        self.codes, self.calls = list(codes), 0

    def get(self, url, params=None):
        self.calls += 1
        return _Answer(self.codes.pop(0) if self.codes else 200)


@pytest.mark.parametrize("tries", [0, -1, 1])
def test_the_backoff_tries_at_least_once(monkeypatch, tries):
    monkeypatch.setattr(wupdate.time, "sleep", lambda s: None)
    client = _Client([200])
    assert wupdate._get_with_backoff(client, "https://example.invalid", tries=tries).status_code == 200  # type: ignore[arg-type]
    assert client.calls == 1


def test_the_backoff_waits_after_each_429_and_stops_at_its_tries(monkeypatch):
    waits: list[float] = []
    monkeypatch.setattr(wupdate.time, "sleep", waits.append)
    client = _Client([429, 429, 200])
    assert wupdate._get_with_backoff(client, "https://example.invalid").status_code == 200  # type: ignore[arg-type]
    assert client.calls == 3 and waits == [1.0, 2.0]
    waits.clear()
    client = _Client([429] * 6)
    assert wupdate._get_with_backoff(client, "https://example.invalid", tries=4).status_code == 429  # type: ignore[arg-type]
    assert client.calls == 4 and waits == [1.0, 2.0, 4.0, 8.0]
