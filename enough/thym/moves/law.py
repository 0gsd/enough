"""The fabulaw's staged derive (0.9.4; the design `docs/v094-fabulaw-design.md`, section 7; MacroCOSM OES 18.4.11): the
moves behind `defaults/thym/decompile-fabulaw.thym`, one canon text taken apart as law, a stage at a time.

No move is new. Four standard moves take a canon by new `as` words, and each is reached by one dispatch line:

| call | stage | asks | gives |
|---|---|---|---|
| `survey t as law with h` | 1 survey | no | `source.texts` and a `C:part` for every section of the text, with its lines |
| `construe t as cast with f` | 2 cast | yes, once for each part | terms, parties, reaches, things, quantities |
| `derive t as law with f` | 3 laws | yes, once for each part | acts, procedures and their steps, laws with their lines |
| `construe t as rank with f` | 4 rank | yes, once | the ranks, each law's rank, the `unless` links |
| `construe t as closure with f` | 5 closure | yes, once | rule finds the parties that act with no residual law, every `{pending}` field and every act no law names; a model words the residual laws and the gaps |
| `construe t as collide with f` | 6 collide | yes, once for each batch | rule proposes the pairs of laws that share what they are about, read or write; a model judges each pair |
| `construe t as supply with f` | 7 supply | yes, once for each open gap | a supplied law for each open gap; the host runs it only on `supply: defaults` |
| `question f` of a fabulaw | 9 ask | no | a question for every open gap and every conflict settled by nothing, by rule |

**A derive never invents law.** Every item a model gives cites lines of the part it was shown, and an answer that cites
lines outside it is refused and asked again. A field the canon does not fill is written `{pending: …}`, and the closure
stage turns each one into a gap. A reference that names nothing the build holds is dropped, and a field left with
nothing becomes pending. A residual law the canon does not give is a gap. Only `supply` writes law the canon does not
say, marked `stance: assumed`, sourced to the gap it closes, and only when the person asks for it.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from typing import Any

from enough import macrocosm as mc
from enough.thym.moves import MoveError, answer_mapping, fabula_doc, model_of
from enough.thym.registry import MOVES
from enough.thym.values import Value, plain

FLAVOUR = "fabulaw"
#: The `as` words of `construe` that are the fabulaw's stages; `derive … as law` is stage 3, `survey … as law` stage 1.
CONSTRUE_AS = ("cast", "rank", "closure", "collide", "supply")
#: The longest part a request shows; a longer section is cut at its blank lines.
PART_LINES = 150
#: How often one request is asked before the stage is refused.
TRIES = 3
#: The most characters one request sends (the inputs' own texts); past it the request is refused unsent.
REQUEST_CHARS = 48_000
#: The most pairs of laws the collide stage proposes, and how many go in one request.
COLLIDE_PAIRS = 40
COLLIDE_BATCH = 20
FORCES = ("must", "must-not", "should", "should-not", "may", "can", "cannot", "counts-as", "holds")
DUTIES = ("must", "must-not")
READ_STANCES = ("observed", "deduced")
SETTLED_BY = ("rank", "exception", "later", "narrower", "nothing")      # `ruling` is the owner's, never a model's
PARTY_KINDS = ("person", "machine", "body", "role")
REACH_KINDS = ("place", "time", "phase", "state", "company")
CONFIDENCE = {"observed": 0.9, "deduced": 0.7}

#: What the cast stage writes: the answer's key, the kind's id prefix, and the fields kept as given.
CAST = {
    "terms": ("L:term", ("sense",)),
    "parties": ("C:party", ("kind", "count", "is", "moved-by")),
    "reaches": ("C:reach", ("kind", "within", "says")),
    "things": ("C:structure", ("shape", "values", "invariants", "says")),
    "quantities": ("C:quantity", ("of", "measure", "unit", "range", "values", "starts", "floor", "ceiling", "fixed",
                                  "symbol")),
}
#: A reference field, what it may name (id prefixes), and whether it holds a list.
REFS = {
    ("C:party", "is"): (("C:party",), True),
    ("C:reach", "within"): (("C:reach",), False),
    ("C:quantity", "of"): (("C:reach", "C:party", "C:structure"), False),
    ("C:act", "by"): (("C:party",), True),
    ("C:act", "on"): (("C:structure", "C:quantity", "C:party", "C:reach"), True),
    ("C:procedure", "by"): (("C:party",), True),
    ("C:procedure", "reach"): (("C:reach",), False),
    ("C:procedure", "of"): (("C:act",), False),
    ("T:event", "agent"): (("C:party",), False),
    ("T:event", "act"): (("C:act",), False),
    ("C:law", "binds"): (("C:party",), True),
    ("C:law", "reach"): (("C:reach",), True),
    ("C:law", "of"): (("C:act", "C:structure", "C:quantity", "C:procedure", "C:party"), True),
    ("C:law", "reads"): (("C:quantity",), True),
    ("C:law", "writes"): (("C:quantity",), True),
}

CAST_SAYS = ("a YAML mapping with five lists, each entry citing the lines of the part it rests on: terms "
             "{word, sense, lines}; parties {slug, name, summary, kind, count, is, moved-by, lines}; reaches {slug, "
             "name, summary, kind, within, says, lines}; things {slug, name, summary, shape, values, lines}; "
             "quantities {slug, name, summary, of, measure, unit, range, values, starts, floor, ceiling, fixed, lines}. "
             "Leave out any field the part does not give; stance is observed, or deduced when no one line says it")
LAWS_SAYS = ("a YAML mapping with three lists, each entry citing the lines of the part it rests on: acts {slug, name, "
             "summary, by, on, needs, does, lines}; procedures {slug, name, summary, of, by, reach, starts, ends, "
             "repeats, lines, steps: [{name, summary, agent, act, lines}]}; laws {slug, name, says, force, binds, "
             "reach, of, when, reads, writes, formula, unless: [{when, then}], breach: {then} or none, enforced-by, "
             "left-to: {who, how}, fixed, lines, stance}. Name parties, reaches, things and quantities by the slugs of "
             "the cast. Leave out any field the part does not give")
RANK_SAYS = ("a YAML mapping: ranks, a list of {slug, name, summary, number, breakable, says, lines}, a lower number "
             "prevailing; laws, a mapping from every law id shown to the slug of its rank; unless, a list of {law, "
             "when, then, by}, by naming the law that makes the exception")
CLOSURE_SAYS = ("a YAML mapping: residual, one entry for every party listed, {party, slug, name, says, force, rank, "
                "breach, lines, stance} when the canon says or implies what holds for it where no other law speaks, or "
                "{party, law} when a law already read, or one given here, says it; else {party, none: true}; gaps, "
                "one entry for every finding listed, {id, name, summary}, the summary one sentence saying what the "
                "canon leaves unsaid")
COLLIDE_SAYS = ("a YAML mapping: pairs, one entry for every pair listed, {of: [the two law ids], collide: yes or no}; "
                "when they collide, also name, summary, says, when, settled-by (rank, exception, later, narrower or "
                "nothing) and wins (the law that prevails, or the reading in words) unless settled-by is nothing")
SUPPLY_SAYS = ("a YAML mapping: law {name, says, force, rank, binds, reach, of, reads, writes, formula}, a default "
               "that closes the gap, naming only items the fabulaw holds; or none: true when no default fits")


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def is_fabulaw(v: Any) -> bool:
    return isinstance(v, Value) and v.type == "fabula" and fabula_doc(v)[0].get("flavour") == FLAVOUR


def _fabulaw(v: Any, what: str) -> tuple[dict, list[dict]]:
    if not isinstance(v, Value) or v.type != "fabula":
        raise MoveError(what)
    cat, items = fabula_doc(v)
    cat = {k: plain(x) for k, x in cat.items() if k != "nodes"}
    if cat.get("flavour") != FLAVOUR:
        raise MoveError(f"{what}; this fabula is a {cat.get('flavour') or 'fabulan'}, not a fabulaw")
    return cat, [plain(it) for it in items]


def slug(s: Any, most: int = 60) -> str:
    out = re.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).strip("-")
    return out[:most].strip("-") or "item"


def _fresh(base: str, used: set[str]) -> str:
    out, k = base, 2
    while out in used:
        out, k = f"{base}-{k}", k + 1
    used.add(out)
    return out


def _first_sentence(s: Any) -> str:
    t = " ".join(str(s or "").split())
    m = re.match(r"(.+?[.!?])(\s|$)", t)
    return (m.group(1) if m else t)[:400]


def _text_name(t: Value) -> str:
    p = t.field("path") if isinstance(t, Value) else None
    if isinstance(p, str) and p:
        return p.replace("\\", "/").rsplit("/", 1)[-1]
    return t.path.name if isinstance(t, Value) and t.path is not None else "canon.txt"


def text_lines(text: str) -> list[str]:
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    return [x.rstrip("\r") for x in lines]


def numbered(lines: list[str], a: int, b: int) -> str:
    return "\n".join(f"{n:>4}  {lines[n - 1]}" for n in range(a, b + 1))


def lines_of(v: Any) -> tuple[int, int] | None:
    m = re.match(r"^\s*L?(\d+)\s*(?:-\s*L?(\d+))?\s*$", str(v if v is not None else ""))
    if not m:
        return None
    a = int(m.group(1))
    b = int(m.group(2) or a)
    return (a, b) if b >= a else None


def _lines_text(a: int, b: int) -> str:
    return f"{a}" if a == b else f"{a}-{b}"


def _loc(path: str, a: int, b: int) -> str:
    return f"{path}#L{a}" if a == b else f"{path}#L{a}-L{b}"


def _span_of(it: dict) -> tuple[str | None, int, int] | None:
    sp = it.get("span")
    if not isinstance(sp, dict):
        return None
    ab = lines_of(sp.get("lines"))
    return (sp.get("file"), ab[0], ab[1]) if ab else None


def _prov(sources: list[str], confidence: float, state: str = "known") -> dict:
    return {"mode": "derived", "sources": [s for s in sources if s], "confidence": confidence, "state": state}


def _pending(says: str) -> dict:
    return {"pending": says}


def _stamp(ctx: Any) -> str:
    now = getattr(ctx, "now", None)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ") if now is not None else "1970-01-01T00:00:00Z"


def _with_run(cat: dict, ctx: Any, model: str | None, **derived: Any) -> dict:
    c = copy.deepcopy(cat)
    d = c.setdefault("derived", {})
    d.update({k: v for k, v in derived.items() if v is not None})
    if model:
        d["model"] = model
    prog = getattr(ctx, "program", None)
    entry = {"program": (getattr(prog, "name", None) or (str(prog).rsplit("/", 1)[-1] if prog else None)),
             "run": getattr(ctx, "run", None), "at": _stamp(ctx), "model": model}
    entry = {k: v for k, v in entry.items() if v}
    runs = d.setdefault("runs", [])
    same = next((r for r in runs if isinstance(r, dict) and entry.get("run") and r.get("run") == entry["run"]), None)
    if same is None:
        runs.append(entry)
    else:
        same.update({k: v for k, v in entry.items() if k not in same})
    return c


def _strings(d: dict) -> dict:
    return {k: (v if isinstance(v, Value) else Value("string", str(v))) for k, v in d.items() if v is not None}


def _held(inputs: dict, what: str) -> dict:
    size = sum(len(v.payload) if isinstance(v.payload, str) else 0 for v in inputs.values())
    if size > REQUEST_CHARS:
        raise MoveError(f"{what} would send {size} characters in one request, past the {REQUEST_CHARS} this build "
                        "sends; nothing was sent")
    return inputs


def _yaml(x: Any) -> str:
    from enough.thym.moves import code as _code
    return _code._yaml(x).rstrip("\n")


def _ask(ctx: Any, says: str, inputs: dict, read: Any, what: str) -> Any:
    """One request, asked again with what could not be taken until it reads, `TRIES` times; then a MoveError."""
    err = None
    for _try in range(TRIES):
        ins = dict(inputs)
        if err:
            ins["failed"] = Value("string", err)
        cand = ctx.ask({"schema": {"format": "yaml", "stamp": "engine", "says": says}, "repair": []}, ins)
        try:
            data = answer_mapping(cand.get("output") if isinstance(cand, dict) else cand)
            return read(data), model_of(data)
        except ValueError as e:
            err = str(e)
    raise MoveError(f"{what} could not be read: {err}")


class _Build:
    """The fabulaw so far, its items by id, and what a stage adds or changes."""

    def __init__(self, cat: dict, items: list[dict]) -> None:
        self.cat = cat
        self.items = items
        self.by_id = {str(it.get("id")): it for it in items}
        self.used = set(self.by_id)
        self.texts = [t for t in ((cat.get("source") or {}).get("texts") or []) if isinstance(t, dict)]

    def of(self, prefix: str) -> list[dict]:
        return [it for it in self.items if str(it.get("id", "")).startswith(prefix + "/")]

    def add(self, it: dict) -> dict:
        self.items.append(it)
        self.by_id[it["id"]] = it
        self.used.add(it["id"])
        return it

    def path(self) -> str:
        return str(self.texts[0].get("path")) if self.texts else "canon.txt"

    def parts(self) -> list[dict]:
        return [p for p in self.of("C:part") if _span_of(p)]

    def resolve(self, ref: Any, prefixes: tuple[str, ...]) -> str | None:
        """An id this build holds, given as an id or as a slug of one of the kinds `prefixes` names."""
        s = str(ref or "").strip()
        if not s:
            return None
        if s in self.by_id and any(s.startswith(p + "/") for p in prefixes):
            return s
        if "/" in s:
            s = s.rsplit("/", 1)[-1]
        for p in prefixes:
            if f"{p}/{slug(s)}" in self.by_id:
                return f"{p}/{slug(s)}"
        return None

    def value(self, ctx: Any, model: str | None, **derived: Any) -> Value:
        # written through JSON so that no mapping or list is held twice (a COSM file has no anchors)
        return Value("fabula", {**_with_run(self.cat, ctx, model, **derived), "nodes": json.loads(json.dumps(
            self.items))})


def _cited(row: dict, part: tuple[int, int], what: str, path: str) -> tuple[dict, list[str]]:
    """The span and sources of an entry that cites `lines` within the part shown; a ValueError otherwise."""
    ab = lines_of(row.get("lines"))
    if ab is None:
        raise ValueError(f"{what}: lines are missing or unreadable; cite the lines of the part it rests on, as 12 or "
                         "12-14")
    if ab[0] < part[0] or ab[1] > part[1]:
        raise ValueError(f"{what}: lines {_lines_text(*ab)} lie outside the part shown, {part[0]} to {part[1]}: cite "
                         "only lines of the part")
    return {"file": path, "lines": _lines_text(*ab)}, [_loc(path, *ab)]


def _stance(row: dict, what: str) -> str:
    s = row.get("stance") or "observed"
    if s not in READ_STANCES:
        raise ValueError(f"{what}: stance is observed or deduced; a derive writes nothing assumed")
    return str(s)


def _need(row: Any, keys: tuple[str, ...], what: str) -> dict:
    if not isinstance(row, dict):
        raise ValueError(f"{what} is not a mapping")
    missing = [k for k in keys if row.get(k) in (None, "", [])]
    if missing:
        raise ValueError(f"{what} needs {', '.join(missing)}")
    return row


def _list(data: dict, key: str) -> list:
    rows = data.get(key)
    if rows is None:
        return []
    if not isinstance(rows, list):
        raise ValueError(f"{key} is a list (empty when the part gives none)")
    return rows


def _settle_refs(b: _Build, new: list[dict]) -> list[str]:
    """Each reference of the new items resolved against the whole build: a name the build holds becomes its id; one it
    does not hold is dropped, and a field left with nothing becomes pending. Returns what was dropped, in words."""
    dropped: list[str] = []
    for it in new:
        kind = str(it["id"]).split("/", 1)[0]
        for (k, field), (prefixes, many) in REFS.items():
            if k != kind or field not in it or mc.is_pending(it[field]):
                continue
            raw = it[field] if isinstance(it[field], list) else [it[field]]
            got = []
            for r in raw:
                rid = b.resolve(r, prefixes)
                if rid is None:
                    dropped.append(f"{it['id']} {field} {r}")
                elif rid not in got:
                    got.append(rid)
            if got:
                it[field] = got if many else got[0]
            elif field == "agent" or (kind == "C:act" and field == "by"):
                it[field] = _pending(f"Who does this: the canon names {', '.join(str(x) for x in raw)}, which the "
                                     "build does not hold.")
            else:
                del it[field]
        if kind == "C:law":
            for sub in ("unless", "breach"):
                rows = it.get(sub) if sub == "unless" else [it.get(sub)]
                for r in rows or []:
                    if isinstance(r, dict) and "law" in r and not mc.is_pending(r["law"]):
                        rid = b.resolve(r["law"], ("C:law",))
                        if rid is None:
                            dropped.append(f"{it['id']} {sub}.law {r['law']}")
                            del r["law"]
                        else:
                            r["law"] = rid
            lt = it.get("left-to")
            if isinstance(lt, dict) and "who" in lt and not mc.is_pending(lt["who"]):
                rid = b.resolve(lt["who"], ("C:party",))
                if rid is None:
                    dropped.append(f"{it['id']} left-to.who {lt['who']}")
                    lt["who"] = _pending("Who decides: the canon names someone the build does not hold.")
                else:
                    lt["who"] = rid
            eb = it.get("enforced-by")
            if eb is not None and eb != "itself":
                got = [x for x in (b.resolve(r, ("C:party",)) for r in (eb if isinstance(eb, list) else [eb])) if x]
                if got:
                    it["enforced-by"] = got
                else:
                    dropped.append(f"{it['id']} enforced-by {eb}")
                    del it["enforced-by"]
    return dropped


# ---------------------------------------------------------------------------
# 1 survey: the parts, by rule
# ---------------------------------------------------------------------------

def _is_heading(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 80:
        return False
    if s.startswith("#"):
        return True
    letters = [c for c in s if c.isalpha()]
    return bool(letters) and not any(c.islower() for c in letters) and not s.startswith(("-", "*", "+"))


def parts_of(lines: list[str], most: int = PART_LINES) -> list[dict]:
    """The text's sections, by rule: a heading is a line written in capitals, or a markdown heading, standing alone
    between blank lines; a section runs from its heading to the last line before the next heading that is not blank.
    A heading with nothing under it before the next (a title) is no section. Lines before the first heading are a
    section of their own, and a section longer than `most` lines is cut at its blank lines. `[{heading, a, b}]`."""
    n = len(lines)
    heads = [i + 1 for i, x in enumerate(lines)
             if _is_heading(x) and (i == 0 or not lines[i - 1].strip()) and (i + 1 >= n or not lines[i + 1].strip())]
    starts = ([1] if not heads or heads[0] > 1 else []) + heads
    out: list[dict] = []
    for k, a in enumerate(starts):
        end = (starts[k + 1] - 1) if k + 1 < len(starts) else n
        b = end
        while b >= a and not lines[b - 1].strip():
            b -= 1
        heading = lines[a - 1].strip().lstrip("#").strip() if a in heads else None
        if b < a or (heading is not None and b == a):
            continue
        first = a
        while first <= b and not lines[first - 1].strip():
            first += 1
        for x, y in _cut(lines, first, b, most):
            out.append({"heading": heading, "a": x, "b": y})
    return out


def _cut(lines: list[str], a: int, b: int, most: int) -> list[tuple[int, int]]:
    out = []
    while b - a + 1 > most:
        stop = next((i for i in range(a + most - 1, a, -1) if not lines[i - 1].strip()), a + most - 1)
        end = stop
        while end > a and not lines[end - 1].strip():
            end -= 1
        out.append((a, end))
        a = stop + 1
        while a <= b and not lines[a - 1].strip():
            a += 1
    if a <= b:
        out.append((a, b))
    return out


def survey_law(ctx: Any, t: Value, **mods: Any) -> Value:
    """`survey t as law with h`: the canon text read by rule into the fabulaw's outline, `source.texts` and a `C:part`
    for each section (stage 1). `h` is the fabulaw of the catalog alone, which the host wrote."""
    h = mods.get("with")
    cat, _items = _fabulaw(h, "survey … as law takes the fabulaw of the catalog alone: survey t as law with h")
    path, text = _text_name(t), t.text()
    raw = text.encode("utf-8")
    sha = getattr(t, "sha256", None) or hashlib.sha256(raw).hexdigest()
    lines = text_lines(text)
    if not lines:
        raise MoveError(f"{path} holds no text: a fabulaw is taken from a canon that says something")
    src = dict(cat.get("source") or {}) if isinstance(cat.get("source"), dict) else {}
    old = next((x for x in src.get("texts") or [] if isinstance(x, dict) and x.get("path") == path), {})
    entry = {"path": path, "sha256": sha, "size": len(raw),
             **{k: old[k] for k in ("origin", "read") if k in old}}
    src.update({"kind": "canon", "texts": [entry]})
    cat = {**cat, "source": src}
    used: set[str] = set()
    nodes: list[dict] = []
    parts = parts_of(lines)
    heads = [p["heading"] for p in parts]
    for k, p in enumerate(parts, 1):
        a, b, head = p["a"], p["b"], p["heading"]
        name = head if head else f"Lines {a} to {b}"
        if head and heads.count(head) > 1:                  # a section cut in two, or two of one heading
            name = f"{head}, lines {a} to {b}"
        nodes.append({"id": _fresh(f"C:part/{slug(name)}", used), "type": "part", "name": name,
                      "summary": (f"The section of {path} headed {head}, lines {a} to {b}." if head else
                                  f"Lines {a} to {b} of {path}."),
                      "stance": "observed", "division": "section", "number": k,
                      **({"heading": head} if head else {}),
                      "span": {"file": path, "lines": _lines_text(a, b)},
                      "provenance": _prov([_loc(path, a, b)], 1)})
    c = _with_run(cat, ctx, None, at=_stamp(ctx), by="rules", mode="rules", completeness="outline")
    return Value("fabula", {**c, "nodes": nodes})


# ---------------------------------------------------------------------------
# 2 cast, 3 laws: one request for each part
# ---------------------------------------------------------------------------

def _part_inputs(b: _Build, job: str, part: dict, lines: list[str], **more: Any) -> dict:
    sp = _span_of(part)
    assert sp is not None
    return _held(_strings({"fabulaw": job, "name": str(b.cat.get("name") or ""), "path": b.path(),
                           "part": str(part["id"]).split("/", 1)[1], "heading": part.get("name"),
                           "lines": f"{sp[1]}-{sp[2]} of {len(lines)}", "text": numbered(lines, sp[1], sp[2]),
                           "bounds": _yaml((b.cat.get("continuity") or {}).get("bounds") or ""), **more}),
                 f"the {job} of {part['id']}")


def _cast_brief(b: _Build) -> str:
    rows = [{"id": it["id"], "name": it.get("name")} for p in ("C:party", "C:reach", "C:structure", "C:quantity")
            for it in b.of(p)]
    return _yaml(rows) if rows else "[]"


def _check_text(b: _Build, t: Value) -> list[str]:
    path = _text_name(t)
    if not any(x.get("path") == path for x in b.texts):
        raise MoveError(f"{path} is not the canon this fabulaw was surveyed from: survey it first")
    return text_lines(t.text())


def read_cast(ctx: Any, t: Value, **mods: Any) -> Value:
    """`construe t as cast with f` (stage 2): each part read for the continuity's terms, parties, reaches, things and
    quantities, one request a part."""
    cat, items = _fabulaw(mods.get("with"), "construe … as cast takes the fabulaw so far: construe t as cast with f")
    b = _Build(cat, items)
    lines = _check_text(b, t)
    path = b.path()
    model = None
    new: list[dict] = []
    for part in b.parts():
        sp = _span_of(part)
        assert sp is not None
        rng = (sp[1], sp[2])

        def read(data: dict, rng: tuple[int, int] = rng) -> list[dict]:
            got, used = [], set(b.used)
            for key, (prefix, keep) in CAST.items():
                for i, row in enumerate(_list(data, key), 1):
                    what = f"{key} entry {i}"
                    if prefix == "L:term":
                        _need(row, ("word", "sense"), what)
                        sid = f"L:term/{slug(row['word'])}"
                    else:
                        _need(row, ("name", "summary"), what)
                        sid = f"{prefix}/{slug(row.get('slug') or row['name'])}"
                    if sid in used:
                        continue                                  # said already, by an earlier part or this one
                    span, sources = _cited(row, rng, what, path)
                    stance = _stance(row, what)
                    if prefix == "L:term":
                        it = {"id": sid, "type": "term", "name": str(row["word"]),
                              "summary": f'The word "{row["word"]}" as this continuity uses it.',
                              "sense": " ".join(str(row["sense"]).split())}
                    else:
                        it = {"id": sid, "type": prefix.split(":")[1], "name": " ".join(str(row["name"]).split()),
                              "summary": _first_sentence(row["summary"])}
                        for k in keep:
                            if k in row and row[k] not in (None, "", []):
                                it[k] = row[k]
                    if prefix == "C:party" and it.get("kind") not in PARTY_KINDS:
                        raise ValueError(f"{what}: kind is one of {', '.join(PARTY_KINDS)}")
                    if prefix == "C:reach" and it.get("kind") not in REACH_KINDS:
                        raise ValueError(f"{what}: kind is one of {', '.join(REACH_KINDS)}")
                    if prefix == "C:quantity" and "starts" not in it and it.get("fixed") is not True:
                        it["starts"] = _pending(f"Where {it['name']} starts: the canon does not say.")
                    it["stance"] = stance
                    it["span"] = span
                    it["provenance"] = _prov(sources, CONFIDENCE[stance])
                    used.add(sid)
                    got.append(it)
            return got

        rows, m = _ask(ctx, CAST_SAYS, _part_inputs(b, "cast", part, lines, cast=_cast_brief(b)), read,
                       f"the cast of {part['id']}")
        model = m or model
        for it in rows:
            new.append(b.add(it))
    _settle_refs(b, new)
    return b.value(ctx, model, mode="model")


def derive_laws(ctx: Any, t: Value, **mods: Any) -> Value:
    """`derive t as law with f` (stage 3): each part read, with the cast, for its acts, procedures and their steps,
    and its laws, one request a part. A law's rank is pending until the rank stage."""
    cat, items = _fabulaw(mods.get("with"), "derive … as law reads a canon against its cast: derive t as law with f")
    b = _Build(cat, items)
    lines = _check_text(b, t)
    path = b.path()
    model = None
    new: list[dict] = []
    for part in b.parts():
        sp = _span_of(part)
        assert sp is not None
        rng = (sp[1], sp[2])

        def read(data: dict, rng: tuple[int, int] = rng) -> list[dict]:
            got: list[dict] = []
            used = set(b.used)
            for i, row in enumerate(_list(data, "acts"), 1):
                what = f"acts entry {i}"
                _need(row, ("name", "summary", "by"), what)
                sid = f"C:act/{slug(row.get('slug') or row['name'])}"
                if sid in used:
                    continue
                span, sources = _cited(row, rng, what, path)
                stance = _stance(row, what)
                it = {"id": sid, "type": "act", "name": " ".join(str(row["name"]).split()),
                      "summary": _first_sentence(row["summary"]), "stance": stance,
                      "by": row["by"] if isinstance(row["by"], list) else [row["by"]],
                      "does": " ".join(str(row.get("does") or row["summary"]).split())}
                for k in ("on", "needs"):
                    if row.get(k) not in (None, "", []):
                        it[k] = row[k] if k != "on" or isinstance(row[k], list) else [row[k]]
                it["span"], it["provenance"] = span, _prov(sources, CONFIDENCE[stance])
                used.add(sid)
                got.append(it)
            for i, row in enumerate(_list(data, "procedures"), 1):
                what = f"procedures entry {i}"
                _need(row, ("name", "summary", "steps"), what)
                pslug = slug(row.get("slug") or row["name"])
                pid = f"C:procedure/{pslug}"
                if pid in used:
                    continue
                span, sources = _cited(row, rng, what, path)
                stance = _stance(row, what)
                steps = row["steps"]
                if not isinstance(steps, list) or not steps:
                    raise ValueError(f"{what}: steps is a list of the procedure's steps, in order")
                sids: list[str] = []
                events: list[dict] = []
                for n, st in enumerate(steps, 1):
                    swhat = f"{what}, step {n}"
                    _need(st, ("name", "summary"), swhat)
                    sspan, ssources = _cited(st, rng, swhat, path)
                    eid = _fresh(f"T:event/{pslug}-{n}-{slug(st['name'], 40)}", used)
                    ev = {"id": eid, "type": "event", "name": " ".join(str(st["name"]).split()),
                          "summary": _first_sentence(st["summary"]), "of": pid, "number": n,
                          "agent": st["agent"] if st.get("agent") else _pending(
                              f"Who does step {n} of {row['name']}: the canon does not say.")}
                    if st.get("act"):
                        ev["act"] = st["act"]
                    ev["span"], ev["provenance"] = sspan, _prov(ssources, CONFIDENCE["observed"])
                    sids.append(eid)
                    events.append(ev)
                for e1, e2 in zip(events, events[1:]):
                    e1["before"] = e2["id"]
                it = {"id": pid, "type": "procedure", "name": " ".join(str(row["name"]).split()),
                      "summary": _first_sentence(row["summary"]), "stance": stance, "steps": sids}
                for k in ("of", "by", "reach", "repeats"):
                    if row.get(k) not in (None, "", []):
                        it[k] = row[k] if k != "by" or isinstance(row[k], list) else [row[k]]
                for k in ("starts", "ends"):
                    it[k] = row[k] if row.get(k) else _pending(f"When {row['name']} {k}: the canon does not say.")
                it["span"], it["provenance"] = span, _prov(sources, CONFIDENCE[stance])
                used.add(pid)
                got.append(it)
                got.extend(events)
            for i, row in enumerate(_list(data, "laws"), 1):
                what = f"laws entry {i}"
                _need(row, ("name", "says", "force"), what)
                if row["force"] not in FORCES:
                    raise ValueError(f"{what}: force is one of {', '.join(FORCES)}")
                sid = f"C:law/{slug(row.get('slug') or row['name'])}"
                if sid in used:
                    continue
                span, sources = _cited(row, rng, what, path)
                stance = _stance(row, what)
                it = {"id": sid, "type": "law", "name": " ".join(str(row["name"]).split()),
                      "summary": _first_sentence(row.get("summary") or row["says"]), "stance": stance,
                      "force": row["force"], "rank": _pending("The rank of this law: the rank stage writes it."),
                      "says": " ".join(str(row["says"]).split())}
                for k in ("binds", "reach", "of", "reads", "writes"):
                    if row.get(k) not in (None, "", []):
                        it[k] = row[k] if isinstance(row[k], list) else [row[k]]
                for k in ("when", "formula", "enforced-by"):
                    if row.get(k) not in (None, "", []):
                        it[k] = row[k]
                if row.get("fixed") is True:
                    it["fixed"] = True
                unless = row.get("unless")
                if isinstance(unless, list) and unless:
                    rows = []
                    for u in unless:
                        if not isinstance(u, dict) or not u.get("when"):
                            raise ValueError(f"{what}: each unless names its when")
                        rows.append({"when": u["when"], "then": u["then"] if u.get("then") else _pending(
                            f"What holds when {u['when']}: the canon does not say.")})
                    it["unless"] = rows
                br = row.get("breach")
                if br == "none" or (isinstance(br, dict) and br.get("then")):
                    it["breach"] = "none" if br == "none" else {"then": br["then"], **(
                        {"law": br["law"]} if br.get("law") else {})}
                elif it["force"] in DUTIES:
                    it["breach"] = _pending(f"What follows a breach of {it['name']}: the canon does not say.")
                lt = row.get("left-to")
                if isinstance(lt, dict) and lt.get("who"):
                    it["left-to"] = {"who": lt["who"], **({"how": lt["how"]} if lt.get("how") else {})}
                it["span"], it["provenance"] = span, _prov(sources, CONFIDENCE[stance])
                used.add(sid)
                got.append(it)
            return got

        rows, m = _ask(ctx, LAWS_SAYS, _part_inputs(b, "laws", part, lines, cast=_cast_brief(b),
                                                    acts=_yaml([{"id": x["id"], "name": x.get("name")}
                                                                for x in b.of("C:act")]) or "[]"),
                       read, f"the laws of {part['id']}")
        model = m or model
        for it in rows:
            new.append(b.add(it))
    _settle_refs(b, new)
    return b.value(ctx, model, mode="model")


