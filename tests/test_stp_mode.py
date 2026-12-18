"""Solution To Problem mode (0.9.4, tracker `stp-mode`): the probability-manager readvisor and the girraph-merirmaid
skill both on.

Pinned here: the joint face (`<!-- face: skill + readvisor: name -->`) in a paradigm's and a skill's text, the
mode's two halves each switching the mode's instructions and tools off, the refusal an STP tool gives out of the
mode, and the sidebar's line. The prompt's weight in and out of the mode is `test_prompt_weight.py`'s.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from starlette.testclient import TestClient

from enough import prompt, skeleton
from enough.server import create_app

REPO_ROOT = Path(__file__).resolve().parents[1]
PART3 = "# Part 3 — Solution To Problem"


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    proj = tmp_path / "project"
    proj.mkdir()
    skeleton.ensure_skeleton(proj)
    return proj


def _own_paradigm(rness: Path, inner: str) -> None:
    """Give the project its own text-planning with a mode face appended. The
    project's file is a link into the install's defaults: it is replaced by
    a real copy first, never written through."""
    p = rness / "paradigms" / "text-planning.md"
    text = p.read_text(encoding="utf-8")
    p.unlink()
    p.write_text(text + f"\n<!-- face: {prompt.STP_FACE} -->{inner}<!-- /face -->\n", encoding="utf-8")
    assert not p.is_symlink()


def _set(project: Path, *, skill: bool, readvisor: bool) -> None:
    rness = project / "rness"
    prompt.set_skill_enabled(rness, prompt.STP_SKILL, skill)
    prompt.set_role_enabled(rness, prompt.STP_READVISOR, readvisor)


# ---------------------------------------------------------------------------
# 1. The face block, parsed
# ---------------------------------------------------------------------------

def test_face_terms_reads_skills_and_readvisors():
    assert prompt.face_terms("translator") == [("skill", "translator")]
    assert prompt.face_terms("girraph-merirmaid + readvisor: probability-manager") == [
        ("skill", "girraph-merirmaid"), ("readvisor", "probability-manager")]
    assert prompt.face_terms("readvisor:open-skeptic") == [("readvisor", "open-skeptic")]
    assert not prompt.face_is_joint("translator")
    assert prompt.face_is_joint("a + b") and prompt.face_is_joint("readvisor: x")
    assert prompt.STP_FACE == "girraph-merirmaid + readvisor: probability-manager"


@pytest.mark.parametrize("opening", [
    "<!-- face: girraph-merirmaid + readvisor: probability-manager -->",
    "<!--face:girraph-merirmaid+readvisor:probability-manager-->",
    "<!--  face:  girraph-merirmaid  +  readvisor:  probability-manager  -->",
])
def test_the_face_pattern_reads_a_joint_face_however_it_is_spaced(opening: str):
    body = f"before\n{opening}\nonly in the mode\n<!-- /face -->\nafter\n"
    m = prompt._FACE_RE.search(body)
    assert m and prompt.face_terms(m.group(1)) == [
        ("skill", "girraph-merirmaid"), ("readvisor", "probability-manager")]
    on = prompt.apply_faces(body, lambda s: True, lambda r: True)
    off = prompt.apply_faces(body, lambda s: True, lambda r: False)
    assert "only in the mode" in on and "only in the mode" not in off
    assert "before" in off and "after" in off and "face" not in off


def test_a_joint_face_rides_only_when_every_name_in_it_is_on():
    body = ("head\n<!-- face: sk + readvisor: rv -->\nJOINT\n<!-- /face -->\n"
            "<!-- face: sk -->\nSIMPLE\n<!-- /face -->\ntail\n")
    for skill_on in (False, True):
        for rv_on in (False, True):
            out = prompt.apply_faces(body, lambda s, v=skill_on: v, lambda r, v=rv_on: v)
            assert ("JOINT" in out) == (skill_on and rv_on), (skill_on, rv_on)
            assert ("SIMPLE" in out) == skill_on
    # without a readvisor callback no readvisor is on
    assert "JOINT" not in prompt.apply_faces(body, lambda s: True)


def test_a_joint_face_takes_no_part_in_the_both_and_none_lines():
    """Those lines are about skills that compete for one paradigm; a mode's face is not one of them."""
    only_joint = "x\n<!-- face: a + readvisor: r -->\nJ\n<!-- /face -->\n"
    assert prompt.apply_faces(only_joint, lambda s: False) == "x\n"
    assert "None of the skills" not in prompt.apply_faces(only_joint, lambda s: False)
    two = ("<!-- face: a -->\nA\n<!-- /face -->\n<!-- face: a + readvisor: r -->\nJ\n<!-- /face -->\n")
    out = prompt.apply_faces(two, lambda s: True, lambda r: True)
    assert "both on" not in out and "A" in out and "J" in out
    none = prompt.apply_faces(two, lambda s: False, lambda r: True)
    assert "None of the skills this paradigm leans on is on (`a`)." in none and "J" not in none


