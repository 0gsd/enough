"""The /api/stp* routes (lane ST, 0.9.4): the same operations the agent's tools run, reached the way the panel
reaches them. The bakery carried to solved through the routes alone; a run started here and one started by
`run_stp` write the same bytes; the raw-write refusal; the change signal for a problem and for a map."""
from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from enough import change_signal, server, stp, stp_ops
from enough.server import create_app

from test_stp_tools import BAKERY, FIX, REL, tool

EVENTS: list[tuple[str, dict]] = []


@pytest.fixture(autouse=True)
def clock_and_events(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(stp_ops, "_clock", lambda: datetime(2026, 12, 17, 18, 30, tzinfo=timezone.utc))
    EVENTS.clear()

    async def emit(self, event: str, data) -> None:
        EVENTS.append((event, data))
    monkeypatch.setattr(server.Session, "emit", emit)


def make(root: Path, *, whole: bool = True) -> Path:
    (root / "plans").mkdir(parents=True)
    for name in ("bakery.girraph",) + (("bakery.stp.cosm", "bakery.SIPmath") if whole else ()):
        shutil.copy(FIX / name, root / "plans" / name)
    return root


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    return make(tmp_path / "p")


@pytest.fixture()
def client(project: Path):
    app = create_app(project, "http://127.0.0.1:1/v1", supervise=False)
    with TestClient(app) as c:
        yield c


def signals(kind: str) -> list[dict]:
    return [d for e, d in EVENTS if e == change_signal.EVENT and d["kind"] == kind]


# ---------------------------------------------------------------------------------------------------- reading

def test_get_the_whole_or_one_stage(client: TestClient, project: Path):
    r = client.get("/api/stp", params={"path": REL})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["stage"] == "solved" and d["header"]["solution"] == "O:option/second-batch"
    assert len(d["items"]) == 26 and d["lint"] == {"errors": [], "warnings": [], "not_run": []}
    assert d["stale"] == {"R:run/1": []} and d["unread"] == [] and d["not_run_yet"] == []
    assert d["sha256"] == stp_ops.sha((project / REL).read_bytes())
    est = client.get("/api/stp", params={"path": REL, "stage": "estimates"}).json()["items"]
    assert {n["type"] for n in est} == {"quantity", "estimate", "link", "passmark"} and len(est) == 21
    assert client.get("/api/stp", params={"path": REL, "stage": "later"}).status_code == 400
    assert client.get("/api/stp", params={"path": "plans/none.stp.cosm"}).status_code == 404
    assert client.get("/api/stp", params={"path": "plans/bakery.girraph"}).status_code == 400
    assert client.get("/api/stp", params={"path": "../outside.stp.cosm"}).status_code == 400


def test_a_raw_write_to_a_problem_or_its_library_is_refused(client: TestClient, project: Path):
    before = (project / REL).read_bytes()
    for path in (REL, "plans/bakery.SIPmath"):
        r = client.post("/api/file", data={"path": path, "content": "clobber"})
        assert r.status_code == 403 and "never written whole" in r.json()["detail"], path
    assert (project / REL).read_bytes() == before


# ---------------------------------------------------------------------------------------------------- the whole way

_ROUTE = {"add_option": "option", "update_option": "option", "set_quantity": "quantity", "set_estimate": "estimate",
          "link_quantities": "link", "set_passmark": "passmark", "run_stp": "run", "record_decision": "decision",
          "settle_decision": "decision"}


def _body(name: str, params: dict) -> dict:
    """A tool step of the bakery as the panel would send it: JSON with lists, numbers and true."""
    b: dict = {}
    for k, v in params.items():
        if k in ("confirmed",):
            continue
        if k in ("takes", "leaves", "between", "over"):
            b[k] = [x.strip() for x in v.split(",")]
        elif k in ("value", "low", "mid", "high", "floor", "ceiling"):
            b[k] = float(v.replace(",", "")) if "." in v else int(v.replace(",", ""))
        elif k in ("baseline", "outcome"):
            b[k] = v == "yes"
        elif k == "would_change":
            b[k] = [{"quantity": q.strip(), "says": s.strip()} for q, s in
                    (line.split(": ", 1) for line in v.splitlines())]
        elif k == "id" and name == "set_quantity":
            b["id"] = v
        else:
            b[k] = v
    if name == "settle_decision":
        b["settle"] = True
    return b


def test_the_bakery_from_a_confirmed_map_to_solved_through_the_routes_alone(tmp_path: Path):
    project = make(tmp_path / "q", whole=False)
    app = create_app(project, "http://127.0.0.1:1/v1", supervise=False)
    with TestClient(app) as c:
        r = c.post("/api/stp/option", json={"path": REL, "name": "As it is", "summary": "As now.",
                                            "baseline": True})
        assert r.status_code == 400 and "no problem file yet" in r.json()["detail"]
        r = c.post("/api/stp/map", json={"path": REL, "by": "the baker"})
        assert r.status_code == 200 and r.json()["stage"] == "map", r.text
        for name, params in BAKERY:
            r = c.post(f"/api/stp/{_ROUTE[name]}", json={"path": REL, **_body(name, params)})
            assert r.status_code == 200, (name, r.text)
            assert stp.lint(stp.load(project / REL)).errors == [], name
    st = stp.load(project / REL)
    fx = stp.load(FIX / "bakery.stp.cosm")
    assert st.header["stage"] == "solved" and st.header["solution"] == "O:option/second-batch"
    assert stp.model_digest(st) == stp.model_digest(fx)
    assert st.item("R:run/1")["results"] == fx.item("R:run/1")["results"]
    assert len(signals("stp")) == len(BAKERY) + 1 and all(s["source"] == "panel" for s in signals("stp"))
    assert signals("stp")[-1]["sha256"] == stp_ops.sha((project / REL).read_bytes())


def test_a_run_from_a_tool_and_from_the_panel_write_the_same_record(tmp_path: Path):
    a, b = make(tmp_path / "a"), make(tmp_path / "b")
    for p in (a, b):          # a change, so the new run differs from the fixture's
        assert tool(p, "set_estimate", of="demand", low="200", mid="260", high="350", floor="0", by="the baker").ok
    assert tool(a, "run_stp").ok
    app = create_app(b, "http://127.0.0.1:1/v1", supervise=False)
    with TestClient(app) as c:
        r = c.post("/api/stp/run", json={"path": REL})
        assert r.status_code == 200 and r.json()["item"]["id"] == "R:run/2" and "took" in r.json()
    assert (a / REL).read_bytes() == (b / REL).read_bytes()
    assert (a / "plans/bakery.SIPmath").read_bytes() == (b / "plans/bakery.SIPmath").read_bytes()
    run = stp.load(a / REL).item("R:run/2")
    assert run["read"]["library"]["sha256"] == stp_ops.sha((a / "plans/bakery.SIPmath").read_bytes())
    assert not stp.lint(stp.load(b / REL)).errors


# ---------------------------------------------------------------------------------------------------- each route

def test_each_route_changes_one_item_and_refuses_with_the_lints_sentence(client: TestClient, project: Path):
    r = client.post("/api/stp/option", json={"path": REL, "id": "second-batch", "summary": "A later shift."})
    assert r.status_code == 200 and r.json()["item"]["summary"] == "A later shift."
    r = client.post("/api/stp/option", json={"path": REL, "id": "second-batch", "leaves": []})
    assert r.status_code == 200 and "leaves" not in r.json()["item"]
    r = client.post("/api/stp/quantity", json={"path": REL, "id": "price", "value": 5})
    assert r.status_code == 200 and r.json()["item"]["value"] == 5
    assert any("out of date" in w for w in r.json()["warnings"])
    r = client.post("/api/stp/quantity", json={"path": REL, "symbol": "loss", "name": "Loss",
                                               "formula": "loss = flour * 2"})
    assert r.status_code == 400 and "flour" in r.json()["detail"]
    r = client.post("/api/stp/estimate", json={"path": REL, "of": "demand", "low": 100, "mid": 105, "high": 300})
    assert r.status_code == 400 and "The middle figure sits too close to the low one" in r.json()["detail"]
    r = client.post("/api/stp/estimate", json={"path": REL, "of": "wages", "under": "second-batch", "stance": "given",
                                               "by": "the baker"})
    assert r.status_code == 200 and r.json()["item"]["stance"] == "given"
    r = client.post("/api/stp/link", json={"path": REL, "between": ["oven-price", "oven-power"], "strength": 0.6})
    assert r.status_code == 200 and r.json()["item"]["id"] == "E:link/oven-price-and-power"
    assert r.json()["library_written"] is True
    r = client.post("/api/stp/passmark", json={"path": REL, "id": "few-away", "test": "turned_away <= 25"})
    assert r.status_code == 200 and r.json()["item"]["test"] == "turned_away <= 25"
    r = client.post("/api/stp/run", json={"path": REL, "trials": 200})
    assert r.status_code == 200 and r.json()["item"]["trials"] == 200 and r.json()["stage"] == "solved"
    r = client.post("/api/stp/decision", json={"path": REL, "chose": "bigger-oven", "because": "It passes 99% of days."})
    assert r.status_code == 400 and "which its run does not show" in r.json()["detail"]
    r = client.post("/api/stp/decision", json={"path": REL, "chose": "bigger-oven", "because": "One bake is enough.",
                                               "would_change": [{"quantity": "oven_price", "says": "If it cost more."}]})
    assert r.status_code == 200 and r.json()["item"]["run"] == "R:run/2"
    r = client.post("/api/stp/decision", json={"path": REL, "settle": True, "id": "S:decision/2", "by": "the baker"})
    assert r.status_code == 200
    assert stp.load(project / REL).header["solution"] in ("O:option/bigger-oven", "O:option/second-batch")
    assert client.post("/api/stp/decision", json={"path": REL}).status_code == 400
    assert client.post("/api/stp/run", content=b"not json", headers={"content-type": "application/json"}
                       ).status_code == 400
    assert not stp.lint(stp.load(project / REL)).errors


def test_an_options_short_name_and_an_option_not_run_yet(client: TestClient, project: Path):
    """Rulings 5 and 7 through the panel's routes: `short` written, changed and cleared; an option added after the
    run let in, named in `not_run_yet` and as a warning, and a new run refused until its estimates are given."""
    r = client.post("/api/stp/option", json={"path": REL, "name": "Bake rolls after ten instead of more loaves",
                                             "short": "Rolls after ten", "summary": "Rolls for the late crowd.",
                                             "sets": "cost = 0"})
    assert r.status_code == 200, r.text
    oid = r.json()["item"]["id"]
    assert r.json()["item"]["short"] == "Rolls after ten"
    assert any(w.startswith("Not run yet: Under " + oid) for w in r.json()["warnings"])
    d = client.get("/api/stp", params={"path": REL}).json()
    assert d["not_run_yet"] == [oid] and d["lint"]["errors"] == []
    assert [w["check"] for w in d["lint"]["warnings"] if w["message"].startswith("Not run yet")] == ["one-source"]
    assert next(n for n in d["items"] if n["id"] == oid)["short"] == "Rolls after ten"
    r = client.post("/api/stp/run", json={"path": REL})
    assert r.status_code == 400 and r.json()["detail"].startswith("It cannot be run yet: Under " + oid)
    r = client.post("/api/stp/option", json={"path": REL, "id": oid, "short": "Rolls"})
    assert r.status_code == 200 and r.json()["item"]["short"] == "Rolls"
    r = client.post("/api/stp/option", json={"path": REL, "id": oid, "short": "Bake rolls after ten instead of more "
                                                                             "loaves, every day"})
    assert r.status_code == 400 and "short is a shorter name for screens" in r.json()["detail"]
    r = client.post("/api/stp/option", json={"path": REL, "id": oid, "short": ""})
    assert r.status_code == 200 and "short" not in r.json()["item"]
    r = client.post("/api/stp/estimate", json={"path": REL, "of": "extra", "under": oid, "low": 10, "mid": 25,
                                               "high": 40, "floor": 0})
    assert r.status_code == 200, r.text
    assert client.post("/api/stp/run", json={"path": REL}).status_code == 200
    assert client.get("/api/stp", params={"path": REL}).json()["not_run_yet"] == []


def test_delete_removes_one_item_and_the_signal_and_the_journal_follow(client: TestClient, project: Path,
                                                                       monkeypatch: pytest.MonkeyPatch):
    traced: list[dict] = []
    from enough.routes import stp as routes_stp
    monkeypatch.setattr(routes_stp._broker, "trace", lambda project_dir, **kw: traced.append(kw))
    r = client.delete("/api/stp/item", params={"path": REL, "id": "E:link/oven-price-and-power"})
    assert r.status_code == 200 and r.json()["removed"] == ["E:link/oven-price-and-power"]
    assert traced and traced[-1]["tool"] == "stp" and traced[-1]["decision"] == "remove item (panel)"
    assert signals("stp")[-1] == {"path": REL, "kind": "stp", "source": "panel",
                                  "sha256": stp_ops.sha((project / REL).read_bytes())}
    r = client.delete("/api/stp/item", params={"path": REL, "id": "O:option/bigger-oven"})
    assert r.status_code == 400 and "does not exist" in r.json()["detail"]
    r = client.delete("/api/stp/item", params={"path": REL, "id": "E:none/x"})
    assert r.status_code == 400 and "is not an item" in r.json()["detail"]


def test_the_girraph_panels_writes_send_the_change_signal(client: TestClient, project: Path):
    path = "plans/bakery.girraph"
    r = client.post("/api/girraph/node", data={"path": path, "type": "note", "label": "Ask the regulars",
                                                "parent": "q2"})
    assert r.status_code == 200, r.text
    nid = r.json()["node"]["id"]
    assert client.patch("/api/girraph/node", data={"path": path, "id": nid, "label": "Ask them"}).status_code == 200
    assert client.post("/api/girraph/link", data={"path": path, "from": nid, "to": "q3"}).status_code == 200
    assert client.delete("/api/girraph/node", params={"path": path, "id": nid}).status_code == 200
    got = signals("girraph")
    assert len(got) == 4 and all(s["path"] == path and s["source"] == "panel" for s in got)
    assert got[-1]["sha256"] == stp_ops.sha((project / path).read_bytes())
    # The problem now sees its map moved since it was confirmed (a warning), and the panel can confirm it again.
    d = client.get("/api/stp", params={"path": REL}).json()
    assert [w["check"] for w in d["lint"]["warnings"]][:1] == ["map-moved"]
    r = client.post("/api/stp/map", json={"path": REL, "by": "the baker"})
    assert r.status_code == 200 and r.json()["said"] == "confirmed the map again"
    assert "map-moved" not in json.dumps(client.get("/api/stp", params={"path": REL}).json()["lint"])


def test_a_decision_and_its_settling_made_earlier_through_the_routes(client: TestClient, project: Path):
    r = client.post("/api/stp/decision", json={"path": REL, "chose": "bigger-oven", "because": "One bake is enough.",
                                               "on": "2026-11"})
    assert r.status_code == 200 and r.json()["item"]["on"] == "2026-11"
    r = client.post("/api/stp/decision", json={"path": REL, "settle": True, "id": "S:decision/2", "at": "2026-12-01"})
    assert r.status_code == 200 and r.json()["item"]["settled"]["at"] == "2026-12-01"
    r = client.post("/api/stp/decision", json={"path": REL, "chose": "bigger-oven", "because": "One bake is enough.",
                                               "on": "2027-01-01"})
    assert r.status_code == 400 and "after today" in r.json()["detail"]


def test_an_estimates_citation_and_a_second_settling_through_the_routes(client: TestClient, project: Path):
    """Lane XR: the estimate route takes `from` as the quantity route does; a settled decision is refused a second
    settling."""
    days = [205, 230, 244, 251, 260, 268, 281, 300, 322]
    cite = {"ref": "ref:atom/bakery//till", "field": "loaves"}
    r = client.post("/api/stp/estimate", json={"path": REL, "of": "demand", "data": days, "from": cite})
    assert r.status_code == 400 and "E:estimate/demand cites the company, but the header names none." in \
        r.json()["detail"]                                # lane XS: held to the header's company, as a quantity is
    st = stp.load(project / REL)
    st.header["company"] = {"atom": "atom/bakery"}        # Comprise links the problem to its company
    (project / REL).write_text(stp.dumps(st), encoding="utf-8")
    r = client.post("/api/stp/estimate", json={"path": REL, "of": "demand", "data": days, "from": cite})
    assert r.status_code == 200 and r.json()["item"]["from"] == cite and r.json()["item"]["stance"] == "observed"
    assert stp.load(project / REL).item("E:estimate/demand")["from"] == cite
    r = client.post("/api/stp/estimate", json={"path": REL, "of": "demand", "data": days, "from": {"where": "p. 4"}})
    assert r.status_code == 400 and "E:estimate/demand's from is neither" in r.json()["detail"]
    r = client.post("/api/stp/estimate", json={"path": REL, "of": "demand", "from": ""})
    assert r.status_code == 200 and "from" not in r.json()["item"]
    r = client.post("/api/stp/decision", json={"path": REL, "settle": True, "id": "S:decision/1", "at": "2026-12-01"})
    assert r.status_code == 400 and r.json()["detail"].startswith("S:decision/1 is already settled (at 2026-12-17")
    assert stp.load(project / REL).item("S:decision/1")["settled"]["by"] == "the baker"


# ---------------------------------------------------------------------------------------------------- lane X4

def test_merge_asks_which_position_wins_then_merges(tmp_path: Path):
    """C20 through the route: 409 with each issue the two options disagree on and both positions, then the merge."""
    from enough import tools
    project = make(tmp_path / "p", whole=False)
    for name, extra in (("add_option", dict(confirmed="yes", id="as-it-is", name="As it is", summary="As now.",
                                            baseline="yes", takes="p1")),
                        ("add_option", dict(id="second-batch", name="Second batch", summary="Later.", takes="p2")),
                        ("add_option", dict(id="bigger-oven", name="Bigger oven", summary="Big.", takes="p3"))):
        call = tools.ToolCall(name=name, path=REL, content=None, command=None, url=None, extra=extra, raw="",
                              span=(0, 0))
        assert tools._DISPATCH[name](project, call).ok
    app = create_app(project, "http://127.0.0.1:1/v1", supervise=False)
    with TestClient(app) as c:
        r = c.post("/api/stp/merge", json={"path": REL, "id": "bigger-oven", "into": "second-batch"})
        assert r.status_code == 409
        d = r.json()["detail"]
        assert d["disagree"] == [{"issue": "map#q1", "positions": {"O:option/second-batch": "map#p2",
                                                                   "O:option/bigger-oven": "map#p3"}}]
        assert d["message"].startswith("O:option/second-batch and O:option/bigger-oven disagree: on map#q1")
        assert c.post("/api/stp/merge", json={"path": REL, "id": "bigger-oven"}).status_code == 400
        r = c.post("/api/stp/merge", json={"path": REL, "id": "bigger-oven", "into": "second-batch",
                                           "wins": {"map#q1": "map#p3"}})
        assert r.status_code == 200, r.text
        assert r.json()["removed"] == ["O:option/bigger-oven"] and r.json()["item"]["takes"] == ["map#p3"]


def test_an_estimate_route_takes_around(client: TestClient, project: Path):
    cited = {"source": "Bakers' survey 2025", "where": "table 3", "value": 250}
    r = client.post("/api/stp/estimate", json={"path": REL, "of": "demand", "low": 200, "mid": 250, "high": 300,
                                               "around": cited})
    assert r.status_code == 200, r.text
    assert r.json()["item"]["around"] == cited and r.json()["item"]["stance"] == "assumed"
    r = client.post("/api/stp/estimate", json={"path": REL, "of": "demand", "stance": "given"})
    assert r.json()["item"]["around"] == cited and r.json()["item"]["stance"] == "given"


def test_renaming_an_option_through_the_route_leaves_the_run_current(client: TestClient, project: Path):
    """C21 through the route the panel's rename form sends."""
    r = client.post("/api/stp/option", json={"path": REL, "id": "second-batch", "name": "Bake again at nine",
                                             "short": "Again at nine"})
    assert r.status_code == 200, r.text
    assert client.get("/api/stp", params={"path": REL}).json()["stale"] == {"R:run/1": []}