# ---------------------------------------------------------------------------
# 4 rank
# ---------------------------------------------------------------------------

def _law_brief(it: dict) -> dict:
    out = {k: it[k] for k in ("id", "name", "force", "says", "binds", "unless") if k in it}
    sp = _span_of(it)
    if sp:
        out["lines"] = _lines_text(sp[1], sp[2])
    return out


def construe_rank(ctx: Any, t: Value, **mods: Any) -> Value:
    """`construe t as rank with f` (stage 4): the ranks, each law's rank, and the `unless` links, in one request."""
    cat, items = _fabulaw(mods.get("with"), "construe … as rank takes the fabulaw so far: construe t as rank with f")
    b = _Build(cat, items)
    lines = _check_text(b, t)
    path = b.path()
    laws = [x for x in b.of("C:law") if mc.is_pending(x.get("rank")) or not x.get("rank")]
    if not laws:
        return b.value(ctx, None)
    have = {r["id"]: r for r in b.of("C:rank")}
    inputs = _held(_strings({"fabulaw": "rank", "name": str(cat.get("name") or ""), "path": path,
                             "ranks": _yaml([{k: r[k] for k in ("id", "name", "number") if k in r}
                                             for r in have.values()]) if have else "[]",
                             "laws": _yaml([_law_brief(x) for x in laws]),
                             "parts": _yaml([{"id": p["id"], "name": p.get("name"), "lines": p["span"]["lines"]}
                                             for p in b.parts()])}), "the ranking of the laws")

    def read(data: dict) -> tuple[list[dict], dict, list]:
        ranks: list[dict] = []
        numbers = {r.get("number"): r["id"] for r in have.values()}
        used = set(b.used)
        for i, row in enumerate(_list(data, "ranks"), 1):
            what = f"ranks entry {i}"
            _need(row, ("name", "summary", "number"), what)
            if not isinstance(row["number"], int) or row["number"] < 1:
                raise ValueError(f"{what}: number is a whole number from 1, a lower number prevailing")
            if row["number"] in numbers:
                raise ValueError(f"{what}: number {row['number']} is taken by {numbers[row['number']]}: no two ranks "
                                 "share a number")
            rid = f"C:rank/{slug(row.get('slug') or row['name'])}"
            if rid in used:
                raise ValueError(f"{what}: {rid} is given twice")
            span, sources = _cited(row, (1, len(lines)), what, path)
            stance = _stance(row, what)
            it = {"id": rid, "type": "rank", "name": " ".join(str(row["name"]).split()),
                  "summary": _first_sentence(row["summary"]), "stance": stance, "number": row["number"]}
            if isinstance(row.get("breakable"), bool):
                it["breakable"] = row["breakable"]
            if row.get("says"):
                it["says"] = " ".join(str(row["says"]).split())
            it["span"], it["provenance"] = span, _prov(sources, CONFIDENCE[stance])
            numbers[row["number"]] = rid
            used.add(rid)
            ranks.append(it)
        known = {**{r["id"]: r for r in ranks}, **have}
        given = data.get("laws")
        if not isinstance(given, dict):
            raise ValueError("laws is a mapping from every law id shown to the slug of its rank")
        placed: dict[str, str] = {}
        for x in laws:
            r = given.get(x["id"])
            if r is None:
                raise ValueError(f"no rank for {x['id']}: every law shown gets one")
            rid = r if r in known else f"C:rank/{slug(r)}"
            if rid not in known:
                raise ValueError(f"{x['id']}: rank {r} is none of the ranks given")
            placed[x["id"]] = rid
        links = []
        for i, u in enumerate(_list(data, "unless"), 1):
            what = f"unless entry {i}"
            _need(u, ("law", "when", "by"), what)
            if u["law"] not in b.by_id or u["by"] not in b.by_id or not str(u["by"]).startswith("C:law/"):
                raise ValueError(f"{what}: law and by name laws of the fabulaw")
            links.append(u)
        return ranks, placed, links

    (ranks, placed, links), model = _ask(ctx, RANK_SAYS, inputs, read, "the ranking of the laws")
    for r in ranks:
        b.add(r)
    for lid, rid in placed.items():
        b.by_id[lid]["rank"] = rid
    for u in links:
        law = b.by_id[u["law"]]
        rows = law.setdefault("unless", [])
        hit = next((r for r in rows if isinstance(r, dict) and r.get("when") == u["when"]), None)
        if hit is not None:
            hit["law"] = u["by"]
            if u.get("then") and mc.is_pending(hit.get("then")):
                hit["then"] = u["then"]
        else:
            rows.append({"when": u["when"], "then": u.get("then") or _pending(
                f"What holds when {u['when']}: the canon does not say."), "law": u["by"]})
    return b.value(ctx, model)