def test_a_paradigm_s_joint_face_follows_the_readvisor(project: Path):
    rness = project / "rness"
    _own_paradigm(rness, "\nPARADIGM-IN-THE-MODE\n")
    prompt.set_active_paradigms(rness, ["text-planning"])
    _set(project, skill=True, readvisor=False)
    assert "PARADIGM-IN-THE-MODE" not in prompt.assemble_system_prompt(project)
    _set(project, skill=True, readvisor=True)
    assert "PARADIGM-IN-THE-MODE" in prompt.assemble_system_prompt(project)


# ---------------------------------------------------------------------------
# 2. The mode: both halves, and either one off drops it
# ---------------------------------------------------------------------------

def test_the_readvisor_ships_and_is_off_by_default(project: Path):
    names = {n: on for n, on, _tip in prompt.list_roles(project / "rness")}
    assert names.get("probability-manager") is False
    mode = prompt.stp_mode(project)
    assert mode == prompt.StpMode(False, False, False, True, False)


@pytest.mark.parametrize("skill,readvisor", [(False, False), (True, False), (False, True), (True, True)])
@pytest.mark.parametrize("profile", ["chat", "lean"])
def test_the_mode_s_instructions_and_tools_ride_only_with_both_on(project: Path, skill: bool, readvisor: bool,
                                                                  profile: str):
    _set(project, skill=skill, readvisor=readvisor)
    on = skill and readvisor
    assert prompt.stp_mode_on(project) is on
    text = prompt.assemble_system_prompt(project, profile=profile)
    tools = prompt.tool_instructions(project, lean=profile == "lean")
    block = prompt.STP_LEAN_INSTRUCTIONS if profile == "lean" else prompt.STP_TOOL_INSTRUCTIONS
    assert (block.strip() in tools) is on and (block.strip() in text) is on
    for name in prompt.STP_TOOL_NAMES:
        assert (name in text) is on, (name, skill, readvisor)
    assert ("Solution To Problem mode is on" in text) is on
    if profile == "chat":
        assert (PART3 in text) is on
        # the stopping rule's new sentence rides with the skill, mode or not
        assert ("the Options step opens" in text) is skill
    else:
        assert PART3 not in text   # the skill is an index line in lean; Part 3 is one read_file away
    assert ("## Readvisor: Probability Manager" in text) is readvisor


def test_the_stp_tools_are_refused_out_of_the_mode(project: Path):
    for skill, readvisor in ((False, False), (True, False), (False, True)):
        _set(project, skill=skill, readvisor=readvisor)
        for name in prompt.STP_TOOL_NAMES:
            why = prompt.stp_tool_refusal(project, name)
            assert why and "Solution To Problem mode" in why
            assert ("probability-manager readvisor" in why) is not readvisor
            assert ("girraph-merirmaid skill" in why) is not skill
    _set(project, skill=True, readvisor=True)
    assert all(prompt.stp_tool_refusal(project, n) is None for n in prompt.STP_TOOL_NAMES)
    _set(project, skill=False, readvisor=False)
    assert prompt.stp_tool_refusal(project, "read_girraph") is None


def test_a_stp_file_with_the_mode_off_is_named_in_both_profiles(project: Path):
    (project / "plans").mkdir()
    (project / "plans" / "bakery.stp.cosm").write_text("oes: stp/1\n", encoding="utf-8")
    assert prompt.stp_mode(project).files and prompt._girraph_present(project)
    for lean in (False, True):
        tools = prompt.tool_instructions(project, lean=lean)
        assert prompt.STP_ABSENT_INSTRUCTIONS.strip() in tools
        assert not any(n in tools for n in prompt.STP_TOOL_NAMES)
    _set(project, skill=True, readvisor=True)
    for lean in (False, True):
        assert prompt.STP_ABSENT_INSTRUCTIONS.strip() not in prompt.tool_instructions(project, lean=lean)


