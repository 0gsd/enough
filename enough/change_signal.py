"""The change signal (0.9.4): one server-sent event, `file_changed`, sent when a map (`.girraph`) or a problem
(`.stp.cosm`) is written through its node-level door, by the agent's tools or by a panel's routes, so an open panel
reads it again by itself instead of waiting for a refresh button.

It rides the page's one event stream (`/api/stream`, `Session.emit`): a tool hands it back as a `ToolResult`
side effect (the server emits those after the tool runs), a route emits it itself. The payload names the path as the
request or the call gave it, the kind, who wrote (`agent` or `panel`), and the sha256 of the bytes written, so a page
that has just written those bytes itself can tell its own echo and leave it.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

EVENT = "file_changed"
KINDS = ((".stp.cosm", "stp"), (".girraph", "girraph"))


def kind_of(path: str | Path) -> str | None:
    name = str(path)
    return next((k for suffix, k in KINDS if name.endswith(suffix)), None)


def payload(rel: str, source: str, *, text: str | bytes | None = None, target: Path | None = None) -> dict[str, Any]:
    """The event's data: {path, kind, source, sha256}. The sha256 is of `text` when given, else of the file at
    `target` as it now is (empty when it cannot be read)."""
    data: bytes | None
    if text is not None:
        data = text.encode("utf-8") if isinstance(text, str) else text
    else:
        try:
            data = target.read_bytes() if target is not None else None
        except OSError:
            data = None
    return {"path": rel, "kind": kind_of(rel), "source": source,
            "sha256": hashlib.sha256(data).hexdigest() if data is not None else ""}


def side_effect(rel: str, *, text: str | bytes | None = None, target: Path | None = None) -> dict[str, Any]:
    """What an agent tool puts in `ToolResult.side_effects` after a write."""
    return {EVENT: payload(rel, "agent", text=text, target=target)}
