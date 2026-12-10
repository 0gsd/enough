"""Gate 2 on judged verdicts (0.9.3, lane X): what prepares the owner's sitting and gathers what it hands back.

- `tc.spike_from_verdict(..., cases_doc=)` and `tc.judged_ids`: a spike's cases are cases the judge ran.
- The maker's TOLD stage (`tests/make_tally_transconception.py`, `told`): the Go and Rust verdicts folded into their
  cshorts' evidence and each spike read from them, tried here on verdicts written by the test (never judged).
- The two cshorts in `outside/go-apart/` and `outside/rust-apart/`: read as text only, never built or run here.
- `tools/transconception/sitting.sh`: its refusals and its `setup` and `collect`, with toolchains that are not there,
  so nothing third-party and no cshort is run.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from enough import macrocosm as mc
from enough import transconception as tc

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tests"))
import make_tally_transconception as MK  # noqa: E402

FIX = MK.DEST
OUTSIDE = FIX / "outside"
INPUTS = FIX / "inputs"
SITTING = REPO / "tools" / "transconception" / "sitting.sh"
CASES_DOC = json.loads((OUTSIDE / MK.ROUNDTRIP / "cases.json").read_text(encoding="utf-8"))
darwin_only = pytest.mark.skipif(sys.platform != "darwin" or not Path("/usr/bin/sandbox-exec").exists(),
                                 reason="the sitting runs on macOS, with sandbox-exec")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _verdict(label: str, lang: str, findings: list[dict], *, passes: bool) -> dict:
    """A verdict in the judge's shape, written by the test: it stands for nothing judged."""
    return {"cshort": label, "against": "original", "target": lang,
            "recorded_digest": _sha(OUTSIDE / "recording" / "recorded.json"), "run_digest": "0" * 64,
            "rulings_digest": _sha(OUTSIDE / MK.ROUNDTRIP / "cases.json"),
            "steps": {"kept": 185, "agree": 185 if passes else 184}, "share": 1.0 if passes else 0.9946,
            "passes_95": True, "unruled": sum(f["kind"] == "UNRULED difference" for f in findings), "passes": passes,
            "findings": findings, "source": {"tree": "0f26fb8759b9780f4131d6f6fbc541089d441051baaf1d88fa52023b30cadaea"}}


B2_DIFF = {"case": "B2", "step": 0, "kind": "UNRULED difference", "argv": {"argv": ["frobnicate"], "stdin": None},
           "original": {"exit": 2, "out": "", "err": "x"}, "cshort": {"exit": 2, "out": "", "err": "y"}}
D1_DIFF = {**B2_DIFF, "case": "D1"}
B7_RULED = {"case": "B7", "step": 0, "kind": "ruled difference", "ruling": {"is": "free", "steps": [0, 1, 2, 3]}}


# ---------------------------------------------------------------------------
# a spike's cases are cases the judge ran
# ---------------------------------------------------------------------------

def test_a_spikes_cases_are_found_by_their_items_in_the_cases_file():
    named, unjudged = tc.judged_ids(["P:case/trial-a1", "P:case/trial-b11", "P:case/cli-json-and-error"], CASES_DOC)
    assert named == {"P:case/trial-a1": ["A1"], "P:case/trial-b11": ["B11"], "P:case/cli-json-and-error": []}
    assert unjudged == ["P:case/cli-json-and-error"]


def test_the_weighings_spike_aims_at_a_case_no_recording_holds():
    """The finding behind the re-aiming: tally's weighing aimed its spike at a case of the decompiled fabulac that the
    judge never runs, so, read without the cases file, any verdict at all set it at level 3."""
    t = next(n for n in mc.yaml_load((INPUTS / MK.JUDGED).read_text(encoding="utf-8"))["nodes"]
             if n["id"] == "N:target/go")
    assert tc.spike_cases(t["spike"]) == ["P:case/cli-json-and-error"]
    failing = _verdict("go-apart", "go", [B2_DIFF, D1_DIFF], passes=False)
    assert tc.spike_from_verdict(t["spike"], failing)["level"] == 3          # the old reading: nothing counted
    with pytest.raises(tc.CasesError, match="no case the judge ran"):
        tc.spike_from_verdict(t["spike"], failing, cases_doc=CASES_DOC)