# ---------------------------------------------------------------------------
# 5 closure: rule finds, a model words
# ---------------------------------------------------------------------------

def _kin(b: _Build, pid: str, seen: set | None = None) -> list[str]:
    seen = seen or set()
    if pid in seen:
        return []
    seen.add(pid)
    out = [pid]
    for p in b.by_id.get(pid, {}).get("is") or []:
        out += _kin(b, str(p), seen)
    return out


def residual_of(b: _Build, pid: str) -> str | None:
    for k in _kin(b, pid):
        r = b.by_id.get(k, {}).get("residual")
        if isinstance(r, str) and r in b.by_id:
            return r
    return None


def acting_parties(b: _Build) -> list[str]:
    out: list[str] = []
    for act in b.of("C:act"):
        for p in act.get("by") or []:
            if isinstance(p, str) and p in b.by_id and p not in out:
                out.append(p)
    return out


def _near(b: _Build, iid: str) -> list[str]:
    if iid.startswith("C:law/"):
        return [iid]
    out = []
    for law in b.of("C:law"):
        names = []
        for k in ("of", "binds", "reads", "writes", "reach"):
            v = law.get(k)
            names += v if isinstance(v, list) else [v]
        if iid in names:
            out.append(law["id"])
    it = b.by_id.get(iid, {})
    if iid.startswith("T:event/") and isinstance(it.get("of"), str):
        out += [x for x in _near(b, it["of"]) if x not in out]
    return out


