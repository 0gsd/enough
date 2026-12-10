"""The paradigm eval's two case files are tracked (0.9.3, tracker `eval-cases-after-0-9-2`), and the three-paradigm
metaparadigm tells the model to say a new program is a fabulac before it writes a request file.

`docs/ctx16-eval/paradigms-cases.json` (27 cases) and `v090-eval-cases-merged.json` (the same 27 and four of the
fabulam's) are what the 0.9 and 0.9.2 model runs scored against; the scripts that run them stay untracked."""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EVAL = REPO / "docs" / "ctx16-eval"


def _cases(name: str) -> dict[str, dict]:
    data = json.loads((EVAL / name).read_text(encoding="utf-8"))
    assert data["about"].strip()
    out = {c["id"]: c for c in data["cases"]}
    assert len(out) == len(data["cases"]), "a case id is used twice"
    return out


def test_both_case_files_parse_and_every_case_is_whole():
    for name in ("paradigms-cases.json", "v090-eval-cases-merged.json"):
        for cid, c in _cases(name).items():
            assert c["user"].strip() and c["active"], cid
            for key in ("expect", "avoid"):
                if c.get(key):
                    re.compile(c[key])


def test_the_merged_file_holds_the_27_unchanged():
    base, merged = _cases("paradigms-cases.json"), _cases("v090-eval-cases-merged.json")
    assert len(base) == 27 and len(merged) == 31
    assert {cid: merged[cid] for cid in base} == base


def test_tcwd_agentmd_expects_the_project_profile():
    for name in ("paradigms-cases.json", "v090-eval-cases-merged.json"):
        assert _cases(name)["tcwd-agentmd"]["expect"] == "project-profile"


def test_the_three_paradigm_text_says_a_new_program_is_a_fabulac_first():
    text = (REPO / "defaults" / "metaparadigms" / "text-planning+transcognition+workflow-design.md").read_text(
        encoding="utf-8")
    line = " ".join(text.split('- "Plan a new program":', 1)[1].split("\n- ", 1)[0].split())
    assert line == "a fabulac authored toward a codebase; say so in your first reply, before any request file."
