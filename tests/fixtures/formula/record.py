"""Record the formula strings the grammar's tests read (tests/test_formula.py), from the trial files.

    python tests/fixtures/formula/record.py FABULAW.cosm... STP.cosm

Copies strings only, each with its item's id: every `formula` of a fabulaw's items (a law's arithmetic, or the id of
the law that gives it), and every `sets`, `formula` and `test` of a Solution To Problem with its quantities' symbols
and the figures it read. Needs PyYAML; the source files are read and never written. Run it again by hand when a trial
file is reworded, and update the parsing set the tests expect.
"""
import json
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent


def fabulaw(path: Path) -> dict:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    items = [{"id": n["id"], "formula": n["formula"]} for n in doc["nodes"] if "formula" in n]
    return {"source": path.name, "id": doc["id"], "items": items}


def stp(path: Path) -> dict:
    hand = path.read_text(encoding="utf-8").split("# ---- R ·")[0]
    doc = yaml.safe_load(hand)
    out = []
    for it in doc["items"]:
        row = {k: it[k] for k in ("id", "type", "symbol", "sets", "formula", "test") if k in it}
        if "read" in it:
            row["value"] = it["read"]["value"]
        if len(row) > 2 or it["type"] == "quantity":
            out.append(row)
    return {"source": path.name, "id": doc["id"], "items": out}


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        p = Path(arg)
        rec = stp(p) if p.name.endswith(".stp.cosm") else fabulaw(p)
        name = p.name.replace(".cosm", ".formulas.json")
        (HERE / name).write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{name}: {len(rec['items'])} items")