def test_only_the_spikes_own_recorded_cases_count():
    spike = {"use": "the option reader", "cases": list(MK.SPIKE_RECORDED)}
    got = tc.spike_from_verdict(spike, _verdict("go-apart", "go", [B2_DIFF], passes=False), cases_doc=CASES_DOC)
    assert got["level"] == 1 and got["evidence"]["differ"] == {"ruled": 0, "unruled": 1}
    assert got["evidence"]["first"] == "B2 step 0: UNRULED difference"
    # a difference in a case the spike does not aim at, and B7's ruled one, leave it at level 3
    got = tc.spike_from_verdict(spike, _verdict("go-apart", "go", [D1_DIFF, B7_RULED], passes=False),
                                cases_doc=CASES_DOC)
    assert got["level"] == 3 and got["evidence"]["differ"] == {"ruled": 0, "unruled": 0}
    assert all(tc.judged_ids([c], CASES_DOC)[0][c] for c in MK.SPIKE_RECORDED)
    assert "P:case/trial-b7" not in MK.SPIKE_RECORDED


# ---------------------------------------------------------------------------
# TOLD: the sitting's verdicts gathered (on verdicts the test writes)
# ---------------------------------------------------------------------------

def _dest(tmp_path: Path) -> Path:
    """What TOLD reads, copied: JUDGED and tally's source in inputs/, and outside/ whole."""
    dest = tmp_path / "tally"
    (dest / "inputs").mkdir(parents=True)
    shutil.copyfile(INPUTS / MK.JUDGED, dest / "inputs" / MK.JUDGED)
    shutil.copytree(INPUTS / "tally", dest / "inputs" / "tally")
    shutil.copytree(OUTSIDE, dest / "outside")
    return dest


def _hand_back(dest: Path, label: str, verdict: dict, stamp: str = "2026-12-11-0930") -> None:
    (dest / "outside" / label).mkdir(exist_ok=True)
    (dest / "outside" / label / "verdict.json").write_text(json.dumps(verdict, indent=1) + "\n", encoding="utf-8")
    (dest / "outside" / "gate2-environment.txt").write_text(f"sitting {stamp}\npython: x\n", encoding="utf-8")


def test_nothing_handed_back_makes_no_stage(tmp_path):
    dest = _dest(tmp_path)
    for lab in MK.TOLD_LABELS.values():
        (dest / "outside" / lab / "verdict.json").unlink(missing_ok=True)
    assert MK.told(mc.yaml_load((dest / "inputs" / MK.JUDGED).read_text(encoding="utf-8")), dest / "outside") \
        == (None, [])
    MK._told(dest)
    assert not (dest / "inputs" / MK.TOLD).exists()
    assert MK.recorded_files(dest)[-1].name == MK.JUDGED


def test_told_gathers_each_verdict_and_reads_each_spike_from_it(tmp_path):
    dest = _dest(tmp_path)
    _hand_back(dest, "go-apart", _verdict("go-apart", "go", [B7_RULED], passes=True))
    _hand_back(dest, "rust-apart", _verdict("rust-apart", "rust", [B2_DIFF], passes=False))
    MK._told(dest)
    told = dest / "inputs" / MK.TOLD
    data = mc.yaml_load(told.read_text(encoding="utf-8"))
    shorts = {e["path"]: e for e in data["shorts"]}
    go, rust = shorts["../outside/go-apart/"], shorts["../outside/rust-apart/"]
    assert (go["target"], go["entailed"], go["evidence"]["level"]) == ("N:target/go", "apart", 3)
    assert (rust["target"], rust["evidence"]["level"]) == ("N:target/rust", 1)
    assert go["evidence"]["by"] == MK.SITTING_BY and go["evidence"]["at"] == "2026-12-11T09:30"
    assert go["evidence"]["where"]["digest"] == _sha(dest / "outside" / "go-apart" / "verdict.json")
    nodes = {n["id"]: n for n in data["nodes"]}
    for lang, level in (("go", 3), ("rust", 1)):
        t = nodes[f"N:target/{lang}"]
        assert t["spike"]["cases"] == MK.SPIKE_RECORDED and t["spike"]["level"] == level
        assert t["spike"]["evidence"]["where"]["file"] == f"../outside/{lang}-apart/verdict.json"
        assert "simulated" not in json.dumps(t["spike"])
        [fix] = t["provenance"]["fixed"]
        assert fix["was"] == ["P:case/cli-json-and-error"] and fix["now"] == MK.SPIKE_RECORDED
    src = dest / "inputs" / "tally"
    g_go = tc.ready_to_entail(told, "go", source=src)
    g_rust = tc.ready_to_entail(told, "rust", source=src)
    assert g_go["holds"] is True and g_go["says"] == "ready to entail in go"
    assert g_rust["holds"] is False and g_rust["do-not-hold"] == ["target-confirmed"]
    assert any("has not reached level 2" in e for e in g_rust["checks"]["target-confirmed"]["errors"])
    assert tc.ready_to_keep(told, source=src)["says"] == "ready to keep"
    assert MK.recorded_files(dest)[-1] == told