def test_the_skill_s_text_keeps_its_rules():
    text = (REPO_ROOT / "defaults" / "skills" / "girraph-merirmaid" / "SKILL.md").read_text(encoding="utf-8")
    assert "Never propose interventions" in text and "while the map is unconfirmed" in text
    assert "in Solution To Problem mode the Options step opens" in text
    assert text.count(f"<!-- face: {prompt.STP_FACE} -->") == 1
    part3 = text.split(f"<!-- face: {prompt.STP_FACE} -->", 1)[1].split("<!-- /face -->", 1)[0]
    for step in ("## Options", "## Estimates", "## Run", "## Decision", "## Solution"):
        assert step in part3, step
    assert "As it is" in part3 and "assumed" in part3 and "passmark" in part3
    assert "target" not in part3.lower() and "choice" not in part3.lower()


def test_the_harness_guide_has_the_stp_topic():
    assert prompt.harness_guides()["stp"] == prompt.STP_TOOL_INSTRUCTIONS
    assert "(guide: stp)" in prompt.STP_LEAN_INSTRUCTIONS


# ---------------------------------------------------------------------------
# 3. The sidebar
# ---------------------------------------------------------------------------

@pytest.fixture()
def client(project: Path):
    app = create_app(project, "http://127.0.0.1:1/v1", supervise=False)
    with TestClient(app) as c:
        yield c


def test_the_sidebar_says_nothing_for_a_project_that_never_touches_stp(client: TestClient, project: Path):
    assert "mode-note" not in client.get("/api/roles").text
    assert "mode-note" not in client.get("/api/skills").text
    _set(project, skill=True, readvisor=False)     # the skill alone, for mapping, is not nagged
    assert "mode-note" not in client.get("/api/roles").text
    assert "mode-note" not in client.get("/api/skills").text
    assert client.get("/api/stp-mode").json() == {
        "on": False, "skill": True, "readvisor": False, "readvisor_present": True, "files": False,
        "min_window": 16384, "window": None, "window_refusal": None,
        "skill_name": "girraph-merirmaid", "readvisor_name": "probability-manager"}


def test_the_sidebar_says_the_mode_is_on_and_why(client: TestClient, project: Path):
    _set(project, skill=False, readvisor=True)
    assert 'data-stp-mode="want-skill"' in client.get("/api/roles").text
    assert 'data-stp-mode="want-skill"' in client.get("/api/skills").text
    _set(project, skill=True, readvisor=True)
    for path in ("/api/roles", "/api/skills"):
        html = client.get(path).text
        assert 'data-stp-mode="on"' in html
        assert "Solution To Problem is on: probability-manager with girraph-merirmaid." in html
    assert client.get("/api/stp-mode").json()["on"] is True


def test_a_stp_file_with_the_readvisor_off_offers_the_readvisor(client: TestClient, project: Path):
    (project / "bakery.stp.cosm").write_text("oes: stp/1\n", encoding="utf-8")
    roles = client.get("/api/roles").text
    assert 'data-stp-mode="want-both"' in roles and 'data-stp-files="1"' in roles
    assert "turn on probability-manager and the girraph-merirmaid skill" in roles
    assert "mode-note" not in client.get("/api/skills").text
    _set(project, skill=True, readvisor=False)
    for path in ("/api/roles", "/api/skills"):
        html = client.get(path).text
        assert 'data-stp-mode="want-readvisor"' in html
        assert "turn on probability-manager to work on it" in html


# ---------------------------------------------------------------------------
# 3a. The window the mode needs (checkpoint B ruling 13)
# ---------------------------------------------------------------------------

def test_the_mode_needs_a_16k_window_and_says_so_below_it(project: Path):
    assert prompt.STP_MODE_MIN_WINDOW == 16_384
    _set(project, skill=True, readvisor=False)
    assert prompt.stp_window_refusal(project, 8192) is None                  # the mode off: nothing to refuse
    _set(project, skill=True, readvisor=True)
    said = prompt.stp_window_refusal(project, 8192)
    assert said == ("Solution To Problem needs a model window of 16k tokens or more, and this model's is 8,192. "
                    "Choose a larger window or another model in the model settings, or turn off probability-manager "
                    "to talk without the mode.")
    assert prompt.stp_window_refusal(project, 16_383) is not None
    for fits in (16_384, 32_768, None, 0):                                    # None: unknown (a cloud model)
        assert prompt.stp_window_refusal(project, fits) is None, fits


