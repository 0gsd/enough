"""A `TypeError` raised inside a route-aware `canon_mode` surfaces everywhere a job decides its mode (0.9.3, tracker
`canon-mode-typeerror-fallbacks`).

0.9.2 mended the Thym router (`thym_api.takes_route`, held in `test_ty_findings.py`). Five more places called
`canon_mode(route)` and, on any `TypeError`, called `canon_mode()` again without the route: the fabulac and fabulam
routes (`routes/fabulac.decide_mode`), the composure scaffold route, the dialectic settle route, and the fabulac and
fabulap jobs. They now read the signature once with `takes_route`. The routes' own function is called here; the four
closures are held by a guard over enough's source that no `try` around a `canon_mode` call catches a `TypeError`.
"""
from __future__ import annotations

import ast
import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException

from enough.routes.fabulac import decide_mode

ENOUGH = Path(__file__).resolve().parent.parent / "enough"


def _decide(canon_mode, body=None, route="local"):
    return asyncio.run(decide_mode(canon_mode, body or {}, route))


def test_a_type_error_inside_canon_mode_surfaces_from_decide_mode():
    seen: list = []

    async def faulty(route: str | None = None) -> tuple[str, str]:
        seen.append(route)
        if route is not None:
            raise TypeError("a fault inside canon_mode")
        return "rules", "the fault was swallowed"

    with pytest.raises(TypeError, match="a fault inside canon_mode"):
        _decide(faulty, route="cloud")
    assert seen == ["cloud"]                              # called once, with the route, never again bare


def test_decide_mode_gives_a_route_aware_canon_mode_its_route():
    seen: list = []

    async def routed(route: str) -> tuple[str, str]:
        seen.append(route)
        return "model", "a model answers"

    assert _decide(routed, route="cloud") == ("model", "a model answers")
    assert seen == ["cloud"]


def test_decide_mode_still_calls_a_canon_mode_without_a_route_bare():
    seen: list = []

    async def bare() -> tuple[str, str]:
        seen.append("bare")
        return "rules", "no model here"

    with pytest.raises(HTTPException) as e:
        _decide(bare, body={"mode": "model"})
    assert e.value.status_code == 409 and "no model here" in e.value.detail
    assert seen == ["bare"]


def _calls_canon_mode(node: ast.AST) -> bool:
    return any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "canon_mode"
               for n in ast.walk(node))


def _catches_type_error(handler: ast.ExceptHandler) -> bool:
    t = handler.type
    names = t.elts if isinstance(t, ast.Tuple) else [t] if t is not None else []
    return t is None or any(isinstance(n, ast.Name) and n.id in ("TypeError", "Exception", "BaseException")
                            for n in names)


def test_no_try_around_a_canon_mode_call_catches_a_type_error():
    found = []
    for path in sorted(ENOUGH.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Try) and any(_calls_canon_mode(s) for s in node.body):
                if any(_catches_type_error(h) for h in node.handlers):
                    found.append(f"{path.relative_to(ENOUGH.parent)}:{node.lineno}")
    assert not found, "a try around canon_mode(...) catches TypeError; use thym_api.takes_route: " + ", ".join(found)
