"""The Solution To Problem panel's routes (`/api/stp*`, lane ST, 0.9.4).

The same operations the agent's STP tools run (`enough/stp_ops.py`), through the same door (`stp_ops.apply`: whole
read, change, lint, write, under one lock per path), so a panel edit and an agent edit interleave item by item, and
a run started here writes the same record as one started by `run_stp`. Paths are held inside the project by the
shared guard (`ctx._resolve_project_path`); a write first makes a linked shared folder the project's own. Every
change is journaled through the broker's trace, as the girraph panel's are, and sent to the page as the change signal
(`enough/change_signal.py`). Bodies are JSON: a field left out is left as it is, an empty one is cleared.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path
from typing import Any, Callable

from fastapi import APIRouter, HTTPException, Query, Request

from .. import broker as _broker
from .. import change_signal, stp, stp_ops
from .common import AppContext


def fitted(st: stp.Stp, library: bytes | None) -> dict[str, dict[str, float]]:
    """For each estimate fitted from data, the low, middle and high the run draws: the library's own p10, p50 and p90
    of that estimate's trials, as `sipmath.write_library` wrote them in its metadata. Read from the file beside the
    problem, never worked out again; an estimate whose library has no such figures (none written yet, or not a
    library) gets none."""
    if library is None:
        return {}
    try:
        lib = json.loads(library.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError):
        return {}
    sips = lib.get("sips") if isinstance(lib, dict) else None
    meta = {s.get("name"): s.get("metadata") for s in sips or [] if isinstance(s, dict)}
    out: dict[str, dict[str, float]] = {}
    for e in st.items("estimate"):
        m = meta.get(stp.sip_name(e["id"])) if "data" in e else None
        figs = [m.get(k) for k in ("p10", "p50", "p90")] if isinstance(m, dict) else []
        if len(figs) == 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in figs):
            out[e["id"]] = {"low": figs[0], "mid": figs[1], "high": figs[2]}
    return out


class _Disagree(Exception):
    """A merge refused because the two options disagree on an issue: the merge route answers 409 with `disagree`."""

    def __init__(self, e: stp_ops.MergeRefused):
        super().__init__(str(e))
        self.disagree = e.disagree


def build_router(ctx: AppContext) -> APIRouter:
    router = APIRouter()
    project_dir = ctx.project_dir

    def _path(path: str, *, write: bool = False) -> Path:
        if not path or not path.endswith(stp_ops.SUFFIX):
            raise HTTPException(400, f"not a {stp_ops.SUFFIX} path")
        target = ctx._resolve_project_path(path)
        if write:
            ctx._own_linked_folders(path, file=True)
        return target

    async def _body(request: Request) -> dict[str, Any]:
        try:
            body = await request.json()
        except ValueError:
            raise HTTPException(400, "the body is JSON") from None
        if not isinstance(body, dict):
            raise HTTPException(400, "the body is a JSON object")
        return body

    async def _apply(path: str, what: str, op: Callable[[stp.Stp | None, stp_ops.Beside], stp_ops.Change],
                     *, map_name: str | None = None, args: dict | None = None) -> dict[str, Any]:
        target = _path(path, write=True)
        try:
            r = await asyncio.to_thread(stp_ops.apply, target, op, map_name=map_name)
        except stp_ops.MergeRefused as e:
            raise _Disagree(e) from None
        except stp.StpError as e:
            raise HTTPException(400, str(e)) from None
        ch = r.change
        _broker.trace(project_dir, tool="stp", decision=f"{what} (panel)",
                      args={"path": path, **(args or {}), **({"id": ch.item["id"]} if ch.item else {})},
                      result_ok=True, result_summary=ch.said)
        await ctx.session.emit(change_signal.EVENT, change_signal.payload(path, "panel", text=r.text))
        out: dict[str, Any] = {"path": path, "said": ch.said, "item": ch.item, "removed": ch.removed,
                               "stage": ch.st.header.get("stage"), "sha256": r.sha256, "warnings": r.warnings,
                               "unread": r.unread, "library_written": r.library_written}
        if ch.took is not None:
            out["took"] = round(ch.took, 3)
        return out

    @router.get("/api/stp")
    async def api_stp_get(path: str = Query(...), stage: str | None = Query(None)) -> dict[str, Any]:
        """The whole problem, or one stage's items (an estimate fitted from data with `fitted`: {low, mid, high}, the
        figures its library draws), with its lint, which runs are out of date and why, the options
        the latest run has not run ("Not run yet"), and the sha256 of the bytes read (the change signal's)."""
        target = _path(path)
        if stage and stage not in stp_ops.STAGE_KINDS:
            raise HTTPException(400, f"stage is one of {', '.join(stp_ops.STAGE_KINDS)}")
        try:
            data = target.read_bytes()
            st = stp.loads(data.decode("utf-8"), target)
        except (OSError, UnicodeDecodeError):
            raise HTTPException(404, f"{path} cannot be read") from None
        except stp.StpError as e:
            raise HTTPException(404, str(e)) from None
        rep = stp.lint(st)
        kinds = stp_ops.STAGE_KINDS[stage] if stage else None
        mb, lb = stp._beside(st, "map"), stp._beside(st, "library")
        # An estimate fitted from data carries the figures the run uses (`fitted`), read from its library.
        fit = fitted(st, lb)
        items = [dict(n, fitted=fit[n["id"]]) if n.get("type") == "estimate" and n.get("id") in fit else n
                 for n in st.nodes if isinstance(n, dict) and (kinds is None or n.get("type") in kinds)]
        return {"path": path, "header": st.header, "stage": st.header.get("stage"), "items": items,
                "lint": {"errors": [f.__dict__ for f in rep.errors], "warnings": [f.__dict__ for f in rep.warnings],
                         "not_run": rep.not_run},
                "stale": {r["id"]: stp.run_stale(st, r, map_bytes=mb, library_bytes=lb) for r in st.items("run")},
                "not_run_yet": stp.not_run_yet(st),
                "unread": stp_ops.unread(st), "sha256": hashlib.sha256(data).hexdigest()}

    @router.post("/api/stp/map")
    async def api_stp_map(request: Request) -> dict[str, Any]:
        """The person confirms the map (the panel's button is their yes); makes the problem's file when it has
        none. Body: {path, map?, by?, name?}."""
        b = await _body(request)
        path = (b.get("path") or "").strip()
        exists = _path(path).is_file()
        return await _apply(path, "confirm map",
                            lambda st, at: stp_ops.confirm_map(st, at, by=b.get("by"), name=b.get("name")),
                            map_name=None if exists else (b.get("map") or None))

    @router.post("/api/stp/option")
    async def api_stp_option(request: Request) -> dict[str, Any]:
        """Add an option, or change the one `id` names. Body: {path, id?, name, short?, summary, baseline?, takes?,
        leaves?, sets?, says?}. `short`: a shorter name for screens (with none, a screen cuts the name)."""
        b = await _body(request)
        path = (b.get("path") or "").strip()
        fields = {k: b.get(k) for k in ("name", "short", "summary", "takes", "leaves", "sets", "says")}

        def op(st: stp.Stp | None, at: stp_ops.Beside) -> stp_ops.Change:
            oid = b.get("id")
            if st is not None and oid and (st.item(oid) or st.item(f"O:option/{oid}")):
                return stp_ops.update_option(st, at, id=oid, baseline=b.get("baseline"), **fields)
            return stp_ops.add_option(st, at, id=oid or None, baseline=b.get("baseline") is True,
                                      **{k: (v or "") if k in ("name", "summary") else v for k, v in fields.items()})
        return await _apply(path, "option", op)

    @router.post("/api/stp/quantity")
    async def api_stp_quantity(request: Request) -> dict[str, Any]:
        """Add a quantity, or change the one `id` (or `symbol`) names. Body: {path, id?, name?, symbol?, unit?,
        value?, formula?, from?, read?, outcome?, answers?, stance?, says?}."""
        b = await _body(request)
        path = (b.get("path") or "").strip()
        kw = dict(ref=b.get("id") or None, name=b.get("name"), symbol=b.get("symbol"), unit=b.get("unit"),
                  value=b["value"] if "value" in b else stp_ops._UNSET, formula_=b.get("formula"),
                  from_=b.get("from"), read=b.get("read"), outcome=b.get("outcome"), answers=b.get("answers"),
                  stance=b.get("stance"), says=b.get("says"))
        return await _apply(path, "quantity", lambda st, at: stp_ops.set_quantity(st, at, **kw))

    @router.post("/api/stp/estimate")
    async def api_stp_estimate(request: Request) -> dict[str, Any]:
        """Give a quantity's range under one option or none (the person's figures are `given`; Accept on a
        proposal sends them again with stance given). Body: {path, of, under?, id?, low, mid, high, percentiles?,
        floor?, ceiling?, data?, terms?, from?, around?, stance?, by?, question?, says?}. `from`: where data come
        from, {source, where} or {ref, field}, as a quantity's (an empty one clears it); data cited are `observed`.
        `around`: the one figure a range is proposed around, {ref, field, read: {value, etag, at}} or {source, where,
        value} (an empty one clears it); with no stance the range is `assumed`."""
        b = await _body(request)
        path = (b.get("path") or "").strip()
        if not b.get("of"):
            raise HTTPException(400, "missing of: the quantity the range is for")
        kw = {k: b.get(k) for k in ("low", "mid", "high", "percentiles", "floor", "ceiling", "data", "terms",
                                    "stance", "by", "question", "says")}
        kw.update(of=b["of"], under=b.get("under") or None, id=b.get("id") or None, from_=b.get("from"),
                  around=b.get("around"))
        return await _apply(path, "estimate", lambda st, at: stp_ops.set_estimate(st, at, **kw))

    @router.post("/api/stp/link")
    async def api_stp_link(request: Request) -> dict[str, Any]:
        """Link two estimates. Body: {path, between: [a, b], strength, moves?, id?, says?}."""
        b = await _body(request)
        path = (b.get("path") or "").strip()
        kw = dict(between=b.get("between") or [], strength=b.get("strength") or "medium", moves=b.get("moves"),
                  id=b.get("id") or None, says=b.get("says"))
        return await _apply(path, "link", lambda st, at: stp_ops.link_quantities(st, at, **kw))

    @router.post("/api/stp/passmark")
    async def api_stp_passmark(request: Request) -> dict[str, Any]:
        """Add a passmark, or change the one `id` names. Body: {path, id?, name?, of?, test?}."""
        b = await _body(request)
        path = (b.get("path") or "").strip()
        kw = dict(id=b.get("id") or None, name=b.get("name"), of=b.get("of") or None, test=b.get("test"))
        return await _apply(path, "passmark", lambda st, at: stp_ops.set_passmark(st, at, **kw))

    @router.post("/api/stp/run")
    async def api_stp_run(request: Request) -> dict[str, Any]:
        """Run every option on the same trials and record it. Body: {path, trials?}."""
        b = await _body(request)
        path = (b.get("path") or "").strip()
        trials = b.get("trials")
        return await _apply(path, "run", lambda st, at: stp_ops.run_stp(st, at, trials=trials))

    @router.post("/api/stp/decision")
    async def api_stp_decision(request: Request) -> dict[str, Any]:
        """Record the person's decision, or settle one (`settle: true`; the panel's button is their yes).
        Record: {path, chose, because, over?, run?, would_change?: [{quantity, says}], review?, by?, name?, on?}.
        Settle: {path, settle: true, id?, by?, at?}. `on` and `at` date one made earlier (YYYY-MM-DD, or YYYY-MM);
        absent, the clock's."""
        b = await _body(request)
        path = (b.get("path") or "").strip()
        if b.get("settle") is True:
            kw = dict(id=b.get("id") or None, by=b.get("by"), on=b.get("at") or None)
            return await _apply(path, "settle decision", lambda st, at: stp_ops.settle_decision(st, at, **kw))
        if not b.get("chose"):
            raise HTTPException(400, "missing chose: the option the person chose")
        over = b.get("over")
        kw = dict(chose=b["chose"], because=b.get("because") or "", over=over or None, run=b.get("run") or None,
                  would_change=b.get("would_change") or b.get("would-change") or [], review=b.get("review"),
                  by=b.get("by"), name=b.get("name"), on=b.get("on") or None)
        return await _apply(path, "record decision", lambda st, at: stp_ops.record_decision(st, at, **kw))

    @router.post("/api/stp/merge")
    async def api_stp_merge(request: Request) -> dict[str, Any]:
        """Merge the option `id` into the option `into` (the panel's form is the person's yes). Body: {path, id, into,
        wins?: {issue: position}}, each written map#<node>. Where the two take different positions on an issue and
        `wins` does not say which, 409 with detail {message, disagree: [{issue, positions: {option id: position}}]}."""
        b = await _body(request)
        path = (b.get("path") or "").strip()
        if not b.get("id") or not b.get("into"):
            raise HTTPException(400, "missing id or into: the option merged, and the option it is merged into")
        kw = dict(id=b["id"], into=b["into"], wins=b.get("wins"))
        try:
            return await _apply(path, "merge options", lambda st, at: stp_ops.merge_options(st, at, **kw),
                                args={"merged": b["id"], "into": b["into"]})
        except _Disagree as e:
            raise HTTPException(409, {"message": str(e), "disagree": e.disagree}) from None

    @router.delete("/api/stp/item")
    async def api_stp_remove(path: str = Query(...), id: str = Query(...)) -> dict[str, Any]:
        # The panel's delete button shows its own are-you-sure dialog: a DELETE the person sent is their yes, as
        # the girraph panel's node delete is.
        return await _apply(path, "remove item", lambda st, at: stp_ops.remove_item(st, at, id=id), args={"id": id})

    return router
