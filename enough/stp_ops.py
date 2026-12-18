"""Solution To Problem: the operations that carry a problem through its stages (lane ST, 0.9.4).

One operation per agent tool and per panel route: confirm the map, add or change an option, set a quantity, set an
estimate, link two estimates, set a passmark, run, record a decision, settle it, remove an item. Each operation is
pure over the file (`stp.Stp`) and what lies beside it (`Beside`: the map's and the library's bytes, and the clock's
time); `apply` is the one door that writes, and both `enough/stp_tools.py` and `enough/routes/stp.py` go through it:

- under one lock per path, it reads the file whole, hands a copy to the operation, writes the stage the file now
  holds, makes the library again from the estimates (written only when a figure in it changed), and lints the result;
- a write that would add an error the file did not have is refused with the lint's sentence, and nothing is written;
- the library is written before the file, each in one step (a temporary file moved over the old one).

Ids are never reused: a new id is free of every id the file holds or names anywhere (a run's pins, a decision's
`over`), and a new estimate takes the header's `next-var` as its stream and raises it. What the reader does not
understand is kept as it is and named in `unread`.

Standard library only, beside `stp`, `formula`, `sipmath` and `girraph`, so Comprise can carry it with them.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from . import formula, girraph, sipmath, stp
from .stp import Stp, StpError

SUFFIX = ".stp.cosm"
LIBRARY_SUFFIX = ".SIPmath"
ENTITY = 1                      # the SIPmath entity a new problem's streams draw under
PROPOSER = "probability-manager"
PERSON = "the person"           # who gave a figure or decided, when the caller does not say
WORTH_METHOD = "tenths 1"       # how worth-asking is read from the trials (named so it can be bettered)

#: The kinds each stage shows (`read_stp`'s and `GET /api/stp`'s `stage`).
STAGE_KINDS = {"map": (), "options": ("option",), "estimates": ("quantity", "estimate", "link", "passmark"),
               "run": ("run",), "decision": ("decision",), "solved": ("decision",)}

_ENVELOPE = {"id", "type", "name", "summary", "status", "visibility", "provenance", "pending", "links", "stance", "says"}
#: The fields stp/1 reads on each kind (the contract's tables); anything else is kept and named by `unread`.
KNOWN = {"option": {"short", "baseline", "takes", "leaves", "sets"},
         "quantity": {"symbol", "unit", "value", "formula", "from", "read", "outcome", "answers"},
         "estimate": {"of", "under", "var", "low", "mid", "high", "percentiles", "floor", "ceiling", "data", "terms",
                      "from", "around", "given", "question"},
         "link": {"between", "strength", "moves"},
         "passmark": {"of", "test"},
         "run": {"at", "trials", "same-trials", "engine", "read", "assumed", "results", "worth-asking"},
         "decision": {"chose", "over", "because", "run", "would-change", "review", "by", "on", "settled"}}
_RANK = {"option": 0, "quantity": 1, "estimate": 2, "link": 3, "passmark": 4, "run": 5, "decision": 6}


def _clock() -> datetime:
    return datetime.now(timezone.utc)


def now_text() -> str:
    """The clock's time as a file writes it, `YYYY-MM-DDTHH:MM:SSZ`."""
    return _clock().strftime("%Y-%m-%dT%H:%M:%SZ")


def past_date(given: Any, at: "Beside", what: str, *, stamp: bool = False) -> str | None:
    """A date the person gives for something done earlier: `YYYY-MM-DD`, or `YYYY-MM` when only the month is known
    (and, with `stamp`, the clock's own `YYYY-MM-DDTHH:MM:SSZ`). None when none is given (the caller stamps the
    clock). Refuses a date that is not one, and a date after today. The lint holds the same rules for a file written
    by hand (`decision-shape`)."""
    if given is None or not str(given).strip():
        return None
    text = stp.written_date(str(given).strip(), stamp=stamp)
    if text is None:
        raise StpError(f"{what} is a date, written {stp.DATE_FORM}; {str(given).strip()!r} is not.")
    if stp.date_after(text, at.now):
        raise StpError(f"{what} is {text}, which is after today ({at.today}): a decision is dated when it was made.")
    return text


def sha(data: bytes | str) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()


# ====================================================================================================================
# The lock, and what lies beside a file
# ====================================================================================================================

_LOCKS: dict[str, threading.Lock] = {}
_LOCKS_GUARD = threading.Lock()


def path_lock(path: Path) -> threading.Lock:
    """The write lock for one problem file (and its library). Held across the whole read, change, write."""
    key = str(Path(path).resolve())
    with _LOCKS_GUARD:
        return _LOCKS.setdefault(key, threading.Lock())


@dataclass
class Beside:
    """What an operation reads beside the file: its own name, the map's and the library's bytes (None when absent),
    and the clock's time."""
    name: str
    map: bytes | None = None
    library: bytes | None = None
    now: str = ""
    map_name: str = ""

    @property
    def slug(self) -> str:
        base = self.name[:-len(SUFFIX)] if self.name.endswith(SUFFIX) else Path(self.name).stem
        return re.sub(r"[^A-Za-z0-9._-]+", "-", base).strip("-.") or "problem"

    @property
    def today(self) -> str:
        return self.now[:10]


@dataclass
class Change:
    """What an operation did: the file as it now stands, a line saying what changed, the item it wrote (or None),
    the ids it removed, and for a run the library's text it ran on and how long it took."""
    st: Stp
    said: str
    item: dict | None = None
    removed: list[str] = field(default_factory=list)
    library: str | None = None
    took: float | None = None


@dataclass
class Result:
    """What `apply` wrote: the change, the file's text and sha256, the lint's warnings (sentences), what the reader
    kept without reading, and whether the library was written."""
    change: Change
    text: str
    sha256: str
    warnings: list[str]
    unread: list[str]
    library_written: bool


# ====================================================================================================================
# Small helpers
# ====================================================================================================================

def slug_of(text: str, most: int = 40) -> str:
    """A plain slug for an id: lower case letters and digits joined by hyphens, at most `most` characters."""
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    if len(s) > most:
        s = s[:most].rsplit("-", 1)[0] or s[:most]
    return s or "item"