def _parties_of(b: _Build, iid: str) -> list[str]:
    it = b.by_id.get(iid, {})
    for k in ("binds", "by", "agent"):
        v = it.get(k)
        if isinstance(v, list) and v:
            return [str(x) for x in v]
        if isinstance(v, str):
            return [v]
    if iid.startswith("T:event/") and isinstance(it.get("of"), str):
        return _parties_of(b, it["of"])
    return []


def findings(b: _Build) -> dict:
    """What the closure stage finds by rule: `residual`, the acting parties with no residual law of their own or of
    their kin; `gaps`, `[{id, item, field, pending}]` for every `{pending}` field of an item and every act no law
    names, skipping what a gap of the fabulaw already holds."""
    residual = [p for p in acting_parties(b) if residual_of(b, p) is None]
    have = {g["id"] for g in b.of("P:gap")}
    gaps: list[dict] = []
    for it in b.items:
        iid = str(it.get("id", ""))
        if iid.split("/", 1)[0] in ("P:gap", "P:conflict", "D:question", "D:session", "C:part"):
            continue
        for fpath, q in mc.walk_pending(it):
            gid = f"P:gap/{slug(iid.split('/', 1)[1], 40)}-{slug(fpath, 20)}"
            if gid not in have:
                gaps.append({"id": gid, "item": iid, "field": fpath, "pending": str(q)})
                have.add(gid)
    governed = set()
    for law in b.of("C:law"):
        governed.update(x for x in (law.get("of") or []) if isinstance(x, str))
    for act in b.of("C:act"):
        gid = f"P:gap/{slug(act['id'].split('/', 1)[1], 40)}-ungoverned"
        if act["id"] not in governed and gid not in have:
            gaps.append({"id": gid, "item": act["id"], "field": "law",
                         "pending": f"No law names the act {act.get('name')}."})
            have.add(gid)
    return {"residual": residual, "gaps": gaps}


