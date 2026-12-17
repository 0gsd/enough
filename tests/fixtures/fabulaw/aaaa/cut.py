"""Rebuild `aaaa-protocol.fabulaw.cosm`, the cut of the AAAA.you trial fabulaw that the tests read (0.9.4, lane LWb).

The trial file (`aaaa.fabulaw.cosm`, 589 items, written by hand to draft 1 of the fabulaw's design and ruled on by its
owner in one session) is cut to the items whose span lies in PROTOCOL_1.txt, then closed: every item one of them names,
every law that writes a quantity the cut holds, and every case whose laws the cut holds, until nothing more is added.
The catalog's `counts` and `closure` are written again by rule, and the atem's pull, which counts the whole file's
laws, says the cut's. Nothing else of an item is changed. The owner has said the AAAA.you files may be published.

    python tests/fixtures/fabulaw/aaaa/cut.py [path to aaaa.fabulaw.cosm]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
TRIAL = Path("/Users/m3u/METMcloud/aaaa/aaaa.fabulaw.cosm")
OUT = HERE / "aaaa-protocol.fabulaw.cosm"
TEXT = "PROTOCOL_1.txt"
ID = re.compile(r"\b[A-Z]:[a-z][a-z0-9-]*/[A-Za-z0-9._@-]+")
HEADER = """# A cut of the AAAA.you trial fabulaw (0.9.4 fixture, lane LWb): the items read from PROTOCOL_1.txt and every item
# they name, every law that writes a quantity the cut holds and every case whose laws it holds. Made by cut.py beside
# this file from the trial's aaaa.fabulaw.cosm; counts and closure written again by rule. Formulas are the trial's,
# before lane W7 rewrites them into the grammar, so formula-names finds them.
"""


def main(trial: Path) -> None:
    sys.path.insert(0, str(HERE.parents[3]))
    from enough import fabulaw as fw
    from enough import macrocosm as mc
    doc = yaml.safe_load(trial.read_text(encoding="utf-8"))
    nodes = doc["nodes"]
    by = {n["id"]: n for n in nodes}

    def refs(x) -> set[str]:
        out: set[str] = set()

        def walk(v) -> None:
            if isinstance(v, str):
                out.update(m.split("#")[0] for m in ID.findall(v) if m.split("#")[0] in by)
            elif isinstance(v, dict):
                for y in v.values():
                    walk(y)
            elif isinstance(v, list):
                for y in v:
                    walk(y)
        walk(x)
        return out

    keep = {n["id"] for n in nodes if isinstance(n.get("span"), dict) and n["span"].get("file") == TEXT}
    while True:
        more = set()
        for i in keep:
            more |= refs(by[i])
        for n in nodes:
            if n["type"] == "law" and set(n.get("writes") or []) & keep:
                more.add(n["id"])
            if n["type"] == "case" and n.get("bears") and set(n["bears"]) <= keep:
                more.add(n["id"])
        if more <= keep:
            break
        keep |= more
    cut = {k: v for k, v in doc.items() if k != "nodes"}
    cut["nodes"] = [n for n in nodes if n["id"] in keep]
    law = fw.Law(cut, cut["nodes"])
    cut["closure"] = fw.closure_of(law)
    cut["counts"] = fw.counts_of(law)
    c = cut["counts"]
    cut["atem"] = {**cut["atem"], "pull": (f"Of the {c['laws']} laws in this cut, {c['ruled']} were given by the "
                                           f"owner's rulings and {c['supplied']} are supplied; {c['open-gaps']} gaps "
                                           f"stand open and {c['open-conflicts']} conflicts are unsettled.")}
    OUT.write_text(HEADER + mc.dump(cut), encoding="utf-8")
    print(f"{OUT.name}: {len(cut['nodes'])} items of {len(nodes)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else TRIAL)
