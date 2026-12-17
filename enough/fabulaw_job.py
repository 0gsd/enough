"""The fabulaw's staged derive as a job (0.9.4; the design `docs/v094-fabulaw-design.md`, section 7): the programs of
`defaults/thym/decompile-fabulaw.thym` run in order over one canon text, each planned, run and landed in turn.

A job takes up again after the last program that landed, while the canon's sha256 is the one its fabulaw recorded.
`supply-the-defaults` runs only when the person asks for `supply: defaults`. At each landing the host writes, by rule,
the catalog's `counts` and `closure` (`enough.fabulaw.counts_of`, `closure_of`) and each gap's and conflict's `asked`
from the questions that name them, and refuses a landing that does not pass the generic checks of a fabula/1. The
fabulaw's own checks are not a gate on a derive: a canon that leaves things unsaid gives a fabulaw that says so, and
the job's result lists what its own checks find (`findings`), so a person sees where the canon is silent.
"""
from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path
from typing import Any, Callable

from . import fabula as _fabula
from . import fabula_names as _names
from . import fabulac_job as _fj
from . import fabulam_job as _fmj
from . import fabulaw as _fw
from . import macrocosm as _mc
from . import thym_host as _host
from .fabulac_job import BuildError, Runtime
from .thym import Refusal

PROGRAM_FILE = "decompile-fabulaw.thym"
STAGES = ("survey-the-canon", "cast-the-continuity", "read-the-laws", "rank-the-laws", "close-the-laws",
          "collide-the-laws", "supply-the-defaults", "raise-the-questions")
SUPPLY_STAGE = "supply-the-defaults"
STAGE_WORDS = {"survey-the-canon": "survey", "cast-the-continuity": "cast", "read-the-laws": "laws",
               "rank-the-laws": "rank", "close-the-laws": "closure", "collide-the-laws": "collide",
               "supply-the-defaults": "supply", "raise-the-questions": "ask"}
OUTPUT = {"survey-the-canon": "f"}
SUPPLY_WORDS = ("defaults",)


def program_path() -> Path:
    return _host.SHIPPED_PROGRAMS / PROGRAM_FILE


def stages_for(supply: str | None) -> tuple[str, ...]:
    """The programs a build runs: every one, but supply-the-defaults only on `supply: defaults`."""
    return tuple(s for s in STAGES if s != SUPPLY_STAGE or supply == "defaults")


def name_of(canon: Path) -> str:
    """A fabulaw's name from its canon's file name: `2p6c.txt` -> `2p6c`."""
    from .thym.moves.law import slug
    return slug(canon.stem)


def fabulaw_path(canon: Path, name: str | None = None) -> Path:
    return canon.parent / _names.fabulaw_name(name or name_of(canon))


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def catalog_alone(canon: Path, *, name: str, bounds: str | None = None, before: dict | None = None) -> dict:
    """The fabulaw of the catalog alone, by rule: what the survey is given. `bounds` is the person's sentence saying
    what is inside the continuity; left out, the one there before is kept, else it is pending."""
    before = before or {}
    cont = dict(before.get("continuity") or {}) if isinstance(before.get("continuity"), dict) else {}
    if bounds:
        cont["bounds"] = bounds
    cont.setdefault("bounds", {"pending": "What is inside this continuity, in one sentence?"})
    src = before.get("source") if isinstance(before.get("source"), dict) else {}
    texts = [t for t in src.get("texts") or [] if isinstance(t, dict) and t.get("path") == canon.name]
    return {"oes": "fabula/1", "flavour": "fabulaw", "id": f"fabula/{name}", "name": before.get("name") or name,
            "continuity": cont, "source": {"kind": "canon", **({"obtained": src["obtained"]} if src.get("obtained")
                                                                else {}),
                                            "texts": texts or [{"path": canon.name}]},
            "nodes": []}


def _work(name: str, doc: dict) -> Path:
    text = _mc.dump(doc)
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    folder = _host.host_root() / "fabulaw"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}-{sha}.catalog.fabulaw.cosm"
    if not path.is_file():
        _fj.write_atomic(path, text)
    return path


