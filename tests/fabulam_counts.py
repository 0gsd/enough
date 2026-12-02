"""A stand-in for `enough.fabulam.counts_of`, for the tests of a tree where it has not landed yet (0.9.2, lane FM
beside lane FS). It is a test helper and nothing shipped imports it: `enough/fabulam_job.py` imports the real one,
guarded, and writes no `counts` without it. `tests/conftest.py` puts this in its place only while the real one is
absent, so the day `enough/fabulam.py` holds `counts_of` this file does nothing and may be deleted.

What it assumes of the real function (the 0.9.2 design's 2.3 and 5.1): `counts_of(catalog, items) -> dict`, the ten
keys of `COUNT_KEYS` in their order, every one a whole number; for a file from its items and the catalog's `audit`;
for a head (a catalog that holds `parts`, or whose source is a folder) from its components' `counts`, with `files`
its components and `read` those whose `completeness` is `full`.
"""
from __future__ import annotations

COUNT_KEYS = ("files", "read", "declarations", "reached", "spine", "comments", "agrees", "claim", "nothing",
              "contradicted")
DECLARED = ("statement", "definition", "lemma")


def _kind(it: dict) -> str:
    return str(it.get("type") or str(it.get("id", "")).split("/", 1)[0].split(":", 1)[-1])


def _pending(v) -> bool:
    return isinstance(v, dict) and set(v) == {"pending"}


def counts_of(catalog: dict, items: list[dict]) -> dict:
    src = catalog.get("source") if isinstance(catalog.get("source"), dict) else {}
    if isinstance(catalog.get("parts"), list) or src.get("kind") == "folder":
        comps = [it for it in items if _kind(it) == "component"]
        out = {"files": len(comps), "read": sum(1 for c in comps if c.get("completeness") == "full")}
        for k in COUNT_KEYS[2:]:
            out[k] = sum(int((c.get("counts") or {}).get(k) or 0) for c in comps)
        return out
    own = [it for it in items if _kind(it) in DECLARED and it.get("told-in") is None]
    reached = [it for it in own if it.get("reached") == "yes"]
    rows = [r for r in catalog.get("audit") or [] if isinstance(r, dict)]
    claims = {it.get("id"): it for it in items if _kind(it) == "claim"}
    return {"files": 1,
            "read": 1 if reached and not any(_pending(it.get("says")) for it in reached) else 0,
            "declarations": len(own), "reached": len(reached),
            "spine": sum(1 for it in own if _kind(it) == "lemma" and it.get("role") == "spine"),
            "comments": len(rows),
            "agrees": sum(1 for r in rows if r.get("verdict") == "agrees"),
            "claim": sum(1 for r in rows if r.get("verdict") == "claim"),
            "nothing": sum(1 for r in rows if r.get("verdict") == "nothing"),
            "contradicted": sum(1 for r in rows if (claims.get(r.get("claim")) or {}).get("checked")
                                == "contradicted")}