def _residual_gap(b: _Build, pid: str) -> dict:
    p = b.by_id[pid]
    sp = _span_of(p)
    return {"id": _fresh(f"P:gap/{slug(pid.split('/', 1)[1], 40)}-residual", b.used), "type": "gap",
            "name": f"What holds for {p.get('name')} where no law speaks",
            "summary": f"Nothing in the canon says what holds for {p.get('name')} where no other law speaks.",
            "stance": "deduced", "state": "open",
            "falls-to": _pending(f"{p.get('name')} has no residual law."),
            "near": [x for x in _near(b, pid)][:12] or [],
            **({"span": p["span"]} if sp else {}),
            "provenance": _prov(list((p.get("provenance") or {}).get("sources") or []) or [pid], CONFIDENCE["deduced"])}


def construe_closure(ctx: Any, t: Value, **mods: Any) -> Value:
    """`construe t as closure with f` (stage 5): rule finds the parties that act with no residual law, every
    `{pending}` field and every act no law names; a model words each residual law, citing its lines, or says the
    canon gives none (a gap), and words each gap. Nothing it is not shown is written."""
    cat, items = _fabulaw(mods.get("with"), "construe … as closure takes the fabulaw so far: construe t as closure "
                                            "with f")
    b = _Build(cat, items)
    lines = _check_text(b, t)
    path = b.path()
    found = findings(b)
    if not found["residual"] and not found["gaps"]:
        return b.value(ctx, None)
    ranks = [r["id"] for r in b.of("C:rank")]
    shown_parts: list[dict] = []
    for pid in found["residual"]:
        for x in [pid] + [a["id"] for a in b.of("C:act") if pid in (a.get("by") or [])]:
            sp = _span_of(b.by_id[x])
            if sp:
                for part in b.parts():
                    psp = _span_of(part)
                    if psp and psp[1] <= sp[1] <= psp[2] and part not in shown_parts:
                        shown_parts.append(part)
    text = "\n".join(numbered(lines, s[1], s[2]) for s in (_span_of(p) for p in shown_parts) if s)
    inputs = _held(_strings({
        "fabulaw": "closure", "name": str(cat.get("name") or ""), "path": path,
        "residual": _yaml([{"party": p, "name": b.by_id[p].get("name"), "summary": b.by_id[p].get("summary"),
                            "laws": [x for x in _near(b, p)][:20]} for p in found["residual"]]) or "[]",
        "gaps": _yaml([{"id": g["id"], "item": g["item"], "name": b.by_id[g["item"]].get("name"),
                        "field": g["field"], "unsaid": g["pending"]} for g in found["gaps"]]) or "[]",
        "ranks": _yaml(ranks) or "[]", "text": text or None}), "the closure")

    def read(data: dict) -> tuple[list[dict], dict]:
        res: list[dict] = []
        seen: set[str] = set()
        for i, row in enumerate(_list(data, "residual"), 1):
            what = f"residual entry {i}"
            if not isinstance(row, dict) or row.get("party") not in found["residual"]:
                raise ValueError(f"{what}: party is one of the parties listed")
            if row["party"] in seen:
                raise ValueError(f"{what}: {row['party']} is answered twice")
            seen.add(row["party"])
            if row.get("none") is True:
                res.append({"party": row["party"], "none": True})
                continue
            if row.get("law"):                         # a law already read, or another entry's, holds for it too
                res.append({"party": row["party"], "law": str(row["law"])})
                continue
            _need(row, ("name", "says", "force", "rank", "lines"), what)
            if row["force"] not in FORCES:
                raise ValueError(f"{what}: force is one of {', '.join(FORCES)}")
            rid = row["rank"] if row["rank"] in ranks else f"C:rank/{slug(row['rank'])}"
            if rid not in ranks:
                raise ValueError(f"{what}: rank is one of the ranks listed")
            span, sources = _cited(row, (1, len(lines)), what, path)
            res.append({**row, "rank": rid, "span": span, "sources": sources, "stance": _stance(row, what)})
        missing = [p for p in found["residual"] if p not in seen]
        if missing:
            raise ValueError(f"no residual entry for {', '.join(missing)}: one for every party listed")
        given = {f"C:law/{slug(r.get('slug') or r['name'])}" for r in res if r.get("name")}
        for r in res:
            if "law" in r:
                lid = r["law"] if r["law"].startswith("C:law/") else f"C:law/{slug(r['law'])}"
                if lid not in given and lid not in b.by_id:
                    raise ValueError(f"residual for {r['party']}: law {r['law']} is neither a law of the fabulaw nor "
                                     "one given in this answer")
                r["law"] = lid
        words: dict[str, dict] = {}
        for i, row in enumerate(_list(data, "gaps"), 1):
            what = f"gaps entry {i}"
            _need(row, ("id", "name", "summary"), what)
            if row["id"] not in {g["id"] for g in found["gaps"]}:
                raise ValueError(f"{what}: id is one of the findings listed")
            words[row["id"]] = row
        missing = [g["id"] for g in found["gaps"] if g["id"] not in words]
        if missing:
            raise ValueError(f"no gaps entry for {', '.join(missing[:5])}: one for every finding listed")
        return res, words

    (res, words), model = _ask(ctx, CLOSURE_SAYS, inputs, read, "the closure")
    for row in [r for r in res if r.get("name")]:
        pid = row["party"]
        lid = f"C:law/{slug(row.get('slug') or row['name'])}"
        if lid in b.by_id:
            raise MoveError(f"the residual law for {pid} would be {lid}, which the fabulaw holds already: name it as "
                            "law instead")
        b.add({"id": lid, "type": "law", "name": " ".join(str(row["name"]).split()),
               "summary": _first_sentence(row["says"]), "stance": row["stance"], "force": row["force"],
               "rank": row["rank"], "says": " ".join(str(row["says"]).split()), "binds": [pid], "residual": True,
               "span": row["span"], "provenance": _prov(row["sources"], CONFIDENCE[row["stance"]])})
        br = row.get("breach")
        if br == "none" or (isinstance(br, dict) and br.get("then")):
            b.by_id[lid]["breach"] = br
        elif row["force"] in DUTIES:
            b.by_id[lid]["breach"] = _pending(f"What follows a breach of {row['name']}: the canon does not say.")
        b.by_id[pid]["residual"] = lid
    for row in res:
        pid = row["party"]
        if row.get("none"):
            b.add(_residual_gap(b, pid))
        elif row.get("law"):
            law = b.by_id[row["law"]]
            law["residual"] = True
            binds = law.get("binds") if isinstance(law.get("binds"), list) else []
            if pid not in binds:
                law["binds"] = binds + [pid]
            b.by_id[pid]["residual"] = row["law"]
    for g in found["gaps"]:
        w = words[g["id"]]
        item = b.by_id[g["item"]]
        fall = next((r for r in (residual_of(b, p) for p in _parties_of(b, g["item"])) if r), None)
        if fall is None:
            fall = next(iter(x["id"] for x in b.of("C:law") if x.get("residual") is True), None)
        sp = _span_of(item)
        b.add({"id": g["id"], "type": "gap", "name": " ".join(str(w["name"]).split()),
               "summary": _first_sentence(w["summary"]), "stance": "deduced", "state": "open",
               "falls-to": fall or _pending("No residual law holds here yet."),
               "near": _near(b, g["item"])[:12],
               **({"span": item["span"]} if sp else {}),
               "provenance": _prov(list((item.get("provenance") or {}).get("sources") or []) + [
                   f"{g['item']}#{g['field']}"], CONFIDENCE["deduced"])})
    for g in findings(b)["gaps"]:                     # a residual law written here that leaves a field pending:
        item = b.by_id[g["item"]]                     # its gap is worded by rule, from the pending sentence
        b.add({"id": g["id"], "type": "gap", "name": f"Unsaid: {item.get('name')}",
               "summary": _first_sentence(g["pending"]), "stance": "deduced", "state": "open",
               "falls-to": item["id"] if item.get("residual") is True else (
                   residual_of(b, next(iter(_parties_of(b, item["id"])), "")) or _pending(
                       "No residual law holds here yet.")),
               "near": _near(b, item["id"])[:12], **({"span": dict(item["span"])} if _span_of(item) else {}),
               "provenance": _prov(list((item.get("provenance") or {}).get("sources") or []) + [
                   f"{g['item']}#{g['field']}"], CONFIDENCE["deduced"])})
    return b.value(ctx, model)


