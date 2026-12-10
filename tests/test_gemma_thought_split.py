"""Gemma 4's thinking, split by enough, and thinking that counts as activity (0.9.3, tracker `gemma-reasoning-split`).

The 0.9.2 model run (docs/v092-landed-E.md, "Found on the way" 1 and 2) found two faults on Gemma 4 12B:

- llama-server's own reasoning split lost what the model wrote after an empty second thought channel (about 1,550
  tokens with no delta, then `length`). With `reasoning_format: none` the raw output ends
  `<channel|><|channel>thought\\n<channel|><|tool_call>call:read_file{...}<tool_call|>`. enough now asks for the raw
  output for Gemma 4 and drops the `<|channel>thought ... <channel|>` spans itself (`llm.ThoughtFilter`).
- `server.py`'s 180-second inactivity timeout counted all thinking as silence. A reasoning delta, or a thought span
  enough drops, now restarts the timer (`stream_chat(heartbeat=True)` yields an empty chunk; the turn shows nothing).

No model can run here: the stream is the recorded text, cut at every character, and an httpx stand-in for
llama-server. What a model run must confirm is in docs/v093-landed-E.md.
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx
import pytest

from enough import llm, models, server
from enough import tools as T

READ = "rness/paradigms/transcognition.md"

#: The tail the 0.9.2 run recorded with the split off (lean `tcwd-fabulac`), after a thinking that ends "Let's start
#: by reading the transcognition paradigm." (the start of the first thought is written here as the opener the model
#: emits; the run recorded only the tail).
RECORDED = ("<|channel>thought\nThe person wants a fabulac. Let's start by reading the transcognition paradigm."
            "<channel|><|channel>thought\n<channel|>"
            f"<|tool_call>call:read_file{{path:{READ}}}<tool_call|>")
CALL = f"<|tool_call>call:read_file{{path:{READ}}}<tool_call|>"


def _stream(text: str, cuts: list[int]) -> tuple[str, list[bool]]:
    f = llm.ThoughtFilter()
    out, thinking, prev = [], [], 0
    for c in cuts + [len(text)]:
        visible, t = f.feed(text[prev:c])
        out.append(visible)
        thinking.append(t)
        prev = c
    out.append(f.finish())
    return "".join(out), thinking


# ---------------------------------------------------------------------------------------------------- the filter

def test_the_recorded_raw_output_keeps_the_call_after_an_empty_thought():
    assert llm.split_thought(RECORDED) == CALL
    calls = T.parse_tool_calls(llm.split_thought(RECORDED))
    assert [(c.name, c.path) for c in calls] == [("read_file", READ)]


@pytest.mark.parametrize("text,want", [
    (RECORDED, CALL),
    ("<|channel>thought\nhm<channel|>Hello there.", "Hello there."),
    ("<|channel>thought\nhm<channel|>\n\nHello <b>there</b>.\n", "Hello <b>there</b>.\n"),
    ("No thinking at all, a < sign and a | bar.", "No thinking at all, a < sign and a | bar."),
    ("Before.<|channel>thought\nmid<channel|> After.", "Before. After."),
    ("<|channel>thought\nran out of budget inside the thought", ""),
    ("<|channel>final\nleft as written<channel|>", "<|channel>final\nleft as written<channel|>"),
    ("ends on half a marker <|chan", "ends on half a marker <|chan"),
])
def test_every_cut_of_the_stream_gives_the_same_text(text, want):
    assert llm.split_thought(text) == want
    for i in range(len(text) + 1):
        assert _stream(text, [i])[0] == want, i
    assert _stream(text, list(range(1, len(text))))[0] == want      # one character a chunk


def test_a_chunk_of_thinking_says_so_and_shows_nothing():
    f = llm.ThoughtFilter()
    assert f.feed("<|channel>thought\nWait, I'll read it.") == ("", True)
    assert f.feed(" Wait, I'll just respond.") == ("", True)
    assert f.feed("<channel|>Done") == ("Done", True)
    assert f.feed(" here.") == (" here.", False)
    assert f.finish() == ""


# ---------------------------------------------------------------------------------------------------- stream_chat

def _sse(deltas: list[dict], *, finish: str = "stop") -> bytes:
    lines = [f"data: {json.dumps({'choices': [{'delta': d}]})}\n\n" for d in deltas]
    lines.append(f"data: {json.dumps({'choices': [{'delta': {}, 'finish_reason': finish}]})}\n\n")
    lines.append("data: [DONE]\n\n")
    return "".join(lines).encode()


def _collect(deltas: list[dict], **kw) -> tuple[list[str], dict]:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content))
        return httpx.Response(200, content=_sse(deltas), headers={"content-type": "text/event-stream"})

    async def go() -> list[str]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return [c async for c in llm.stream_chat("http://llama.test", [{"role": "user", "content": "hi"}],
                                                     client=client, **kw)]
    return asyncio.run(go()), seen


def _pieces(text: str, n: int = 7) -> list[dict]:
    return [{"content": text[i:i + n]} for i in range(0, len(text), n)]


def test_raw_thought_asks_for_the_raw_output_and_drops_the_spans():
    chunks, payload = _collect(_pieces(RECORDED), raw_thought=True)
    assert payload["reasoning_format"] == "none"
    assert "".join(chunks) == CALL and "" not in chunks


def test_raw_thought_with_a_heartbeat_yields_an_empty_chunk_for_thinking():
    chunks, _ = _collect(_pieces(RECORDED), raw_thought=True, heartbeat=True)
    assert "".join(chunks) == CALL
    assert chunks[0] == "" and chunks.count("") >= 5                 # the thinking, as activity


def test_without_raw_thought_the_payload_and_the_stream_are_as_before():
    deltas = [{"reasoning_content": "Thinking."}, {"reasoning_content": " More."}, {"content": "Hello."}]
    chunks, payload = _collect(deltas)
    assert "reasoning_format" not in payload and chunks == ["Hello."]
    assert _collect(deltas, heartbeat=True)[0] == ["", "", "Hello."]
    assert _collect(deltas, include_reasoning=True, heartbeat=True)[0] == ["Thinking.", " More.", "Hello."]


def test_a_gemma_4_slot_is_split_by_enough_and_a_qwen_slot_is_not(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(models, "REGISTRY_TEMPLATE", Path(__file__).resolve().parent.parent / "defaults" / "models.json")
    fams = {m: server._model_family(m) for m in ("g40-04", "g40-12", "g40-26", "q35-09", "opro-api", None)}
    assert fams["g40-04"] == fams["g40-12"] == fams["g40-26"] == "gemma-4"
    assert [m for m, f in fams.items() if f in llm.RAW_THOUGHT_FAMILIES] == ["g40-04", "g40-12", "g40-26"]


# ---------------------------------------------------------------------------------------------------- the timer

class _SlowThinker:
    """A llama-server stand-in that thinks (reasoning deltas, or raw thought text) for a while before it answers,
    each piece `gap` seconds after the last: longer in all than the patched timeout, each gap shorter."""

    def __init__(self, deltas: list[dict], gap: float) -> None:
        self.deltas, self.gap, self.payloads = deltas, gap, []

    def transport(self) -> httpx.MockTransport:
        async def body():
            for d in self.deltas:
                await asyncio.sleep(self.gap)
                yield f"data: {json.dumps({'choices': [{'delta': d}]})}\n\n".encode()
            yield b"data: [DONE]\n\n"

        def handler(request: httpx.Request) -> httpx.Response:
            self.payloads.append(json.loads(request.content))
            return httpx.Response(200, content=body(), headers={"content-type": "text/event-stream"})
        return httpx.MockTransport(handler)


class _Stop(Exception):
    pass


def _turn(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: _SlowThinker, current: str):
    monkeypatch.setattr(models, "LIVE_STATE", tmp_path / "config" / "models.json")
    monkeypatch.setattr(models, "REGISTRY_TEMPLATE", Path(__file__).resolve().parent.parent / "defaults" / "models.json")
    models.save_state({"current": current})
    monkeypatch.setattr(server, "LLM_STREAM_INACTIVITY_TIMEOUT", 0.3)
    proj = tmp_path / "project"
    proj.mkdir()
    s = server.Session(project_dir=proj, llm_url="http://llama.test")
    s.client = httpx.AsyncClient(transport=fake.transport())

    async def go() -> list[dict]:
        q: asyncio.Queue = asyncio.Queue()
        s.subscribers.append(q)
        try:
            await server._drive_message(s, "hi", "SYSTEM")
        except _Stop:
            pass
        finally:
            await s.client.aclose()
        out = []
        while not q.empty():
            e = q.get_nowait()
            out.append({"event": e["event"], **json.loads(e["data"])})
        return out
    return asyncio.run(go()), s


def test_reasoning_deltas_keep_a_long_thinking_turn_alive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    fake = _SlowThinker([{"reasoning_content": "Wait, I'll read it. "}] * 8 + [{"content": "Hello."}], gap=0.1)
    events, s = _turn(tmp_path, monkeypatch, fake, "q35-09")
    assert [e["text"] for e in events if e["event"] == "token"] == ["Hello."]
    assert s.history[-1] == {"role": "assistant", "content": "Hello."}
    assert "reasoning_format" not in fake.payloads[0]


def test_a_gemma_4_turn_drops_its_thought_and_keeps_the_call(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # The whole raw reply, a few characters a chunk, slower in all than the timeout: the thought keeps it alive,
    # the thought is never shown, and the call after the empty thought is what the turn keeps.
    fake = _SlowThinker(_pieces(RECORDED, 12), gap=0.02)
    monkeypatch.setattr(server, "_handle_tool", _no_tool := _NoTool())
    events, s = _turn(tmp_path, monkeypatch, fake, "g40-12")
    assert fake.payloads[0]["reasoning_format"] == "none"
    tokens = "".join(e["text"] for e in events if e["event"] == "token")
    assert tokens == CALL and "thought" not in tokens
    assert s.history[1] == {"role": "assistant", "content": CALL}
    assert [(c.name, c.path) for c in _no_tool.calls] == [("read_file", READ)]


class _NoTool:
    """Stands in for the tool runner: records the call and ends the turn."""

    def __init__(self) -> None:
        self.calls: list = []

    async def __call__(self, session, call, log) -> None:
        self.calls.append(call)
        raise _Stop


def test_silence_still_times_out(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    fake = _SlowThinker([{"content": "Hel"}, {"content": "lo."}], gap=0.5)
    with pytest.raises(asyncio.TimeoutError):
        _turn(tmp_path, monkeypatch, fake, "q35-09")