def test_a_verdict_judged_against_another_cases_file_or_label_is_refused(tmp_path):
    dest = _dest(tmp_path)
    data = mc.yaml_load((dest / "inputs" / MK.JUDGED).read_text(encoding="utf-8"))
    _hand_back(dest, "go-apart", {**_verdict("go-apart", "go", [], passes=True), "rulings_digest": "f" * 64})
    with pytest.raises(RuntimeError, match="judge it again"):
        MK.told(copy.deepcopy(data), dest / "outside")
    _hand_back(dest, "go-apart", _verdict("go-spike", "go", [], passes=True))
    with pytest.raises(RuntimeError, match="not go-apart for go"):
        MK.told(copy.deepcopy(data), dest / "outside")
    _hand_back(dest, "go-apart", _verdict("go-apart", "go", [], passes=True), stamp="yesterday")
    with pytest.raises(RuntimeError, match="stamp"):
        MK.told(copy.deepcopy(data), dest / "outside")


# ---------------------------------------------------------------------------
# the two cshorts, read as text
# ---------------------------------------------------------------------------

CSHORTS = (("go-apart", "N:target/go", ("go.mod",), ".go"), ("rust-apart", "N:target/rust", ("Cargo.toml",), ".rs"))


@pytest.mark.parametrize("label, target, manifests, suffix", CSHORTS, ids=[c[0] for c in CSHORTS])
def test_each_cshort_maps_every_kept_interface_and_takes_the_standard_library_only(label, target, manifests, suffix):
    d = OUTSIDE / label
    assert all((d / m).is_file() for m in manifests) and (d / "CSHORT.md").is_file() and (d / "NOTES.md").is_file()
    code = sorted(p for p in d.rglob(f"*{suffix}"))
    assert code, label
    nodes = mc.yaml_load((INPUTS / MK.JUDGED).read_text(encoding="utf-8"))["nodes"]

    def file_text(rel: str) -> str | None:
        f = (d / rel).resolve()
        return f.read_text(encoding="utf-8") if f.is_file() and d.resolve() in f.parents else None
    assert tc.surface_problems(nodes, target, (d / "CSHORT.md").read_text(encoding="utf-8"), file_text=file_text) \
        == []
    if suffix == ".go":
        mod = (d / "go.mod").read_text(encoding="utf-8")
        assert "require" not in mod and not (d / "go.sum").exists()
        for p in code:
            for line in p.read_text(encoding="utf-8").splitlines():
                s = line.strip()
                if s.startswith('"') and s.endswith('"') or s.startswith("import \""):
                    pkg = s.split('"')[1]
                    assert "." not in pkg.split("/")[0], (p.name, pkg)      # no module from a host: std only
    else:
        toml = (d / "Cargo.toml").read_text(encoding="utf-8")
        deps = toml.split("[dependencies]", 1)[1] if "[dependencies]" in toml else ""
        assert not [ln for ln in deps.splitlines() if ln.strip() and not ln.startswith("[")], deps
        assert all("extern crate" not in p.read_text(encoding="utf-8") for p in code)
    # written apart: no run of the source's text of the manifest's length is carried
    source = tc.source_text(INPUTS / "tally")
    for p in code:
        assert tc.longest_carried(p.read_text(encoding="utf-8"), source, 200) == 0, p.name


