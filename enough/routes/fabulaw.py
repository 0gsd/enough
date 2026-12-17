"""The fabulaw's routes (0.9.4; MacroCOSM OES 18.4.11): `/api/fabulaw/*`, thin wrappers over `enough/fabulaw.py`, all
by rule. No model is asked and nothing runs as a job: a check, a bearing and a rulebook take a moment.

- `GET  /api/fabulaw/check?path=` the fabula lint of a `.fabulaw.cosm` (the generic checks and the fabulaw's sixteen),
  with its counts recounted and its formulas and cases measured.
- `GET  /api/fabulaw/bearing?path=&party=&reach=` the laws that bear on a party, `reach` given any number of times
  (ids or bare slugs); the party's residual law apart, last.
- `GET  /api/fabulaw/rulebook?path=&party=` a rulebook's text, whole or for one party, shown and not written.
- `POST /api/fabulaw/rulebook` `{path, party?}` writes the rulebook beside the fabulaw and records it in its
  `shorts` (`mode: rules`, `entailed: apart`, `party` for one party's).

Every POST sits behind the Origin gate, as every state-changing route does. The functions below are what the
readvisor's `fabulaw` tool calls too (`enough/fabula_tools.py`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request

from .. import fabula as _fabula
from .. import fabulac_job as _fj
from .. import fabulaw as _fw
from ..fabulac_job import BuildError
from .common import AppContext


def target_of(project_dir: Path, rel: str) -> Path:
    """The `.fabulaw.cosm` a request's `path` names, held inside the project. Raises BuildError (status, words)."""
    p = _fj.project_path(Path(project_dir), str(rel or ""), what="path: a .fabulaw.cosm")
    if not p.name.endswith(_fw.SUFFIX):
        raise BuildError(f"{p.name} is not a fabulaw: its name ends in {_fw.SUFFIX}")
    if not p.is_file():
        raise BuildError(f"no such fabulaw: {rel}", 404)
    return p


def check_of(project_dir: Path, rel: str) -> dict:
    """`{path, ok, errors, warnings, notes, problems: [...], counts, closure, measure}`."""
    p = target_of(project_dir, rel)
    rep = _fabula.lint(p)
    law = _fw.Law.of_file(p)
    probs = [{"check": x.check, "severity": x.severity, "item": x.item, "field": x.field, "message": x.message}
             for x in rep.problems()]
    return {"path": _fj.rel_of(Path(project_dir), p), "ok": rep.ok, "errors": len(rep.errors),
            "warnings": len(rep.warnings), "notes": len(rep.notes), "problems": probs,
            "counts": _fw.counts_of(law), "closure": _fw.closure_of(law), "measure": _fw.measure(law)}


def bearing_of(project_dir: Path, rel: str, party: str, reaches: list[str] | tuple[str, ...] = ()) -> dict:
    p = target_of(project_dir, rel)
    if not (party or "").strip():
        raise BuildError("bearing needs a party: a C:party id, or its slug")
    try:
        return _fw.bearing(p, party, list(reaches))
    except ValueError as e:
        raise BuildError(str(e)) from None


def rulebook_text(project_dir: Path, rel: str, party: str | None = None) -> str:
    p = target_of(project_dir, rel)
    try:
        return _fw.rulebook(p, party or None)
    except ValueError as e:
        raise BuildError(str(e)) from None


def entail(project_dir: Path, rel: str, party: str | None = None) -> dict:
    """Write the rulebook beside the fabulaw and record it: `{path, entry, lines, recorded}` (paths project-relative)."""
    p = target_of(project_dir, rel)
    try:
        got = _fw.entail_rulebook(p, party or None)
    except ValueError as e:
        raise BuildError(str(e)) from None
    entry = dict(got["entry"])
    entry["at"] = entry["at"].isoformat().replace("+00:00", "Z")
    return {"path": _fj.rel_of(Path(project_dir), got["path"]), "entry": entry, "lines": got["lines"],
            "recorded": got["recorded"]}


def build_router(ctx: AppContext) -> APIRouter:
    router = APIRouter()
    project_dir = Path(ctx.project_dir)

    def call(fn, *args: Any) -> Any:
        try:
            return fn(project_dir, *args)
        except BuildError as e:
            raise HTTPException(e.status, str(e)) from None

    @router.get("/api/fabulaw/check")
    def fabulaw_check(path: str = Query(...)) -> dict:
        return call(check_of, path)

    @router.get("/api/fabulaw/bearing")
    def fabulaw_bearing(path: str = Query(...), party: str = Query(...),
                        reach: list[str] = Query(default=[])) -> dict:
        return call(bearing_of, path, party, reach)

    @router.get("/api/fabulaw/rulebook")
    def fabulaw_rulebook_text(path: str = Query(...), party: str | None = Query(default=None)) -> dict:
        return {"text": call(rulebook_text, path, party)}

    @router.post("/api/fabulaw/rulebook")
    async def fabulaw_rulebook(request: Request) -> dict:
        try:
            body = await request.json()
        except ValueError:
            body = None
        if not isinstance(body, dict):
            raise HTTPException(400, "the body is a JSON object")
        party = body.get("party")
        return call(entail, str(body.get("path") or ""), party if isinstance(party, str) else None)

    return router


__all__ = ["bearing_of", "build_router", "check_of", "entail", "rulebook_text", "target_of"]