def taken(st: Stp) -> set[str]:
    """Every id the file holds or names anywhere (items, references, a run's pins, mapping keys): a new id is none
    of these, so an id is not reused while anything still names it."""
    out: set[str] = set()

    def walk(v: Any) -> None:
        if isinstance(v, str):
            if stp._ID.match(v):
                out.add(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                walk(k)
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(st.nodes)
    walk(st.header)
    return out


def _new_id(st: Stp, letter: str, kind: str, want: str | None, name: str) -> str:
    used = taken(st)
    if want:
        iid = want if ":" in want else f"{letter}:{kind}/{want}"
        m = stp._ID.match(iid)
        if not m or m.group(1) != letter or m.group(2) != kind:
            raise StpError(f"{want} is not written {letter}:{kind}/<slug>.")
        if iid in used:
            raise StpError(f"{iid} is taken: ids are never reused, choose another.")
        return iid
    base = f"{letter}:{kind}/{slug_of(name)}"
    iid, n = base, 2
    while iid in used:
        iid, n = f"{base}-{n}", n + 1
    return iid


def _numbered_id(st: Stp, letter: str, kind: str) -> str:
    pre = f"{letter}:{kind}/"
    nums = [int(i[len(pre):]) for i in taken(st) if i.startswith(pre) and i[len(pre):].isdigit()]
    return f"{pre}{max(nums, default=0) + 1}"


def _insert(st: Stp, item: dict) -> None:
    """Put a new item after the last item of its kind (or of an earlier kind), so the modules stay in order."""
    rank = _RANK.get(item.get("type", ""), 9)
    at = 0
    for i, n in enumerate(st.nodes):
        if isinstance(n, dict) and _RANK.get(n.get("type", ""), 9) <= rank:
            at = i + 1
    st.nodes.insert(at, item)


def _need(st: Stp | None) -> Stp:
    if st is None:
        raise StpError("There is no problem file yet: confirm the map first, which makes it.")
    return st


def _item(st: Stp, ref: str, kind: str, letter: str) -> dict:
    ref = (ref or "").strip()
    for iid in (ref, f"{letter}:{kind}/{ref}"):
        n = st.item(iid)
        if n is not None and n.get("type") == kind:
            return n
    raise StpError(f"{ref or '(nothing)'} is not {'an' if kind[0] in 'aeiou' else 'a'} {kind} of this problem.")


def quantity(st: Stp, ref: str) -> dict:
    """A quantity named by its id, its slug or its symbol."""
    ref = (ref or "").strip()
    for q in stp.quantities(st):
        if q.get("symbol") == ref:
            return q
    try:
        return _item(st, ref, "quantity", "E")
    except StpError:
        raise StpError(f"{ref or '(nothing)'} is not a quantity of this problem: name it by its id or its "
                       f"symbol.") from None


def option(st: Stp, ref: str) -> dict:
    return _item(st, ref, "option", "O")


def _estimate(st: Stp, ref: str) -> dict:
    """An estimate named by its id or slug, or by its quantity when the quantity has exactly one."""
    ref = (ref or "").strip()
    n = st.item(ref) or st.item(f"E:estimate/{ref}")
    if n is not None and n.get("type") == "estimate":
        return n
    q = quantity(st, ref)
    es = [e for e in st.items("estimate") if e.get("of") == q["id"]]
    if len(es) == 1:
        return es[0]
    if not es:
        raise StpError(f"{q['id']} has no estimate yet: set one before linking it.")
    raise StpError(f"{q['id']} has estimates under several options ({', '.join(e['id'] for e in es)}): name the "
                   f"estimate.")


def number(v: Any, what: str) -> int | float:
    """A figure from a tool's text or a route's JSON: a whole number stays whole."""
    if isinstance(v, bool):
        raise StpError(f"{what} must be a number, not {v!r}.")
    if isinstance(v, (int, float)):
        x = v
    else:
        s = str(v).strip()
        if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", s):
            s = s.replace(",", "")                   # 18,000: a thousands comma
        try:
            x = int(s) if re.fullmatch(r"[-+]?\d+", s) else float(s)
        except ValueError:
            raise StpError(f"{what} must be a number, not {v!r}.") from None
    if isinstance(x, float) and not (x == x and abs(x) != float("inf")):
        raise StpError(f"{what} must be a finite number, not {v!r}.")
    return x


def numbers(v: Any, what: str) -> list:
    if isinstance(v, list):
        return [number(x, what) for x in v]
    parts = [p for p in re.split(r"[\s,;]+", str(v).strip().strip("[]")) if p]
    return [number(p, what) for p in parts]


def refs(v: Any) -> list[str]:
    """A list of references from a list or a comma-separated text; a bare map node (`p2`) is written `map#p2`."""
    items = v if isinstance(v, list) else [p for p in re.split(r"[,\s]+", str(v or "").strip().strip("[]")) if p]
    out = []
    for x in items:
        x = str(x).strip()
        out.append(f"map#{x}" if re.fullmatch(r"[a-z]+[0-9]+", x) else x)
    return out


def _absent(v: Any) -> bool:
    return v is None


def _clear(v: Any) -> bool:
    return v == "" or v == []


def _set(item: dict, key: str, v: Any) -> None:
    """Patch one field: None leaves it, an empty text or list clears it, anything else sets it."""
    if _absent(v):
        return
    if _clear(v):
        item.pop(key, None)
    else:
        item[key] = v


latest_run = stp.latest_run


def stage_of(st: Stp) -> None:
    st.header["stage"] = stp.stage_held(st)


def _solution(st: Stp) -> None:
    """The header's solution from the settled decisions: the latest settled one's choice, or none."""
    settled = [d for d in st.items("decision") if isinstance(d.get("settled"), dict) and d["settled"].get("at")]
    if settled:
        st.header["solution"] = max(settled, key=lambda d: str(d["settled"]["at"]))["chose"]
    else:
        st.header.pop("solution", None)


def unread(st: Stp) -> list[str]:
    """What the file holds that stp/1 does not read: kept as it is, and named here."""
    out = []
    for k in st.header:
        if k not in stp.HEADER_KEYS:
            out.append(f"The header's {k} is not read by stp/1: kept as it is.")
    for n in st.nodes:
        if not isinstance(n, dict) or n.get("type") not in KNOWN:
            continue
        extra = [k for k in n if k not in _ENVELOPE and k not in KNOWN[n["type"]]]
        if extra:
            out.append(f"{n.get('id')} has {', '.join(extra)}, which stp/1 does not read: kept as it is.")
    return out


# ====================================================================================================================
# The operations, one per tool
# ====================================================================================================================

def confirm_map(st: Stp | None, at: Beside, *, by: str | None = None, name: str | None = None,
                issue: str | None = None) -> Change:
    """The person confirms the map: its sha256 now, who and when. Makes the file when there is none (its name from
    the map's title, its issue the map's root issue). Options open only after this."""
    if at.map is None:
        raise StpError(f"The map {at.map_name or 'beside the file'} cannot be read: make the map first.")
    try:
        g = girraph.loads(at.map.decode("utf-8-sig"))
    except (girraph.GirraphError, UnicodeDecodeError) as e:
        raise StpError(f"The map cannot be read: {e}") from None
    roots = [n for n in g.roots() if n.type == "issue"]
    made = st is None
    if st is None:
        if not roots and not issue:
            raise StpError("The map has no issue at its root: a problem starts from the issue it answers.")
        header: dict[str, Any] = {"oes": stp.FORMAT}
        try:
            from . import macrocosm as _mc          # enough's grammar version; absent where the module is carried alone
            header["macrocosm"] = _mc.MACROCOSM_VERSION
        except ImportError:
            pass
        header.update({"id": f"stp/{at.slug}", "name": (name or g.title or roots[0].label).strip(),
                       "map": {"path": at.map_name, "issue": issue or roots[0].id}, "stage": "map"})
        st = Stp(header=header, nodes=[])
    mp = st.header.get("map") if isinstance(st.header.get("map"), dict) else {}
    st.header["map"] = {**mp, "confirmed": {"at": at.now, "by": (by or PERSON).strip(), "sha256": sha(at.map)}}
    return Change(st, f"made {at.name} and confirmed the map" if made else "confirmed the map again")


def add_option(st: Stp | None, at: Beside, *, name: str, summary: str, id: str | None = None,
               baseline: bool = False, takes: Any = None, leaves: Any = None, sets: str | None = None,
               says: str | None = None, short: str | None = None) -> Change:
    """Add an option. `short`: an optional shorter name a screen shows (with none, a screen cuts the name with an
    ellipsis)."""
    st = _need(st)
    name, summary = (name or "").strip(), (summary or "").strip()
    if not name:
        raise StpError("An option needs a name.")
    if not summary:
        raise StpError("An option needs a summary: a sentence saying what it does.")
    item: dict[str, Any] = {"id": _new_id(st, "O", "option", id, name), "type": "option", "name": name}
    if (short or "").strip():
        item["short"] = str(short).strip()
    item["summary"] = summary
    if baseline:
        item["baseline"] = True
    for k, v in (("takes", refs(takes) if takes else None), ("leaves", refs(leaves) if leaves else None),
                 ("sets", (sets or "").strip() or None), ("says", (says or "").strip() or None)):
        if v:
            item[k] = v
    _insert(st, item)
    return Change(st, f"added {item['id']}", item)


def update_option(st: Stp | None, at: Beside, *, id: str, name: str | None = None, summary: str | None = None,
                  baseline: bool | None = None, takes: Any = None, leaves: Any = None, sets: str | None = None,
                  says: str | None = None, short: str | None = None) -> Change:
    st = _need(st)
    o = option(st, id)
    patch = {"name": name, "short": short, "summary": summary,
             "takes": refs(takes) if takes not in (None, "") else takes,
             "leaves": refs(leaves) if leaves not in (None, "") else leaves, "sets": sets, "says": says}
    if not any(v is not None for v in patch.values()) and baseline is None:
        raise StpError("Nothing to change: give a name, short, summary, takes, leaves, sets, says or baseline (an "
                       "empty one clears it).")
    if name is not None or short is not None:
        _repin_legacy(st)
    for k, v in patch.items():
        _set(o, k, v.strip() if isinstance(v, str) else v)
    if baseline is True:
        o["baseline"] = True
    elif baseline is False:
        o.pop("baseline", None)
    return Change(st, f"changed {o['id']}", o)


def _repin_legacy(st: Stp) -> None:
    """A run that pinned the model in its legacy form (every field of an option, before names stopped counting) and
    is current is pinned again in the form now used: the same model, so a rename that follows leaves it current."""
    old, now = stp.model_digest(st, legacy=True), stp.model_digest(st)
    for r in st.items("run"):
        read = r.get("read")
        if isinstance(read, dict) and read.get("model") == old and old != now:
            read["model"] = now


class MergeRefused(StpError):
    """A merge of two options that disagree on an issue, with no position said to win there. `disagree`: one entry
    per issue, `{issue, positions: {option id: position}}`, in the map's order of the kept option's takes."""

    def __init__(self, message: str, disagree: list[dict]):
        super().__init__(message)
        self.disagree = disagree


def _wins(v: Any) -> dict[str, str]:
    """`wins` as {issue: position}, both written `map#<node>`: from a mapping, or a text of `issue: position` pairs
    (`q2: p3, q4 = p7`)."""
    if v is None or _clear(v):
        return {}
    if isinstance(v, dict):
        pairs = list(v.items())
    else:
        pairs = re.findall(r"([\w#-]+)\s*[:=]\s*([\w#-]+)", str(v))
        if not pairs:
            raise StpError(f"wins pairs an issue with the position that wins it (q2: p3); {v!r} is not that.")
    return {refs([str(i)])[0]: refs([str(p)])[0] for i, p in pairs}


def merge_options(st: Stp | None, at: Beside, *, id: str, into: str, wins: Any = None) -> Change:
    """Merge one option into another: the option `into` takes the positions and leaves the issues of both, and the
    option `id` is removed (its id is not reused). Where the two take different positions on one issue of the map,
    `wins` says which position the merged option takes (`{issue: position}`); without it the merge is refused with
    `MergeRefused`, which names each such issue and the two positions. An issue the merged option takes a position on
    is no longer one it leaves."""
    st = _need(st)
    gone, keep = option(st, id), option(st, into)
    if gone["id"] == keep["id"]:
        raise StpError(f"{gone['id']} cannot be merged into itself.")
    if gone.get("baseline") is True:
        raise StpError(f"{gone['id']} is the baseline, \"as it is\": it cannot be merged away.")
    parent: dict[str, str] = {}
    if at.map is not None:
        try:
            g = girraph.loads(at.map.decode("utf-8-sig"))
            parent = {f"map#{n.id}": f"map#{n.parent}" for n in g.nodes.values() if n.parent}
        except (girraph.GirraphError, UnicodeDecodeError):
            parent = {}
    takes: list[str] = []
    on: dict[str, dict[str, str]] = {}            # issue -> {option id: position}
    for o in (keep, gone):
        for p in refs(o.get("takes") or []):
            if p not in takes:
                takes.append(p)
            if p in parent:
                on.setdefault(parent[p], {}).setdefault(o["id"], p)
    split = [{"issue": i, "positions": by} for i, by in on.items()
             if len(by) == 2 and by[keep["id"]] != by[gone["id"]]]
    chosen = _wins(wins)
    for i in chosen:
        if i not in {d["issue"] for d in split}:
            raise StpError(f"{i} is not an issue {keep['id']} and {gone['id']} take different positions on.")
    for d in split:
        win = chosen.get(d["issue"])
        if win is None:
            continue
        if win not in d["positions"].values():
            raise StpError(f"On {d['issue']} the merged option takes {' or '.join(d['positions'].values())}; "
                           f"{win} is neither.")
        takes = [p for p in takes if p == win or p not in d["positions"].values()]
    left = [d for d in split if d["issue"] not in chosen]
    if left:
        said = "; ".join(f"on {d['issue']}, {keep['id']} takes {d['positions'][keep['id']]} and {gone['id']} takes "
                         f"{d['positions'][gone['id']]}" for d in left)
        raise MergeRefused(f"{keep['id']} and {gone['id']} disagree: {said}. Say which position the merged option "
                           f"takes on each (wins, as {left[0]['issue'].removeprefix('map#')}: "
                           f"{left[0]['positions'][keep['id']].removeprefix('map#')}).", left)
    taken_on = {parent[p] for p in takes if p in parent}
    leaves = [x for x in dict.fromkeys(refs(keep.get("leaves") or []) + refs(gone.get("leaves") or []))
              if x not in taken_on]
    _set(keep, "takes", takes or ("" if "takes" in keep else None))
    _set(keep, "leaves", leaves or ("" if "leaves" in keep else None))
    st.nodes.remove(gone)
    return Change(st, f"merged {gone['id']} into {keep['id']}", keep, [gone["id"]])


_UNSET: Any = object()


def set_quantity(st: Stp | None, at: Beside, *, ref: str | None = None, name: str | None = None,
                 symbol: str | None = None, unit: str | None = None, value: Any = _UNSET, formula_: Any = None,
                 from_: dict | None = None, read: dict | None = None, outcome: bool | None = None,
                 answers: str | None = None, stance: str | None = None, says: str | None = None) -> Change:
    """Add a quantity, or change the one named by `ref` (its id, slug or symbol; else the one with `symbol`). A
    quantity takes its value from one place: giving a value, a formula or a cited figure clears the other two.
    Unless a stance is given, a value is `given`, a formula `derived`, a cited figure `observed`."""
    st = _need(st)
    q = None
    if ref:
        q = quantity(st, ref)
    elif symbol:
        q = next((x for x in stp.quantities(st) if x.get("symbol") == symbol.strip()), None)
    made = q is None
    if q is None:
        if not (name or "").strip() or not (symbol or "").strip():
            raise StpError("A new quantity needs a name and a symbol (the plain name formulas use).")
        q = {"id": _new_id(st, "E", "quantity", None, symbol.strip().replace("_", "-")), "type": "quantity",
             "symbol": symbol.strip(), "name": name.strip()}
    else:
        _set(q, "name", name.strip() if isinstance(name, str) else name)
        _set(q, "symbol", symbol.strip() if isinstance(symbol, str) else symbol)
    _set(q, "unit", unit.strip() if isinstance(unit, str) else unit)
    source = None
    if value is not _UNSET and value is not None:
        if _clear(value):
            q.pop("value", None)
        else:
            q["value"] = number(value, f"{q['id']}'s value")
            source = "observed" if from_ else "given"
            if not from_:
                for k in ("formula", "from", "read"):
                    q.pop(k, None)
    if formula_ is not None:
        if _clear(formula_):
            q.pop("formula", None)
        else:
            q["formula"] = formula_.strip() if isinstance(formula_, str) else formula_
            source = "derived"
            for k in ("value", "from", "read"):
                q.pop(k, None)
    if from_ is not None:
        if _clear(from_):
            q.pop("from", None)
            q.pop("read", None)
        else:
            q["from"] = from_
            source = "observed"
            q.pop("formula", None)
            if "ref" in from_:
                q.pop("value", None)
    if read is not None:
        _set(q, "read", read)
    if stance is not None:
        if stance and stance not in stp.STANCES:
            raise StpError(f"stance is one of {', '.join(stp.STANCES)}; {stance!r} is not.")
        _set(q, "stance", stance)
    elif source is not None:
        q["stance"] = source
    if outcome is True:
        q["outcome"] = True
    elif outcome is False:
        q.pop("outcome", None)
    _set(q, "answers", (refs(answers) or [""])[0] if answers else answers)
    _set(q, "says", says.strip() if isinstance(says, str) else says)
    if made:
        _insert(st, q)
    return Change(st, f"{'added' if made else 'changed'} {q['id']}", q)


def set_estimate(st: Stp | None, at: Beside, *, of: str, under: str | None = None, id: str | None = None,
                 low: Any = None, mid: Any = None, high: Any = None, percentiles: Any = None, floor: Any = None,
                 ceiling: Any = None, data: Any = None, terms: Any = None, stance: str | None = None,
                 by: str | None = None, question: str | None = None, says: str | None = None,
                 from_: Any = None, around: Any = None) -> Change:
    """Give a quantity's range (low, middle, high; or data), under one option or under none. The person's figures are
    `given`; a proposal is `assumed`, given by the probability-manager, until the person accepts or changes it. The
    range is fitted before it is written, and a range that cannot be fitted is refused with the fit's sentence. A
    new estimate takes the next stream; a changed one keeps its stream. `from_`: where the data come from, written as
    a quantity's `from` is (`{source, where}` or `{ref, field}`; an empty one clears it); it goes with data, never
    with a range, and data cited without a stance given are `observed`. A range given in place of data drops it.
    `around`: the one figure a range is proposed around, cited as a quantity's figure is (`{ref, field, read}` or
    `{source, where, value}`; an empty one clears it); it goes with a range, never with data or `from`, and a range
    given around a figure without a stance is `assumed` (accepting it makes it `given`; `observed` is refused). Data
    given in its place drop it."""
    st = _need(st)
    q = quantity(st, of)
    oid = option(st, under)["id"] if under else None
    e = next((x for x in st.items("estimate") if x.get("of") == q["id"] and x.get("under") == oid), None)
    made = e is None
    cite = None if from_ is None or _clear(from_) else from_
    near = None if around is None or _clear(around) else around
    if cite is not None and near is not None:
        raise StpError(stp.around_with_from(e["id"] if e else q["id"]))
    if cite is not None and not (stance or "").strip():
        stance = "observed"                    # data cited: fitted from what was observed
    if near is not None and not (stance or "").strip() and (e is None or "around" not in e):
        stance = "assumed"                     # a range proposed around a figure: assumed until accepted
    stance = (stance or "").strip() or (e.get("stance") if e and stance is None else "") or "given"
    if stance not in ("given", "assumed", "observed"):
        raise StpError(f"An estimate's stance is given (the person gave it), assumed (proposed, not yet accepted) or "
                       f"observed (fitted from cited data); {stance!r} is not.")
    if e is None:
        slug = q["id"].split("/", 1)[1] + ("-" + oid.split("/", 1)[1] if oid else "")
        e = {"id": _new_id(st, "E", "estimate", id, slug), "type": "estimate", "of": q["id"]}
        if oid:
            e["under"] = oid
        e["var"] = stp.next_stream(st)
    if cite is not None:
        if not stp.cites(cite):
            raise StpError(stp.estimate_from_neither(e["id"]))
        if any(x is not None for x in (low, mid, high)) or (data is None and "data" not in e):
            raise StpError("from cites the data an estimate is fitted from: give it with data, not with low, mid and "
                           "high. A range proposed around one figure cites it with around.")
    if near is not None:
        if not (isinstance(near, dict) and stp.cites(near)):
            raise StpError(stp.around_neither(e["id"]))
        if data is not None or ("data" in e and not any(x is not None for x in (low, mid, high))):
            raise StpError(stp.around_with_data(e["id"]))
        if stance == "observed":
            raise StpError(stp.around_observed(e["id"]))
    three = [x for x in (low, mid, high) if x is not None]
    if three and data is not None:
        raise StpError("Give low, mid and high, or data, not both.")
    if three:
        for k, v in (("low", low), ("mid", mid), ("high", high)):
            if v is not None:
                e[k] = number(v, f"{e['id']}'s {k}")
        if not all(k in e for k in ("low", "mid", "high")):
            raise StpError(f"{e['id']} needs low, mid and high, or data.")
        e.pop("data", None)
        e.pop("terms", None)
        e.pop("from", None)                    # the data it cited are gone
    elif data is not None:
        e["data"] = numbers(data, f"{e['id']}'s data")
        e.pop("around", None)                  # data are not a range proposed around a figure
        for k in ("low", "mid", "high", "percentiles"):
            e.pop(k, None)
    elif made:
        raise StpError(f"{e['id']} needs low, mid and high, or data.")
    if percentiles is not None:
        _set(e, "percentiles", numbers(percentiles, "percentiles") if not _clear(percentiles) else percentiles)
    for k, v in (("floor", floor), ("ceiling", ceiling)):
        if v is not None:
            _set(e, k, v if _clear(v) else number(v, f"{e['id']}'s {k}"))
    if terms is not None:
        _set(e, "terms", terms if _clear(terms) else number(terms, "terms"))
    if cite is not None:
        e["from"] = {k: v.strip() if isinstance(v, str) else v for k, v in cite.items()}
    elif from_ is not None:
        e.pop("from", None)
    if near is not None:
        e["around"] = {k: v.strip() if isinstance(v, str) else v for k, v in near.items()}
    elif around is not None:
        e.pop("around", None)
    if e.get("around") and stance == "observed":
        raise StpError(stp.around_observed(e["id"]))
    e["stance"] = stance
    e["given"] = {"by": (by or "").strip() or (PROPOSER if stance == "assumed" else PERSON), "on": at.today}
    _set(e, "question", question)
    _set(e, "says", says.strip() if isinstance(says, str) else says)
    # Put the fields in the contract's order, whatever order they were set in.
    order = ("id", "type", "of", "under", "var", "low", "mid", "high", "percentiles", "floor", "ceiling", "data",
             "terms", "from", "around", "stance", "given", "question")
    tidy = {k: e[k] for k in order if k in e}
    tidy.update({k: v for k, v in e.items() if k not in tidy})
    e.clear()
    e.update(tidy)
    try:
        stp._fit(e)
    except sipmath.Refused as r:
        raise StpError(str(r)) from None
    except (TypeError, ValueError, KeyError):
        pass                                   # estimate-range says what is wrong, in the lint's words
    if "library" not in st.header:
        st.header["library"] = {"path": at.slug + LIBRARY_SUFFIX, "entity": ENTITY, "trials": stp.TRIALS}
    if made:
        _insert(st, e)
        st.header["next-var"] = max(stp.next_stream(st), e["var"] + 1)
    return Change(st, f"{'added' if made else 'changed'} {e['id']} (stream {e['var']})", e)


def link_quantities(st: Stp | None, at: Beside, *, between: Any, strength: Any, moves: str | None = None,
                    id: str | None = None, says: str | None = None) -> Change:
    """Two estimates that move together (or apart): weak, medium or strong (0.3, 0.5, 0.8), or a figure between 0
    and 1. Each side is an estimate, or a quantity with exactly one estimate. A pair already linked is changed."""
    st = _need(st)
    pair = refs(between) if not isinstance(between, list) else [str(x) for x in between]
    if len(pair) != 2:
        raise StpError("A link joins two estimates: give between as two ids.")
    a, b = (_estimate(st, x)["id"] for x in pair)
    if a == b:
        raise StpError(f"A link joins two different estimates; both sides are {a}.")
    if isinstance(strength, str) and strength.strip() in stp.STRENGTH:
        s: Any = strength.strip()
    else:
        s = number(strength, "strength")
        if not 0 < s < 1:
            raise StpError("strength is weak, medium, strong, or a figure between 0 and 1.")
    if moves not in (None, "", "together", "apart"):
        raise StpError(f"moves is together or apart; {moves!r} is not.")
    ln = next((x for x in st.items("link") if set(x.get("between") or []) == {a, b}), None)
    made = ln is None
    if ln is None:
        ln = {"id": _new_id(st, "E", "link", id, f"{a.split('/', 1)[1]}-and-{b.split('/', 1)[1]}"),
              "type": "link", "between": [a, b]}
    ln["strength"] = s
    if moves == "apart":
        ln["moves"] = "apart"
    elif moves is not None:
        ln.pop("moves", None)
    _set(ln, "says", says.strip() if isinstance(says, str) else says)
    if made:
        _insert(st, ln)
    return Change(st, f"{'linked' if made else 'changed the link'} {a} and {b} ({s})", ln)


def set_passmark(st: Stp | None, at: Beside, *, id: str | None = None, name: str | None = None,
                 of: str | None = None, test: str | None = None) -> Change:
    """What passing means: a name, the quantity it measures, and one condition (`turned_away <= 20`). Changes the
    passmark named by `id` when there is one."""
    st = _need(st)
    p = None
    if id:
        n = st.item(id) or st.item(f"E:passmark/{id}")
        p = n if n is not None and n.get("type") == "passmark" else None
    made = p is None
    if p is None:
        if not ((name or "").strip() and of and (test or "").strip()):
            raise StpError("A new passmark needs a name, the quantity it is of, and a test.")
        p = {"id": _new_id(st, "E", "passmark", id, name or ""), "type": "passmark"}
    _set(p, "name", name.strip() if isinstance(name, str) else name)
    if of:
        p["of"] = quantity(st, of)["id"]
    _set(p, "test", test.strip() if isinstance(test, str) else test)
    if made:
        _insert(st, p)
    return Change(st, f"{'added' if made else 'changed'} {p['id']}", p)


def library_text(st: Stp, at: Beside) -> str | None:
    """The library the file's estimates make, as `.SIPmath` text; None when there are no estimates. When the library
    beside the file already holds these figures, its own text is returned as it is (its date, provenance and layout
    kept), so a library is written again only when a figure in it changed. A figure that differs by no more than
    `sipmath.SAME` (a last bit from another system's `exp` or `log`, or a twelfth digit rounded the other way there)
    has not changed, so neither the library nor the run that pinned it goes out of date for that alone. Raises
    `sipmath.Refused`."""
    if not st.items("estimate"):
        return None
    sips, links = stp.library_sips(st)
    lh = st.header.get("library") if isinstance(st.header.get("library"), dict) else {}
    trials = lh.get("trials") if stp._whole(lh.get("trials")) else stp.TRIALS
    lib = sipmath.write_library(at.slug, sips, provenance=f"{at.name}, made by enough", date=at.today,
                                links=links, trials=trials)
    if at.library is not None:
        kept = ""
        try:
            old = json.loads(at.library.decode("utf-8-sig"))
            kept = at.library.decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            old = None
        if isinstance(old, dict) and sipmath.same_library(old, lib):
            return kept
    return json.dumps(lib, indent=1) + "\n"


def _passes(st: Stp, lib: dict, n: int) -> tuple[dict[str, list[float]], dict[str, dict[str, list[bool]]]]:
    """The draws and, per option and passmark, which trials pass: the trials `stp.recompute` works, kept whole."""
    draws = sipmath.generate(lib, n)
    tests = [(p["id"], formula.parse(p["test"]).statements[0].expr) for p in st.items("passmark")]
    out: dict[str, dict[str, list[bool]]] = {}
    for o in stp.options(st):
        inputs = [((st.item(qid) or {}).get("symbol"), draws[stp.sip_name(e["id"])])
                  for qid, e in stp.estimates_for(st, o["id"]).items()]
        stmts = stp._statements(st, o)
        base = stp._constants(st)
        rows: dict[str, list[bool]] = {pid: [] for pid, _ in tests}
        for i in range(n):
            env = dict(base)
            for sym, col in inputs:
                env[sym] = col[i]
            formula.settle(stmts, env)
            for pid, expr in tests:
                rows[pid].append(formula.evaluate(expr, env) is True)
        out[o["id"]] = rows
    return draws, out


def worth_asking(st: Stp, lib: dict, n: int, results: list[dict]) -> dict:
    """For each passmark two or more options are scored on: which estimates are worth asking about next. Method
    `tenths 1`: the option with the highest chance leads; sort the trials by one estimate's draws and cut them into
    tenths; in each tenth, the option that passes most often leads there, and where the leader ties with another it
    still leads (a tie is not a change). An estimate's share is the share of the trials in tenths where another
    option leads: how often knowing it would change which option leads. The three largest shares above nothing,
    largest first, to 2 decimals."""
    draws, passes = _passes(st, lib, n)
    order = {o["id"]: i for i, o in enumerate(stp.options(st))}
    chances = {r["option"]: r.get("chances") or {} for r in results}
    out: dict[str, list] = {}
    for p in st.items("passmark"):
        pid = p["id"]
        scored = [o for o in order if pid in chances.get(o, {})]
        if len(scored) < 2:
            continue
        lead = max(scored, key=lambda o: (chances[o][pid], -order[o]))
        rows = []
        for k, e in enumerate(st.items("estimate")):
            col = draws[stp.sip_name(e["id"])]
            by_draw = sorted(range(n), key=lambda i: (col[i], i))
            moved = 0
            for t in range(10):
                group = by_draw[t * n // 10:(t + 1) * n // 10]
                if group:
                    led = sum(passes[lead][pid][i] for i in group)
                    # another option leads here only when it passes more often: a tie leaves the leader leading
                    if any(sum(passes[o][pid][i] for i in group) > led for o in scored if o != lead):
                        moved += len(group)
            share = round(moved / n, 2)
            if share > 0:
                rows.append((-share, k, e["id"], share))
        out[pid] = [{"estimate": eid, "share": sh} for _, _, eid, sh in sorted(rows)[:3]]
    return {"method": WORTH_METHOD, "passmarks": out}


_CANNOT_RUN = ("one-source", "no-cycle", "formula-names", "sets-declared", "passmark-of", "estimate-of",
               "estimate-range", "estimate-fits", "link-shape", "symbol-unique", "option-baseline")


def run_stp(st: Stp | None, at: Beside, *, trials: Any = None) -> Change:
    """Run every option on the same trials and record it: the chances of each passmark, the 10/50/90 figures and
    mean of each measure, what moves each measure most, and which estimates are worth asking about next. Pins the
    model's, the map's and the library's sha256 and every stream, so any later change makes it out of date."""
    st = _need(st)
    if not stp.options(st):
        raise StpError("There are no options to run: add them first.")
    if not st.items("passmark"):
        raise StpError("A problem with no passmark cannot be run: say what passing means first (set_passmark).")
    if at.map is None:
        raise StpError("The map beside the file cannot be read, and a run pins it: put the map back first.")
    lh = st.header.get("library") if isinstance(st.header.get("library"), dict) else {}
    n = int(number(trials, "trials")) if trials not in (None, "") else (
        lh.get("trials") if stp._whole(lh.get("trials")) else stp.TRIALS)
    if n < 10:
        raise StpError("A run needs at least 10 trials.")
    probe = copy.deepcopy(st)
    probe.header["stage"] = "run"
    rep = stp.lint(probe, map_text=at.map, beside=False)
    bad = [f.message for f in rep.errors if f.check in _CANNOT_RUN]
    # An option added after the latest run is let in with a warning ("Not run yet"); a new run waits for its values.
    bad += [_waiting(f.message) for f in rep.warnings if f.check == "one-source"]
    if bad:
        raise StpError("It cannot be run yet: " + " ".join(dict.fromkeys(bad[:3])))
    try:
        text = library_text(st, at)
    except sipmath.Refused as r:
        raise StpError(str(r)) from None
    lib = json.loads(text.removeprefix("\ufeff")) if text else {
        "name": at.slug, "objectType": "sipModel", "libraryType": "SIPmath_3_0", "U01": {"rng": []}, "sips": []}
    started = time.perf_counter()
    try:
        results = stp.recompute(st, lib, n)
        worth = worth_asking(st, lib, n, results)
    except (sipmath.Refused, formula.FormulaError) as e:
        raise StpError(f"It cannot be run: {e}") from None
    took = time.perf_counter() - started
    company = {}
    for iid in stp.company_cited(st):          # a quantity's company figure, and the figure a range is around
        rd = stp.company_read(st.item(iid) or {}) or {}
        if rd:
            company[iid] = {k: rd[k] for k in ("value", "etag", "at") if k in rd}
    read: dict[str, Any] = {"model": stp.model_digest(st),
                            "map": {"path": st.header["map"]["path"], "sha256": sha(at.map)}}
    if text is not None:
        read["library"] = {"path": lh.get("path") or at.slug + LIBRARY_SUFFIX, "sha256": sha(text)}
    read["company"] = company
    read["streams"] = stp.streams(st)
    run: dict[str, Any] = {"id": _numbered_id(st, "R", "run"), "type": "run", "at": at.now, "trials": n,
                           "same-trials": True, "engine": stp.ENGINE, "read": read}
    assumed = [e["id"] for e in st.items("estimate") if e.get("stance") == "assumed"]
    if assumed:
        run["assumed"] = assumed
    run["results"] = results
    run["worth-asking"] = worth
    _insert(st, run)
    return Change(st, f"ran {run['id']}: {n} trials, {len(results)} options", run, library=text, took=took)


def record_decision(st: Stp | None, at: Beside, *, chose: str, because: str, over: Any = None,
                    run: str | None = None, would_change: list | None = None, review: str | None = None,
                    by: str | None = None, name: str | None = None, on: str | None = None) -> Change:
    """The person's decision, in their words: the option chosen, over which, why (any figure in digits must be one
    its run shows), on which run (the latest unless named), what would change it, and when to look again. Not yet
    settled: settling it is the person's own confirmation. `on`: the day (or month) it was made, when that was
    earlier than today; never after today."""
    st = _need(st)
    day = past_date(on, at, "The decision's date (on)")
    c = option(st, chose)["id"]
    others = [o["id"] for o in stp.options(st) if o["id"] != c]
    ov = [option(st, x)["id"] for x in refs(over)] if over else others
    if run:
        r = _item(st, run, "run", "R")["id"]
    elif st.items("run"):
        r = latest_run(st)["id"]
    else:
        raise StpError("A decision rests on a run: run the problem first.")
    if not (because or "").strip():
        raise StpError("A decision needs a because, in the person's words.")
    d: dict[str, Any] = {"id": _numbered_id(st, "S", "decision"), "type": "decision"}
    if name:
        d["name"] = name.strip()
    d.update({"chose": c, "over": ov, "because": because.strip(), "run": r})
    wc = []
    for w in would_change or []:
        qref, says = (w.get("quantity"), w.get("says")) if isinstance(w, dict) else w
        entry = {"quantity": quantity(st, str(qref))["id"]}
        if says:
            entry["says"] = str(says).strip()
        wc.append(entry)
    if wc:
        d["would-change"] = wc
    if review:
        d["review"] = str(review).strip()
    d["by"] = (by or "").strip() or PERSON
    d["on"] = day or at.today
    _insert(st, d)
    return Change(st, f"recorded {d['id']}: chose {c}", d)


def settle_decision(st: Stp | None, at: Beside, *, id: str | None = None, by: str | None = None,
                    proposal: str | None = None, on: str | None = None) -> Change:
    """The person settles a decision: `settled: {by, at}`, and the header's solution becomes its choice (stage
    solved). Without an id, the one decision not yet settled. `on`: when it was settled (`settled.at`), when that was
    earlier than now: a day, a month, or the clock's own form; never after now, nor before the decision was made
    (named `on` because the operation's `at` is what lies beside the file; the tool and the route call it `at`). A
    decision already settled is refused: nothing un-settles one, and settling it again would overwrite `settled`."""
    st = _need(st)
    when = past_date(on, at, "The settling's date (at)", stamp=True)
    if id:
        d = _item(st, id, "decision", "S")
    else:
        open_ = [x for x in st.items("decision") if "settled" not in x]
        if len(open_) != 1:
            raise StpError("Name the decision to settle: " + (", ".join(x["id"] for x in open_) if open_
                                                              else "there is none waiting."))
        d = open_[0]
    if "settled" in d:
        s0 = d["settled"] if isinstance(d["settled"], dict) else {}
        raise StpError(f"{d['id']} is already settled (at {s0.get('at') or 'a time not written'}, by "
                       f"{s0.get('by') or 'someone not named'}): a settled decision is not settled again.")
    made = str(d.get("on") or "")
    if when and made and stp.date_before(when, made):
        raise StpError(f"The settling's date (at) is {when}, before {d['id']} was made ({made}).")
    s: dict[str, Any] = {"by": (by or "").strip() or PERSON, "at": when or at.now}
    if proposal:
        s["proposal"] = proposal.strip()
    d["settled"] = s
    _solution(st)
    return Change(st, f"settled {d['id']}: the solution is {d['chose']}", d)


def remove_item(st: Stp | None, at: Beside, *, id: str) -> Change:
    """Remove one item. Its id is not reused while anything still names it; a removal that leaves another item
    naming it is refused by the lint's sentence (remove that one first)."""
    st = _need(st)
    n = st.item((id or "").strip())
    if n is None:
        raise StpError(f"{id or '(nothing)'} is not an item of this problem.")
    st.nodes.remove(n)
    if n.get("type") == "decision":
        _solution(st)
    return Change(st, f"removed {n['id']}", None, [n["id"]])


# ====================================================================================================================
# The one door that writes
# ====================================================================================================================

def _read(p: Path) -> bytes | None:
    try:
        return p.read_bytes()
    except OSError:
        return None


def _write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.{os.getpid()}-{threading.get_ident()}.tmp")
    try:
        tmp.write_bytes(text.encode("utf-8"))
        os.replace(tmp, p)
    finally:
        if tmp.exists():
            tmp.unlink()


def _key(f: stp.Finding) -> tuple:
    return f.check, f.item, f.field, f.message


def _waiting(message: str) -> str:
    """A "Not run yet" warning said as the reason a run cannot start: the value it waits for."""
    return message.removeprefix(f"{stp.NOT_RUN_YET}: ").removesuffix(" A new run waits for it.")


def beside_names(path: Path, st: Stp | None, map_name: str | None = None) -> tuple[str, str]:
    """The map's and the library's names beside a file: the header's, else `<slug>.girraph` and `<slug>.SIPmath`."""
    slug = Beside(path.name).slug
    h = st.header if st else {}
    mp = h.get("map") if isinstance(h.get("map"), dict) else {}
    lb = h.get("library") if isinstance(h.get("library"), dict) else {}
    return (mp.get("path") if isinstance(mp.get("path"), str) else (map_name or slug + ".girraph"),
            lb.get("path") if isinstance(lb.get("path"), str) else slug + LIBRARY_SUFFIX)


def apply(path: Path | str, op: Callable[[Stp | None, Beside], Change], *, map_name: str | None = None) -> Result:
    """Read the file whole under its lock, change a copy with `op`, write its stage and its library, lint it, and
    write it, or refuse (`StpError`, the lint's sentence) when the change would add an error. `map_name`: the map
    beside a file not yet made."""
    path = Path(path)
    if not path.name.endswith(SUFFIX):
        raise StpError(f"{path.name} is not a problem file: its name ends in {SUFFIX}.")
    if map_name is not None and (Path(map_name).name != map_name or not map_name.endswith(".girraph")):
        raise StpError(f"The map is a .girraph file beside the problem's file; {map_name!r} is not.")
    with path_lock(path):
        before = stp.load(path) if path.is_file() else None
        if before is not None:
            before.path = path
        map_rel, lib_rel = beside_names(path, before, map_name)
        map_bytes, lib_bytes = _read(path.parent / map_rel), _read(path.parent / lib_rel)
        at = Beside(path.name, map_bytes, lib_bytes, now_text(), map_rel)
        ch = op(copy.deepcopy(before) if before is not None else None, at)
        st = ch.st
        st.path = path
        stage_of(st)
        refusal = None
        lib_new: str | None
        if ch.library is not None:
            lib_new = ch.library
        else:
            try:
                lib_new = library_text(st, at)
            except (sipmath.Refused, KeyError, TypeError, ValueError) as e:
                refusal, lib_new = str(e), None
        if lib_new is None and refusal is None and lib_bytes is not None:
            lib_after: bytes | None = lib_bytes          # no estimates now: the library beside is left as it is
        else:
            lib_after = lib_new.encode("utf-8") if lib_new is not None else None
        had = {_key(f) for f in stp.lint(before, map_text=map_bytes, library_text=lib_bytes, beside=False).errors} \
            if before is not None else set()
        rep = stp.lint(st, map_text=map_bytes, library_text=lib_after, beside=False)
        new = [f.message for f in rep.errors if _key(f) not in had]
        if new:
            more = f" (and {len(new) - 3} more)" if len(new) > 3 else ""
            raise StpError(" ".join(dict.fromkeys(new[:3])) + more)
        if refusal:
            raise StpError(refusal)
        written = lib_new is not None and (lib_bytes is None or lib_new.encode("utf-8") != lib_bytes)
        if written and lib_new is not None:
            _write(path.parent / lib_rel, lib_new)
        text = stp.dumps(st)
        _write(path, text)
    return Result(ch, text, sha(text), [f.message for f in rep.warnings], unread(st), written)


def read(path: Path | str) -> tuple[Stp, stp.Report]:
    """The file and its lint, with the map and the library beside it."""
    st = stp.load(path)
    return st, stp.lint(st)


def item_text(n: dict) -> str:
    """One item as the file writes it (block style)."""
    return stp._canon_item(n, 0)


__all__ = ["SUFFIX", "LIBRARY_SUFFIX", "STAGE_KINDS", "Beside", "Change", "Result", "apply", "read", "confirm_map",
           "add_option", "update_option", "set_quantity", "set_estimate", "link_quantities", "set_passmark",
           "merge_options", "MergeRefused", "run_stp", "record_decision", "settle_decision", "remove_item", "library_text", "worth_asking",
           "unread", "taken", "path_lock", "now_text", "sha", "item_text"]