def test_the_cshorts_are_not_yet_judged_and_say_so():
    for label, *_ in CSHORTS:
        d = OUTSIDE / label
        head = (d / "CSHORT.md").read_text(encoding="utf-8").splitlines()[0]
        assert "never built or run by its writer" in head, label
        assert not (d / "verdict.json").exists() or (OUTSIDE / "gate2-environment.txt").is_file()


# ---------------------------------------------------------------------------
# sitting.sh: refusals, setup and collect, running no toolchain and no cshort
# ---------------------------------------------------------------------------

def _home() -> str:
    """The suite's HOME may name a folder that does not exist; the script needs one that does."""
    h = os.environ.get("HOME", "")
    return h if h and os.path.isdir(h) else tempfile.gettempdir()


def _sit(scratch: Path | str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    e = {"PATH": "/usr/bin:/bin", "HOME": _home(), "SIT_PYTHON": sys.executable,
         "SIT_GO": "/nonexistent/go", "SIT_RUST_BIN": "/nonexistent/rust/bin", **(env or {})}
    return subprocess.run(["/bin/bash", str(SITTING), str(scratch), *args], capture_output=True, text=True, env=e,
                          timeout=60)


def test_the_script_parses():
    assert subprocess.run(["/bin/bash", "-n", str(SITTING)], capture_output=True).returncode == 0


@darwin_only
def test_the_script_refuses_a_scratch_it_should_not_write(tmp_path):
    assert "absolute path" in _sit("relative/x", "check").stderr
    assert "does not exist" in _sit(tmp_path / "nope", "check").stderr
    home = tmp_path / "home"
    home.mkdir()
    assert "home folder" in _sit(home, "check", env={"HOME": str(home)}).stderr
    full = tmp_path / "full"
    full.mkdir()
    (full / "something").write_text("x")
    r = _sit(full, "setup")
    assert r.returncode == 2 and "not empty and was not made by sitting.sh setup" in r.stderr
    r = _sit(REPO / "tests", "check")
    assert r.returncode == 2 and "may not be, or lie inside" in r.stderr


@darwin_only
def test_setup_copies_the_kit_and_the_cshorts_and_runs_nothing(tmp_path):
    s = tmp_path / "scratch"
    s.mkdir()
    r = _sit(s, "setup")
    assert r.returncode == 0, r.stderr
    assert (s / ".sitting-scratch").is_file()
    assert _sha(s / "kit" / "recorded.json") == _sha(OUTSIDE / "recording" / "recorded.json")
    assert _sha(s / "kit" / "cases.json") == _sha(OUTSIDE / MK.ROUNDTRIP / "cases.json")
    assert (s / "kit" / "harness.py").read_bytes() == (REPO / "tools" / "transconception" / "harness.py").read_bytes()
    assert (s / "cshort" / "go-apart" / "go.mod").is_file() and (s / "cshort" / "rust-apart" / "Cargo.toml").is_file()
    assert not (s / "cshort" / "go-apart" / "NOTES.md").exists() and not (s / "cshort" / "go-apart" / "CSHORT.md").exists()
    env = (s / "out" / "environment.txt").read_text(encoding="utf-8")
    assert env.startswith("sitting ") and "go: not found" in env and "cargo: not found" in env
    assert not list((s / "bin").iterdir()) and not list((s / "build").iterdir())
    # build and judge refuse what they cannot do, before running anything
    assert "LABEL is go-apart or rust-apart" in _sit(s, "build", "python").stderr
    assert "build it first" in _sit(s, "judge", "go-apart").stderr
    assert "go is not installed" in _sit(s, "build", "go-apart").stderr
    assert "cargo not found" in _sit(s, "build", "rust-apart").stderr
    # collect copies data only, into a new folder, shaped as outside/ takes it
    dest = tmp_path / "back"
    r = _sit(s, "collect", str(dest))
    assert r.returncode == 0, r.stderr
    assert (dest / "gate2-environment.txt").read_text(encoding="utf-8") == env
    assert MK.sitting_at(dest).startswith("20")
    assert "exists already" in _sit(s, "collect", str(dest)).stderr