# ---------------------------------------------------------------------------
# 6 collide: rule proposes pairs, a model judges each
# ---------------------------------------------------------------------------

def _touches(law: dict) -> set[str]:
    out: set[str] = set()
    for k in ("of", "reads", "writes"):
        out.update(x for x in (law.get(k) or []) if isinstance(x, str))
    return out


def proposed_pairs(b: _Build, most: int = COLLIDE_PAIRS) -> list[tuple[str, str]]:
    """The pairs of laws rule proposes: two laws that share something they are about, read or write, at least one a
    duty, a liberty, a power or its absence, or both writing one quantity; a pair a conflict already names is left
    out. Those writing one quantity first, then by how much they share, then in file order; at most `most`."""
    laws = b.of("C:law")
    have = {frozenset(c.get("of") or []) for c in b.of("P:conflict")}
    rows = []
    for i, x in enumerate(laws):
        for j in range(i + 1, len(laws)):
            y = laws[j]
            shared = _touches(x) & _touches(y)
            if not shared or frozenset((x["id"], y["id"])) in have:
                continue
            both_write = bool(set(x.get("writes") or []) & set(y.get("writes") or []))
            if not both_write and x.get("force") == "holds" and y.get("force") == "holds":
                continue
            rows.append((not both_write, -len(shared), i, j, x["id"], y["id"]))
    rows.sort()
    return [(r[4], r[5]) for r in rows[:most]]