def _load(p: Path) -> dict:
    try:
        d = _mc.yaml_load(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def state(canon: Path, *, fab: Path, supply: str | None = None) -> dict:
    """Where the build stands, from disk alone: `{exists, moved, landed, of, next, complete, stages}`."""
    stages = stages_for(supply)
    doc = _load(fab) if fab.is_file() else {}
    texts = ((doc.get("source") or {}).get("texts") or []) if doc else []
    moved = bool(doc) and not any(isinstance(t, dict) and t.get("path") == canon.name and t.get("sha256") == _sha(canon)
                                  for t in texts)
    ran = [str(r.get("program")) for r in ((doc.get("derived") or {}).get("runs") or []) if isinstance(r, dict)]
    landed = 0
    for s in stages:
        if s not in ran:
            break
        landed += 1
    return {"exists": bool(doc), "moved": moved, "landed": 0 if moved else landed, "of": len(stages),
            "next": None if landed >= len(stages) else stages[landed], "stages": list(stages),
            "complete": bool(doc) and not moved and landed == len(stages)}


def by_rule(doc: dict) -> dict:
    """The catalog's `counts` and `closure`, and each gap's and conflict's `asked`, written by rule."""
    nodes = [n for n in doc.get("nodes") or [] if isinstance(n, dict)]
    by_id = {str(n.get("id")): n for n in nodes}
    for q in nodes:
        if str(q.get("id", "")).startswith("D:question/"):
            about = str(q.get("about") or "").split("#", 1)[0]
            target = by_id.get(about)
            if target is not None and about.startswith(("P:gap/", "P:conflict/")) and not target.get("asked"):
                target["asked"] = q["id"]
    law = _fw.Law({k: v for k, v in doc.items() if k != "nodes"}, nodes)
    out = {k: v for k, v in doc.items() if k != "nodes"}
    out["closure"] = _fw.closure_of(law)
    out["counts"] = {k: int(v) for k, v in _fw.counts_of(law).items()}
    out["nodes"] = nodes
    return out


def generic_errors(text: str, dest: Path) -> list[str]:
    """The errors of the generic checks of a fabula/1 (manifest, kinds, references, closed lists), which a landing
    must pass; the fabulaw's own checks are reported, not held (`findings`)."""
    vol = _mc.load_volume_text(text, filename=dest.name)
    if vol.refused is not None:
        return [str(vol.refused)]
    return [str(p) for p in _mc.lint(vol).errors]


def findings(fab: Path) -> dict:
    """What the fabulaw's own checks find in a derived fabulaw: `{errors: {check: n}, notes: {check: n}}`."""
    rep = _fabula.lint(fab)
    errs: dict[str, int] = {}
    notes: dict[str, int] = {}
    for p in rep.errors:
        errs[p.check] = errs.get(p.check, 0) + 1
    for p in list(getattr(rep, "notes", []) or []) + list(rep.warnings):
        notes[p.check] = notes.get(p.check, 0) + 1
    return {"errors": errs, "notes": notes}


def _land(t: Any, stage: str, dest: Path, *, last: bool) -> None:
    out = Path(t.outputs[OUTPUT.get(stage, "g")])
    text = _fj.with_run(out.read_text(encoding="utf-8"), _fj._run_entry(t, stage), filename=dest.name)
    doc = by_rule(_mc.yaml_load(text))
    if last:
        doc.setdefault("derived", {})["completeness"] = "full"
    text = _mc.dump(doc)
    errs = generic_errors(text, dest)
    if errs:
        said = "; ".join(errs[:3]) + (f" (and {len(errs) - 3} more)" if len(errs) > 3 else "")
        raise RuntimeError(_fmj._stopped(STAGE_WORDS[stage], Refusal("run", "fabula-checks", said)))
    dest.parent.mkdir(parents=True, exist_ok=True)
    _fj.write_atomic(dest, text)


def run_build(project_dir: Path, canon: Path, *, mode: str, why: str = "", route: str = "local",
              model: str | None = None, calls: int | None = None, llm_url: str | None = None,
              name: str | None = None, bounds: str | None = None, supply: str | None = None,
              restart: bool = False, runtime: Runtime | None = None, complete: Callable | None = None,
              progress: Callable[[dict], Any] | None = None, should_stop: Callable[[], bool] | None = None,
              now: dt.datetime | None = None, job_calls: int | None = None) -> dict:
    """The derive's work (blocking): the programs from where the build stands, each planned, run and landed in turn.
    Returns `{source, fabulaw, ran: [{stage, program, run, trace}], state, complete, findings, refusal?, message}`.
    `mode` is `model` or `rules`; a build by rules lands the survey and stops at the first program that asks.
    `supply` is None or `defaults`. Raises BuildError before anything runs, DeriveCancelled on a cancel (what landed
    stays) and RuntimeError when a program is refused while it runs."""
    project_dir, canon = Path(project_dir), Path(canon)
    if not canon.is_file() or canon.is_symlink():
        raise BuildError(f"no such canon text: {_fj.rel_of(project_dir, canon)}", 404)
    if supply is not None and supply not in SUPPLY_WORDS:
        raise BuildError(f"supply is {' or '.join(SUPPLY_WORDS)}, or left out")
    dest = fabulaw_path(canon, name)
    st = state(canon, fab=dest, supply=supply)
    if st["complete"] and not restart:
        raise BuildError(f"already built: {dest.name} holds every stage; pass restart to build it again", 409)
    first = 0 if (restart or not st["exists"] or st["moved"]) else st["landed"]
    stages = stages_for(supply)
    prog = program_path()
    checked = _fj._checked(prog)
    make = runtime or _fj.app_runtime(project_dir, why=why, route=route, model=model, calls=calls, complete=complete)
    tally: dict = {"calls": 0}
    ceiling = _fj.job_ceiling(calls, job_calls)
    before = _load(dest) if dest.is_file() else {}
    nm = name or name_of(canon)
    ran: list[dict] = []
    refusal: dict | None = None
    for i in range(first, len(stages)):
        stage = stages[i]
        if stage == "survey-the-canon":
            h = _work(nm, catalog_alone(canon, name=nm, bounds=bounds, before=before))
            rows = [_fmj._row("t", "text", canon), _fmj._row("h", "fabula", h)]
        elif stage == "raise-the-questions":
            rows = [_fmj._row("f", "fabula", dest)]
        else:
            rows = [_fmj._row("t", "text", canon), _fmj._row("f", "fabula", dest)]
        t, refusal = _fmj._run_stage(project_dir, prog, checked, stage, rows, words=STAGE_WORDS, i=i,
                                     total=len(stages), mode=mode, why=why, route=route, model=model, calls=calls,
                                     llm_url=llm_url, scaffolds=mode != "model", make=make, tally=tally,
                                     ceiling=ceiling, progress=progress, should_stop=should_stop, now=now)
        if refusal is not None:
            break
        _land(t, stage, dest, last=i == len(stages) - 1)
        ran.append({"stage": STAGE_WORDS[stage], "program": stage, "run": t.run_id, "trace": str(t.path)})
    final = state(canon, fab=dest, supply=supply)
    said_ran = ", ".join(r["stage"] for r in ran) or "nothing"
    note = f"; {refusal['program']} waits: {refusal['message']}" if refusal is not None else ""
    out = {"source": canon.name, "fabulaw": dest.name, "ran": ran, "state": final, "complete": final["complete"],
           "calls": {"made": tally.get("calls", 0), "at_most": ceiling},
           "findings": findings(dest) if dest.is_file() else {"errors": {}, "notes": {}},
           "message": (f"{dest.name}: every stage landed" if final["complete"] else
                       f"{dest.name}: {said_ran} landed{note}")}
    if refusal is not None:
        out["refusal"] = refusal
    return out


def main(argv: list[str] | None = None) -> int:
    """`python -m enough.fabulaw_job <canon> [--rules] [--supply defaults] [--bounds …] [--name …] [--restart]`: the
    derive from the command line, in the project folder that holds the canon. With `--rules` the survey lands and the
    build stops before the first stage that asks a model."""
    import argparse
    import json
    ap = argparse.ArgumentParser(prog="python -m enough.fabulaw_job", description="The fabulaw of one canon text, "
                                 "derived in stages (decompile-fabulaw.thym).")
    ap.add_argument("canon")
    ap.add_argument("--rules", action="store_true", help="the survey only, by rule; no model is asked")
    ap.add_argument("--supply", choices=list(SUPPLY_WORDS), help="supply a default for every open gap, marked")
    ap.add_argument("--bounds", help="one sentence saying what is inside the continuity")
    ap.add_argument("--name")
    ap.add_argument("--restart", action="store_true")
    ap.add_argument("--why", default="", help="why a model is asked, as a run records it")
    a = ap.parse_args(argv)
    canon = Path(a.canon).resolve()
    try:
        out = run_build(canon.parent, canon, mode="rules" if a.rules else "model", why=a.why, name=a.name,
                        bounds=a.bounds, supply=a.supply, restart=a.restart)
    except (BuildError, RuntimeError) as e:
        print(str(e))
        return 1
    print(out["message"])
    print(json.dumps({"ran": [r["stage"] for r in out["ran"]], "findings": out["findings"]}, indent=2))
    return 0


__all__ = ["OUTPUT", "PROGRAM_FILE", "STAGES", "STAGE_WORDS", "SUPPLY_STAGE", "by_rule", "catalog_alone",
           "fabulaw_path", "findings", "name_of", "generic_errors", "main", "program_path", "run_build", "stages_for", "state"]


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
