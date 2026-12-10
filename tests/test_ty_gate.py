"""ty's narrow gate in enough (0.9.3, tracker `enough-ty-gate`): the version ty.toml names, the one the release
preflight runs, is the one the dev group pins, and the commit hook's quick suite runs it."""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_the_two_pins_name_the_same_ty():
    toml = (REPO / "ty.toml").read_text(encoding="utf-8")
    line = re.search(r"uvx ty@(\S+) check", toml)
    assert line, "ty.toml must carry the `uvx ty@<version> check` line the preflight reads"
    dev = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["dependency-groups"]["dev"]
    assert f"ty=={line.group(1)}" in dev


def test_the_gate_is_every_rule_off_and_fifteen_on():
    rules = tomllib.loads((REPO / "ty.toml").read_text(encoding="utf-8"))["rules"]
    assert rules.pop("all") == "ignore"
    assert len(rules) == 15 and set(rules.values()) == {"error"}


def test_the_quick_suite_runs_it():
    import importlib.util
    import sys
    spec = importlib.util.spec_from_file_location("enough_precommit", REPO / "scripts" / "precommit.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod                       # a dataclass reads its module from sys.modules
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.modules.pop(spec.name, None)
    ty = next(s for s in mod.STAGES if s.name == "ty")
    assert ty.command(quick=True)[1:] == ("-m", "ty", "check")