def construe_collide(ctx: Any, t: Value, **mods: Any) -> Value:
    """`construe t as collide with f` (stage 6): the pairs rule proposes, judged by a model a batch at a time; a pair
    that collides becomes a conflict with what settles it, or `nothing`, which the ask stage turns into a question."""
    cat, items = _fabulaw(mods.get("with"), "construe … as collide takes the fabulaw so far: construe t as collide "
                                            "with f")
    b = _Build(cat, items)
    lines = _check_text(b, t)
    pairs = proposed_pairs(b)
    model = None
    for k in range(0, len(pairs), COLLIDE_BATCH):
        batch = pairs[k:k + COLLIDE_BATCH]
        shown = []
        for x, y in batch:
            row = {"of": [x, y], "laws": []}
            for lid in (x, y):
                law = b.by_id[lid]
                brief = {kk: law[kk] for kk in ("id", "name", "force", "rank", "says", "binds", "reach", "when",
                                               "unless") if kk in law}
                sp = _span_of(law)
                if sp:
                    brief["text"] = numbered(lines, sp[1], sp[2])
                row["laws"].append(brief)
            shown.append(row)
        inputs = _held(_strings({"fabulaw": "collide", "name": str(cat.get("name") or ""), "path": b.path(),
                                 "batch": f"{k // COLLIDE_BATCH + 1} of {(len(pairs) - 1) // COLLIDE_BATCH + 1}",
                                 "pairs": _yaml(shown)}), "the collide stage")

        def read(data: dict, batch: list = batch) -> list[dict]:
            out, seen = [], set()
            want = {frozenset(p) for p in batch}
            for i, row in enumerate(_list(data, "pairs"), 1):
                what = f"pairs entry {i}"
                of = row.get("of") if isinstance(row, dict) else None
                if not isinstance(of, list) or frozenset(of) not in want:
                    raise ValueError(f"{what}: of names one of the pairs listed")
                if frozenset(of) in seen:
                    raise ValueError(f"{what}: that pair is answered twice")
                seen.add(frozenset(of))
                if row.get("collide") not in (True, False, "yes", "no"):
                    raise ValueError(f"{what}: collide is yes or no")
                if row["collide"] in (False, "no"):
                    continue
                _need(row, ("name", "summary", "says", "settled-by"), what)
                if row["settled-by"] == "ruling":
                    raise ValueError(f"{what}: a ruling is the owner's; write settled-by: nothing and it is asked")
                if row["settled-by"] not in SETTLED_BY:
                    raise ValueError(f"{what}: settled-by is one of {', '.join(SETTLED_BY)}")
                if row["settled-by"] != "nothing" and not row.get("wins"):
                    raise ValueError(f"{what}: a settled conflict says what prevails in wins")
                out.append(row)
            missing = [list(p) for p in want if p not in seen]
            if missing:
                raise ValueError(f"no answer for the pairs {missing[:3]}: one for every pair listed")
            return out

        rows, m = _ask(ctx, COLLIDE_SAYS, inputs, read, "the collide stage")
        model = m or model
        for row in rows:
            x, y = row["of"]
            sources: list[str] = []
            for lid in (x, y):
                sources += list((b.by_id[lid].get("provenance") or {}).get("sources") or [])
            it = {"id": _fresh(f"P:conflict/{slug(row.get('slug') or row['name'])}", b.used), "type": "conflict",
                  "name": " ".join(str(row["name"]).split()), "summary": _first_sentence(row["summary"]),
                  "stance": "deduced", "of": [x, y], "says": " ".join(str(row["says"]).split())}
            if row.get("when"):
                it["when"] = row["when"]
            it["settled-by"] = row["settled-by"]
            if row.get("wins"):
                w = row["wins"]
                it["wins"] = w if w in (x, y) else " ".join(str(w).split())
            sp = _span_of(b.by_id[x])
            if sp:
                it["span"] = b.by_id[x]["span"]
            it["provenance"] = _prov(sources or [x, y], CONFIDENCE["deduced"])
            b.items.append(it)
            b.by_id[it["id"]] = it
    return b.value(ctx, model)