def test_a_turn_in_the_mode_below_16k_does_not_start(project: Path, monkeypatch: pytest.MonkeyPatch):
    import asyncio
    import json
    from types import SimpleNamespace

    from enough import server
    from enough.server import Session

    async def never(*_a, **_k):
        raise AssertionError("the model was asked")
    monkeypatch.setattr(server, "_drive_message", never)
    _set(project, skill=True, readvisor=True)

    def turn(ctx: int) -> list[tuple[str, dict]]:
        s = Session(project_dir=project, llm_url="http://127.0.0.1:1/v1")
        s.supervisor = SimpleNamespace(current_ctx=ctx)

        async def go() -> list[tuple[str, dict]]:
            q: asyncio.Queue = asyncio.Queue()
            s.subscribers.append(q)
            await server._run_turn(s, "how many loaves?")
            out = []
            while not q.empty():
                e = q.get_nowait()
                out.append((e["event"], json.loads(e["data"])))
            return out
        return asyncio.run(go())

    events = turn(8192)
    assert [e for e, _ in events] == ["error", "done"]
    assert events[0][1] == {"message": prompt.stp_window_refusal(project, 8192), "kind": "stp_window"}
    monkeypatch.setattr(server, "_drive_message", lambda *a, **k: asyncio.sleep(0))
    assert "stp_window" not in json.dumps(turn(16_384))                       # a 16k window starts the turn


def test_the_sidebar_and_the_mode_route_say_the_window_is_too_small(client: TestClient, project: Path):
    _set(project, skill=True, readvisor=True)
    client.app.state.session.last_usage = {"ctx": 8192}
    d = client.get("/api/stp-mode").json()
    assert d["on"] is True and d["window"] == 8192 and d["min_window"] == 16384
    assert d["window_refusal"].startswith("Solution To Problem needs a model window of 16k tokens or more")
    html = client.get("/api/roles").text
    assert 'data-stp-mode="small-window"' in html and "needs a model window of 16k tokens or more" in html
    client.app.state.session.last_usage = {"ctx": 32768}
    assert client.get("/api/stp-mode").json()["window_refusal"] is None
    assert 'data-stp-mode="on"' in client.get("/api/roles").text


def test_a_mode_face_is_not_a_paradigm_s_presumed_face(client: TestClient, project: Path):
    rness = project / "rness"
    _own_paradigm(rness, "\nX\n")
    prompt.set_active_paradigms(rness, ["text-planning"])
    html = client.get("/api/paradigm").text
    assert "readvisor:" not in html and "no face" not in html


# ---------------------------------------------------------------------------
# 4. The readvisor's documents
# ---------------------------------------------------------------------------

def test_the_probability_manager_passes_the_shape_and_keeps_the_rulings():
    d = REPO_ROOT / "defaults" / "readvisors" / "probability-manager"
    agent = (d / "AGENT.md").read_text(encoding="utf-8")
    motiv = (d / "MOTIVATION.md").read_text(encoding="utf-8")
    assert prompt.readvisor_shape(agent, motiv) == []
    assert agent.startswith("# Probability Manager\n")
    tip = prompt._extract_enough_tooltip(agent)
    assert "probability-manager" in tip and "Solution To Problem" in tip
    # the owner's rulings of 2026-12-17, each said in the persona
    flat = " ".join(agent.split()).lower()
    for said in ("One quantity a turn", "a low, a middle and a high", "marked assumed",
                 "An assumed figure passing for the person's", "a chance with no passmark",
                 "never say which one they should pick", '"as it is"',
                 "confirm it before it becomes the solution"):
        assert said.lower() in flat, said
    # the standard's terms appear once, as the thing not said; the old words not at all
    assert agent.count("SIP") == 1 and "metalog" in agent and "SIP" not in motiv
    for old in ("target", "choice"):
        assert old not in agent.lower() and old not in motiv.lower(), old


def test_the_dispatcher_refuses_a_stp_tool_out_of_the_mode_and_runs_it_in_it(project: Path):
    """The lanes met (0.9.4): `tools.execute` asks `stp_tool_refusal` before it looks a runner up, so a tool the
    prompt does not offer is not run either; in the mode the same call reaches lane ST's runner."""
    from enough import tools
    call = tools.ToolCall(name="read_stp", path="plans/none.stp.cosm", content=None, command=None, url=None,
                          extra={}, raw="", span=(0, 0))
    _set(project, skill=True, readvisor=False)
    off = tools.execute(project, call)
    assert not off.ok and "Solution To Problem mode" in off.body and "probability-manager" in off.body
    _set(project, skill=True, readvisor=True)
    on = tools.execute(project, call)
    assert "Solution To Problem mode" not in on.body
