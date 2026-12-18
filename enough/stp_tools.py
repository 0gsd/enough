"""The agent's Solution To Problem tools (lane ST, 0.9.4): eleven tools over a `.stp.cosm` problem, each one
operation of `enough/stp_ops.py` through its one door (`stp_ops.apply`: whole read, change, lint, write, under a
lock per path), the same door the panel's routes (`enough/routes/stp.py`) use.

`read_stp` reads a problem short, by stage, or one item whole; `add_option` (which makes the file and records the
person's confirmation of the map when it does not exist yet), `update_option`, `set_quantity`, `set_estimate`,
`link_quantities`, `set_passmark`, `run_stp`, `record_decision`, `settle_decision` and `remove_stp_item` change it
(`remove_stp_item` with `into` merges an option into another, 2026-12-18, so the tools stay eleven).
Settling a decision and removing an item ask for the person's yes, as `remove_node` does. `write_file` on a
`.stp.cosm` or a `.SIPmath` is refused (`WRITE_REFUSAL`, in `tools.run_write_file`).

Nothing here gates by mode: lane PM gates these tools from `STP_TOOL_NAMES`. They are added to `tools._DISPATCH`
and `_TRACE_TOGGLE` (the universal trace toggle, like the girraph ops) by `register`, and every tool but
`update_option` (an open patch, like `update_node`) declares its parameters for Gemma's native call form.
Every write hands back the change signal (`enough/change_signal.py`) as a side effect, so an open panel reads the
file again by itself.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable

from . import change_signal, stp, stp_ops

STP_TOOL_NAMES: tuple[str, ...] = (
    "read_stp", "add_option", "update_option", "set_quantity", "set_estimate", "link_quantities", "set_passmark",
    "run_stp", "record_decision", "settle_decision", "remove_stp_item",
)

#: Each tool's parameters for the native call form (`tools._NATIVE_PARAMS`); `update_option` is left out.
NATIVE_PARAMS: dict[str, str] = {
    "read_stp": "path stage item",
    "add_option": "path id name short summary baseline takes leaves sets says map confirmed by",
    "set_quantity": "path id name symbol unit value formula source where outcome answers stance says",
    "set_estimate": "path id of under low mid high percentiles floor ceiling data terms source where around stance "
                    "by question says",
    "link_quantities": "path id between strength moves says",
    "set_passmark": "path id name of test",
    "run_stp": "path trials",
    "record_decision": "path chose over because run would_change review by name on",
    "settle_decision": "path id by at confirmed",
    "remove_stp_item": "path id into wins confirmed",
}

#: The tools' own guide, for the prompt block lane PM writes (this lane does not edit `enough/prompt.py`). Every
#: example is one call the parser reads, with only the tool's own parameters. Its words wait for the owner's ruling.
GUIDE = """\
Solution To Problem tools (a `.stp.cosm` problem beside its `.girraph` map; the library beside it is made from the \
estimates). Never write either file whole. Observed is only a fit to cited data.
- read_stp: the problem short, one stage (map, options, estimates, run, decision, solved), or one item whole.
<tool name="read_stp"><path>plans/bakery.stp.cosm</path><stage>run</stage></tool>
- add_option: the first call makes the file, only after the person says in their own words the map is complete \
(confirmed yes). Start with "as it is", the option that keeps things as they are (baseline yes); one \
position per issue. A long name may carry a short one for screens (short).
<tool name="add_option"><path>plans/bakery.stp.cosm</path><confirmed>yes</confirmed><name>As it is</name>\
<summary>Bake what the oven bakes now.</summary><baseline>yes</baseline><takes>p1</takes></tool>
- update_option: change an option's name, short, summary, takes, leaves, sets or says (an empty tag clears it).
<tool name="update_option"><path>plans/bakery.stp.cosm</path><id>second-batch</id><sets>cost = wages</sets></tool>
- set_quantity: add or change a quantity: a name and a symbol, and a value, a formula, or none yet.
<tool name="set_quantity"><path>plans/bakery.stp.cosm</path><symbol>demand</symbol>\
<name>Loaves people would buy in a day</name><unit>count</unit></tool>
- set_estimate: a range for one quantity (low, mid, high at 10/50/90), under one option or none, or data cited by \
source and where. Ask one at a time.
<tool name="set_estimate"><path>plans/bakery.stp.cosm</path><of>demand</of><low>190</low><mid>250</mid>\
<high>340</high><floor>0</floor></tool>
- link_quantities: two estimates that move together (or apart): weak, medium or strong.
<tool name="link_quantities"><path>plans/bakery.stp.cosm</path><between>oven-price, oven-power</between>\
<strength>medium</strength></tool>
- set_passmark: what passing means, one condition on one quantity.
<tool name="set_passmark"><path>plans/bakery.stp.cosm</path><name>Pays for itself</name><of>gain</of>\
<test>gain >= 0</test></tool>
- run_stp: run every option on the same trials: chances, ranges, what moves them, what is worth asking next.
<tool name="run_stp"><path>plans/bakery.stp.cosm</path></tool>
- record_decision: the person's decision in their words; any figure in digits must be one the run shows. Never choose \
for them. Made earlier: on, YYYY-MM-DD or YYYY-MM.
<tool name="record_decision"><path>plans/bakery.stp.cosm</path><chose>second-batch</chose>\
<because>It pays for itself 66% of the time and can stop after a month.</because></tool>
- settle_decision: only on the person's own yes; the option it chose becomes the solution (at, if earlier).
<tool name="settle_decision"><path>plans/bakery.stp.cosm</path><confirmed>yes</confirmed></tool>
- remove_stp_item: only on the person's own yes; ids and streams are never reused; into merges it \
(wins q2: p3).
<tool name="remove_stp_item"><path>plans/bakery.stp.cosm</path><id>E:link/oven-price-and-power</id>\
<confirmed>yes</confirmed></tool>
"""

WRITE_REFUSAL = ("error: a .stp.cosm problem and its .SIPmath library are never written whole: change the problem "
                 "with add_option, update_option, set_quantity, set_estimate, link_quantities, set_passmark, "
                 "run_stp, record_decision, settle_decision or remove_stp_item (and read it with read_stp); the "
                 "library is made from its estimates.")

ASK_YES = ("error: {what} needs the person's own yes (the no-deletes-without-confirmation policy). Ask them, and "
           "only after they say yes in their own words include <confirmed>yes</confirmed>. Never fill it in "
           "beforehand.")


def _tools():
    from . import tools as _t
    return _t


def _result(name: str, key: str, ok: bool, body: str, side_effects: dict | None = None) -> Any:
    return _tools().ToolResult(name, key, ok, body, side_effects=side_effects or {})


def is_problem_file(path: str | Path) -> bool:
    """A file only the STP tools write: a `.stp.cosm` problem or a `.SIPmath` library."""
    name = str(path)
    return name.endswith(stp_ops.SUFFIX) or name.endswith(stp_ops.LIBRARY_SUFFIX)


def _target(project_dir: Path, rel: str | None, *, for_write: bool) -> Path:
    rel = (rel or "").strip()
    if not rel:
        raise ValueError("missing <path>")
    if not rel.endswith(stp_ops.SUFFIX):
        raise ValueError(f"{rel!r} is not a {stp_ops.SUFFIX} problem: the STP tools work only on those.")
    return _tools()._safe_join(project_dir, rel, allow_outside_read=True, allow_outside_write=for_write)


def _get(call: Any, key: str) -> str | None:
    """A parameter as given (stripped), or None when the call did not give it. An empty one clears the field."""
    v = (call.extra or {}).get(key)
    return None if v is None else v.strip()


def _yes(v: str | None) -> bool:
    return (v or "").strip().lower() in ("yes", "true", "1")


def _flag(v: str | None) -> bool | None:
    if v is None or v == "":
        return None
    return _yes(v)


def _written(name: str, rel: str, r: stp_ops.Result, extra: str = "") -> Any:
    ch = r.change
    body = f"ok — {ch.said} in {rel}{extra}; stage {ch.st.header.get('stage')}."
    if ch.item is not None:
        body += "\n" + stp_ops.item_text(ch.item).rstrip()
    if r.warnings:
        body += "\nwarnings:\n" + "\n".join(f"- {w}" for w in r.warnings[:8])
    if r.unread:
        body += "\nkept, not read:\n" + "\n".join(f"- {u}" for u in r.unread[:8])
    return _result(name, rel, True, body, change_signal.side_effect(rel, text=r.text))


def _write(name: str, project_dir: Path, call: Any, op: Callable[[stp.Stp | None, stp_ops.Beside], stp_ops.Change],
           *, map_name: str | None = None, extra: Callable[[stp_ops.Result], str] | None = None) -> Any:
    try:
        target = _target(project_dir, call.path, for_write=True)
    except ValueError as e:
        return _result(name, call.path or "", False, f"error: {e}")
    try:
        r = stp_ops.apply(target, op, map_name=map_name)
    except stp.StpError as e:
        return _result(name, call.path, False, f"error: {e}")
    return _written(name, call.path, r, extra(r) if extra else "")


# ====================================================================================================================
# read_stp
# ====================================================================================================================

def _range(e: dict) -> str:
    if "data" in e:
        return f"from {len(e.get('data') or [])} observations"
    p = e.get("percentiles") or [10, 50, 90]
    bounds = "".join(f", {k} {e[k]}" for k in ("floor", "ceiling") if k in e)
    return f"{e.get('low')} / {e.get('mid')} / {e.get('high')} ({'/'.join(str(x) for x in p)}){bounds}"


def _line(st: stp.Stp, n: dict) -> str:
    k, iid = n.get("type"), n.get("id")
    if k == "option":
        bits = [f"takes {', '.join(n['takes'])}" if n.get("takes") else "", f"sets {n['sets']}" if n.get("sets") else ""]
        short = f" (short: {n['short']})" if n.get("short") else ""
        return f"{iid}{' [baseline]' if n.get('baseline') is True else ''}  {n.get('name')}{short}" + \
            "".join(f"; {b}" for b in bits if b)
    if k == "quantity":
        src = (f"= {n['value']}" if "value" in n else f"formula {n['formula']}" if "formula" in n
               else "cited" if "from" in n else "estimated" if any(e.get("of") == iid for e in st.items("estimate"))
               else "set by options" if n.get("stance") == "derived" else "no value yet")
        unit = f" ({n['unit']})" if n.get("unit") else ""
        return f"{iid}  {n.get('symbol')}{unit}  {n.get('name')} — {src}" + (" [outcome]" if n.get("outcome") else "")
    if k == "estimate":
        g = n.get("given") if isinstance(n.get("given"), dict) else {}
        under = f" under {n['under']}" if n.get("under") else ""
        return (f"{iid}  of {n.get('of')}{under}: {_range(n)} — {n.get('stance')}"
                f"{' by ' + str(g.get('by')) if g.get('by') else ''}, stream {n.get('var')}")
    if k == "link":
        return f"{iid}  {' ~ '.join(n.get('between') or [])}: {n.get('strength')}{', apart' if n.get('moves') == 'apart' else ''}"
    if k == "passmark":
        return f"{iid}  {n.get('test')} — {n.get('name')}"
    if k == "decision":
        s = n.get("settled") if isinstance(n.get("settled"), dict) else None
        state = f"settled by {s.get('by')} at {s.get('at')}" if s else "not settled"
        return f"{iid}  chose {n.get('chose')} over {', '.join(n.get('over') or [])} on {n.get('run')} — {state}"
    return f"{iid}  ({k})"


def _run_lines(st: stp.Stp, r: dict, stale: list[str]) -> list[str]:
    units = {q["id"]: q.get("unit") for q in stp.quantities(st)}
    out = [f"{r['id']}  {r.get('at')}, {r.get('trials')} trials" +
           (f" — out of date: {'; '.join(stale)}" if stale else " — current")]
    for res in r.get("results") or []:
        ch = ", ".join(f"{pid.split('/', 1)[-1]} {stp.shown(v, 'share')}" for pid, v in (res.get("chances") or {}).items())
        out.append(f"  {res.get('option')}: {ch or 'no chance scored'}")
        for qid, rg in (res.get("ranges") or {}).items():
            u = units.get(qid)
            fig = " ".join(f"{k} {stp.shown(rg.get(k), u)}" for k in ("p10", "p50", "p90", "mean"))
            moved = [m.get("quantity", "").split("/", 1)[-1] for m in (res.get("moved-by") or {}).get(qid) or []]
            out.append(f"    {qid.split('/', 1)[-1]}: {fig}" + (f"; moved most by {', '.join(moved)}" if moved else ""))
    if r is stp.latest_run(st):
        out += [f"  {oid}: {stp.NOT_RUN_YET}" for oid in stp.not_run_yet(st)]
    wa = r.get("worth-asking") if isinstance(r.get("worth-asking"), dict) else {}
    for pid, rows in (wa.get("passmarks") or {}).items():
        if rows:
            out.append(f"  worth asking next for {pid.split('/', 1)[-1]}: " +
                       ", ".join(f"{x.get('estimate', '').split('/', 1)[-1]} ({stp.shown(x.get('share'), 'share')})"
                                 for x in rows))
    return out


def render(rel: str, st: stp.Stp, rep: stp.Report, *, stage: str | None = None) -> str:
    """A problem short: its header, then each stage's items one line each (or one stage's), then the lint."""
    h = st.header
    mp = h.get("map") if isinstance(h.get("map"), dict) else {}
    c = mp.get("confirmed") if isinstance(mp.get("confirmed"), dict) else None
    lines = [f"{rel}: {h.get('name')} — stage {h.get('stage')}" +
             (f", solution {h['solution']}" if h.get("solution") else ""),
             f"map {mp.get('path')} (issue {mp.get('issue')}), " +
             (f"confirmed {c.get('at')} by {c.get('by')}" if c else "not confirmed")]
    kinds = stp_ops.STAGE_KINDS[stage] if stage else ("option", "quantity", "estimate", "link", "passmark", "run",
                                                      "decision")
    stale = {r["id"]: stp.run_stale(st, r, map_bytes=stp._beside(st, "map"), library_bytes=stp._beside(st, "library"))
             for r in st.items("run")}
    for k in kinds:
        items = st.items(k)
        if not items:
            continue
        lines.append(f"\n{k}s ({len(items)}):")
        for n in items:
            if k == "run":
                lines += ["  " + x for x in _run_lines(st, n, stale.get(n["id"], []))]
            else:
                lines.append("  " + _line(st, n))
    lines.append(f"\nlint: {len(rep.errors)} errors, {len(rep.warnings)} warnings")
    lines += [f"- {f}" for f in (rep.errors + rep.warnings)[:8]]
    lines += [f"- {u}" for u in stp_ops.unread(st)[:4]]
    return "\n".join(lines)


def run_read_stp(project_dir: Path, call: Any) -> Any:
    try:
        target = _target(project_dir, call.path, for_write=False)
        st, rep = stp_ops.read(target)
    except (ValueError, stp.StpError) as e:
        return _result("read_stp", call.path or "", False, f"error: {e}")
    stage, iid = _get(call, "stage") or None, _get(call, "item") or None
    if stage and stage not in stp_ops.STAGE_KINDS:
        return _result("read_stp", call.path, False,
                       f"error: <stage> is one of {', '.join(stp_ops.STAGE_KINDS)}; {stage!r} is not.")
    if iid:
        n = st.item(iid)
        if n is None:
            return _result("read_stp", call.path, False, f"error: {iid} is not an item of {call.path}.")
        return _result("read_stp", call.path, True, stp_ops.item_text(n).rstrip())
    return _result("read_stp", call.path, True, render(call.path, st, rep, stage=stage))


# ====================================================================================================================
# The writes
# ====================================================================================================================

def run_add_option(project_dir: Path, call: Any) -> Any:
    kw = dict(name=_get(call, "name") or "", summary=_get(call, "summary") or "", id=_get(call, "id") or None,
              baseline=_yes(_get(call, "baseline")), takes=_get(call, "takes"), leaves=_get(call, "leaves"),
              sets=_get(call, "sets"), says=_get(call, "says"), short=_get(call, "short"))
    confirmed, by, map_name = _yes(_get(call, "confirmed")), _get(call, "by"), _get(call, "map") or None
    try:
        target = _target(project_dir, call.path, for_write=True)
    except ValueError as e:
        return _result("add_option", call.path or "", False, f"error: {e}")
    if not target.is_file() and not confirmed:
        return _result("add_option", call.path, False,
                       f"error: {call.path} does not exist yet. Options open only once the person has confirmed the "
                       f"map: ask them whether the map is complete, and only after they say yes in their own words "
                       f"call add_option with <confirmed>yes</confirmed> (and <map> when the map is not "
                       f"{stp_ops.Beside(target.name).slug}.girraph beside the file). Start with \"as it is\", the "
                       f"option that keeps things as they are, <baseline>yes</baseline>.")

    def op(st: stp.Stp | None, at: stp_ops.Beside) -> stp_ops.Change:
        first = stp_ops.confirm_map(st, at, by=by) if confirmed else None
        ch = stp_ops.add_option(first.st if first else st, at, **kw)
        if first:
            ch.said = f"{first.said}, and {ch.said}"
        return ch
    return _write("add_option", project_dir, call, op, map_name=map_name if not target.is_file() else None)


def run_update_option(project_dir: Path, call: Any) -> Any:
    iid = _get(call, "id")
    if not iid:
        return _result("update_option", call.path or "", False, "error: missing <id>")
    kw = dict(id=iid, name=_get(call, "name"), summary=_get(call, "summary"), baseline=_flag(_get(call, "baseline")),
              takes=_get(call, "takes"), leaves=_get(call, "leaves"), sets=_get(call, "sets"), says=_get(call, "says"),
              short=_get(call, "short"))
    confirmed, by = _yes(_get(call, "confirmed")), _get(call, "by")

    def op(st: stp.Stp | None, at: stp_ops.Beside) -> stp_ops.Change:
        first = stp_ops.confirm_map(st, at, by=by) if confirmed else None
        ch = stp_ops.update_option(first.st if first else st, at, **kw)
        if first:
            ch.said = f"{first.said}, and {ch.said}"
        return ch
    return _write("update_option", project_dir, call, op)


def _cited(call: Any) -> dict | str | None:
    """`<source>` and `<where>` as a `from`: None when neither is given, "" (clear it) when both are empty."""
    source, where = _get(call, "source"), _get(call, "where")
    if source is None and where is None:
        return None
    return {"source": source, "where": where} if (source or where) else ""


def run_set_quantity(project_dir: Path, call: Any) -> Any:
    frm = _cited(call)
    value = _get(call, "value")
    kw = dict(ref=_get(call, "id") or None, name=_get(call, "name"), symbol=_get(call, "symbol"),
              unit=_get(call, "unit"), value=stp_ops._UNSET if value is None else value,
              formula_=_get(call, "formula"), from_=frm, outcome=_flag(_get(call, "outcome")),
              answers=_get(call, "answers"), stance=_get(call, "stance"), says=_get(call, "says"))
    return _write("set_quantity", project_dir, call, lambda st, at: stp_ops.set_quantity(st, at, **kw))


def run_set_estimate(project_dir: Path, call: Any) -> Any:
    of = _get(call, "of")
    if not of:
        return _result("set_estimate", call.path or "", False, "error: missing <of>: the quantity the range is for.")
    kw = {k: _get(call, k) for k in ("low", "mid", "high", "percentiles", "floor", "ceiling", "data", "terms",
                                     "stance", "by", "question", "says")}
    frm, around = _cited(call), _get(call, "around")
    if around is not None:             # <around> is the cited figure's value; source and where cite it, not data
        frm, near = None, ({"source": _get(call, "source"), "where": _get(call, "where"), "value": around}
                           if around else "")
        if isinstance(near, dict):
            try:
                near["value"] = stp_ops.number(around, "around")
            except stp.StpError as e:
                return _result("set_estimate", call.path or "", False, f"error: {e}")
    else:
        near = None
    kw.update(of=of, under=_get(call, "under") or None, id=_get(call, "id") or None, from_=frm, around=near)
    return _write("set_estimate", project_dir, call, lambda st, at: stp_ops.set_estimate(st, at, **kw))


def run_link_quantities(project_dir: Path, call: Any) -> Any:
    kw = dict(between=_get(call, "between") or "", strength=_get(call, "strength") or "medium",
              moves=_get(call, "moves"), id=_get(call, "id") or None, says=_get(call, "says"))
    return _write("link_quantities", project_dir, call, lambda st, at: stp_ops.link_quantities(st, at, **kw))


def run_set_passmark(project_dir: Path, call: Any) -> Any:
    kw = dict(id=_get(call, "id") or None, name=_get(call, "name"), of=_get(call, "of") or None,
              test=_get(call, "test"))
    return _write("set_passmark", project_dir, call, lambda st, at: stp_ops.set_passmark(st, at, **kw))


def run_run_stp(project_dir: Path, call: Any) -> Any:
    trials = _get(call, "trials") or None

    def took(r: stp_ops.Result) -> str:
        return f" (the trials took {r.change.took:.2f} s)" if r.change.took is not None else ""
    return _write("run_stp", project_dir, call, lambda st, at: stp_ops.run_stp(st, at, trials=trials), extra=took)


def _would_change(text: str | None) -> list:
    """`<would_change>` as lines `quantity: what it would take`, one per quantity."""
    out = []
    for line in (text or "").splitlines():
        line = line.strip().lstrip("-").strip()
        m = re.match(r"^(E:quantity/[^\s:]+|[A-Za-z_][\w-]*)\s*(?::\s*(.*))?$", line)
        if m:
            out.append((m.group(1), (m.group(2) or "").strip()))
        elif line:
            out.append((line, ""))           # not a quantity: the operation says so
    return out


def run_record_decision(project_dir: Path, call: Any) -> Any:
    chose = _get(call, "chose")
    if not chose:
        return _result("record_decision", call.path or "", False, "error: missing <chose>: the option the person chose.")
    kw = dict(chose=chose, because=_get(call, "because") or "", over=_get(call, "over") or None,
              run=_get(call, "run") or None, would_change=_would_change(_get(call, "would_change")),
              review=_get(call, "review") or None, by=_get(call, "by"), name=_get(call, "name"),
              on=_get(call, "on") or None)
    return _write("record_decision", project_dir, call, lambda st, at: stp_ops.record_decision(st, at, **kw))


def run_settle_decision(project_dir: Path, call: Any) -> Any:
    if not _yes(_get(call, "confirmed")):
        return _result("settle_decision", call.path or "", False, ASK_YES.format(what="Settling a decision"))
    kw = dict(id=_get(call, "id") or None, by=_get(call, "by"), on=_get(call, "at") or None)
    return _write("settle_decision", project_dir, call, lambda st, at: stp_ops.settle_decision(st, at, **kw))


def run_remove_stp_item(project_dir: Path, call: Any) -> Any:
    iid = _get(call, "id")
    if not iid:
        return _result("remove_stp_item", call.path or "", False, "error: missing <id>")
    into = _get(call, "into")
    if not _yes(_get(call, "confirmed")):
        return _result("remove_stp_item", call.path or "", False,
                       ASK_YES.format(what="Merging an option" if into else "Removing an item"))
    if into:
        wins = _get(call, "wins")
        return _write("remove_stp_item", project_dir, call,
                      lambda st, at: stp_ops.merge_options(st, at, id=iid, into=into, wins=wins),
                      extra=lambda r: " (its id is not reused)")
    return _write("remove_stp_item", project_dir, call, lambda st, at: stp_ops.remove_item(st, at, id=iid),
                  extra=lambda r: " (its id is not reused)")


_RUNNERS = {
    "read_stp": run_read_stp,
    "add_option": run_add_option,
    "update_option": run_update_option,
    "set_quantity": run_set_quantity,
    "set_estimate": run_set_estimate,
    "link_quantities": run_link_quantities,
    "set_passmark": run_set_passmark,
    "run_stp": run_run_stp,
    "record_decision": run_record_decision,
    "settle_decision": run_settle_decision,
    "remove_stp_item": run_remove_stp_item,
}
assert tuple(_RUNNERS) == STP_TOOL_NAMES


def register() -> None:
    """Add the eleven tools to `tools._DISPATCH`, `_TRACE_TOGGLE` (the universal toggle, like the girraph ops) and
    `_NATIVE_PARAMS`. Idempotent; called once at `tools` import time."""
    t = _tools()
    for tool_name, runner in _RUNNERS.items():
        t._DISPATCH.setdefault(tool_name, runner)
        t._TRACE_TOGGLE.setdefault(tool_name, "trace_log_enabled")
    for tool_name, params in NATIVE_PARAMS.items():
        t._NATIVE_PARAMS.setdefault(tool_name, frozenset(params.split()))


__all__ = ["STP_TOOL_NAMES", "NATIVE_PARAMS", "WRITE_REFUSAL", "is_problem_file", "register", "render",
           *sorted(_RUNNERS)]