# ---------------------------------------------------------------------------
# 7 supply: only on `supply: defaults`, one gap at a time
# ---------------------------------------------------------------------------

def construe_supply(ctx: Any, t: Value, **mods: Any) -> Value:
    """`construe t as supply with f` (stage 7): a default law for each open gap, one request a gap, written `stance:
    assumed`, `provenance: {confidence: 0.4, state: pending}`, sourced to the gap it closes; the gap becomes
    `supplied` and names it in `closed-by`. The host runs this only when the person asks for `supply: defaults`."""
    cat, items = _fabulaw(mods.get("with"), "construe … as supply takes the fabulaw so far: construe t as supply "
                                            "with f")
    b = _Build(cat, items)
    _check_text(b, t)
    ranks = [r["id"] for r in b.of("C:rank")]
    model = None
    for gap in [g for g in b.of("P:gap") if g.get("state") == "open" and not g.get("closed-by")]:
        near = [b.by_id[x] for x in gap.get("near") or [] if x in b.by_id]
        inputs = _held(_strings({"fabulaw": "supply", "name": str(cat.get("name") or ""), "path": b.path(),
                                 "gap": _yaml({k: gap[k] for k in ("id", "name", "summary", "falls-to") if k in gap}),
                                 "near": _yaml([_law_brief(x) for x in near]) or "[]",
                                 "ranks": _yaml(ranks) or "[]", "cast": _cast_brief(b)}),
                       f"the default for {gap['id']}")

        def read(data: dict, gap: dict = gap) -> dict | None:
            if data.get("none") is True:
                return None
            law = _need(data.get("law"), ("name", "says", "force", "rank"), "law")
            if law["force"] not in FORCES:
                raise ValueError(f"law: force is one of {', '.join(FORCES)}")
            rid = law["rank"] if law["rank"] in ranks else f"C:rank/{slug(law['rank'])}"
            if rid not in ranks:
                raise ValueError("law: rank is one of the ranks listed")
            it = {"id": _fresh(f"C:law/supplied-{slug(gap['id'].split('/', 1)[1], 40)}", set(b.used)), "type": "law",
                  "name": " ".join(str(law["name"]).split()), "summary": _first_sentence(law["says"]),
                  "stance": "assumed", "force": law["force"], "rank": rid, "says": " ".join(str(law["says"]).split())}
            for k in ("binds", "reach", "of", "reads", "writes"):
                if law.get(k) not in (None, "", []):
                    raw = law[k] if isinstance(law[k], list) else [law[k]]
                    got = [b.resolve(r, REFS[("C:law", k)][0]) for r in raw]
                    if None in got:
                        raise ValueError(f"law: {k} names {raw[got.index(None)]}, which the fabulaw does not hold")
                    it[k] = got
            if law.get("formula"):
                it["formula"] = law["formula"]
            it["provenance"] = _prov([gap["id"]], 0.4, "pending")
            return it

        it, m = _ask(ctx, SUPPLY_SAYS, inputs, read, f"the default for {gap['id']}")
        model = m or model
        if it is None:
            continue
        b.add(it)
        gap["state"] = "supplied"
        gap["closed-by"] = [it["id"]]
    return b.value(ctx, model)


# ---------------------------------------------------------------------------
# 9 ask: questions, by rule
# ---------------------------------------------------------------------------

def questions(v: Value, *, at: str) -> list[dict]:
    """A D:question for every open gap and every conflict settled by nothing that no question asks yet, by rule."""
    cat, items = _fabulaw(v, "question of a fabulaw")
    b = _Build(cat, items)
    asked = {str(q.get("about", "")).split("#", 1)[0] for q in b.of("D:question")}
    raised = {"by": "rules", "from": "fabulaw/derive", "at": at}
    out = []
    for g in b.of("P:gap"):
        if g.get("state") != "open" or g.get("asked") or g["id"] in asked:
            continue
        out.append({"id": _fresh(f"D:question/{g['id'].split('/', 1)[1]}", b.used), "type": "question",
                    "about": f"{g['id']}#state", "asks": f"{_first_sentence(g.get('summary'))} What holds here?",
                    "why": "missing", "kind": "text", "to": "author", "raised": dict(raised), "state": "open"})
    for c in b.of("P:conflict"):
        if c.get("settled-by") != "nothing" or c.get("asked") or c["id"] in asked:
            continue
        names = [str(b.by_id.get(x, {}).get("name") or x) for x in c.get("of") or []]
        out.append({"id": _fresh(f"D:question/{c['id'].split('/', 1)[1]}", b.used), "type": "question",
                    "about": f"{c['id']}#settled-by", "asks": f"{_first_sentence(c.get('says'))} Which prevails?",
                    "why": "conflict", "kind": "choice", "options": names, "options-open": True, "to": "author",
                    "raised": dict(raised), "state": "open"})
    return out


def question_branch(ctx: Any, v: Any) -> Value | None:
    """`question f` of a fabulaw: its questions by rule, no model asked; None for any other volume."""
    if not is_fabulaw(v):
        return None
    qs = questions(v, at=_stamp(ctx))
    members = [Value("item", json.loads(json.dumps(q)), origin={"item": True, "id": q["id"]}) for q in qs]
    return Value("list", members, origin={"question": {"rules": len(qs), "model": 0, "asked_model": False,
                                                       "dropped": [], "skipped": 0}})


# ---------------------------------------------------------------------------
# The dispatch lines' targets
# ---------------------------------------------------------------------------

def survey_branch(ctx: Any, x: Any, mods: dict) -> Value | None:
    return survey_law(ctx, x, **mods) if mods.get("as") == "law" else None


def derive_branch(ctx: Any, x: Any, mods: dict) -> Value | None:
    return derive_laws(ctx, x, **mods) if mods.get("as") == "law" else None


def construe(ctx: Any, t: Value, **mods: Any) -> Value:
    return {"cast": read_cast, "rank": construe_rank, "closure": construe_closure, "collide": construe_collide,
            "supply": construe_supply}[mods["as"]](ctx, t, **mods)


# `question f` of a fabulaw is answered here, by rule: the dialectic's `question` looks up this name by the volume's
# flavour, so that the dialectic's module, which Comprise carries, names no fabulaw.
MOVES.add(f"question.by-rule.{FLAVOUR}", question_branch)


__all__ = ["CONSTRUE_AS", "FLAVOUR", "acting_parties", "construe", "construe_closure", "construe_collide",
           "construe_rank", "construe_supply", "derive_branch", "derive_laws", "findings", "is_fabulaw", "parts_of",
           "proposed_pairs", "question_branch", "questions", "read_cast", "residual_of", "survey_branch",
           "survey_law"]
