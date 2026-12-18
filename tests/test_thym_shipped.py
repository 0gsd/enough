"""Every `thym 1` program the round ships, and every `thym 1` block of the specification, compiles against the real
declared moves (design 5, ruling 14; THYM 4.8, 7.5, 8.1, 8.3, 20 to 22).

The text is the synced copy, docs/THYM.md (scripts/sync_specs.py); the draft copy earlier lanes kept under
tests/fixtures/thym/draft-0.6/ is gone. The declarations are the manifests' own (`declarations.load()`), held here to
the text's table of the moves `thym 1` adds or extends (6.3). The shipped programs are defaults/thym/'s, each a block
of the text byte for byte. Nothing here runs a program.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from enough.thym import Refusal
from enough.thym import check as ck
from enough.thym import declarations as dc
from enough.thym import enumerate as en
from enough.thym import parse as ps
from enough.thym import plan as pl

REPO = Path(__file__).resolve().parents[1]
TEXT = REPO / "docs" / "THYM.md"
SHIPPED = REPO / "defaults" / "thym"
#: The programs the round ships (design 5), and 0.7's verse files: decompile-verse, the fabulap's five programs (Thym
#: 20.9), and decompile-verse-quick, the one-call fabulap it replaced as the full build (20.5); defaults/thym/ also
#: holds the three thym 0 programs of 0.5.0.
ROUND = ("compile-python", "decompile-prose", "decompile-python", "decompile-verse", "decompile-verse-quick", "settle",
         "tighten",
         # 0.9, Thym 20.13: the fabulam's six programs, a head's two, and its pshorts
         "decompile-lean", "decompile-lean-archive", "entail-pshort",
         # 0.9.3, Thym 20.6 and 20.7: a web app's six programs
         "decompile-html", "decompile-javascript", "decompile-css", "compile-html", "compile-javascript",
         "compile-css",
         # 0.9.4, Thym 20.14: the fabulaw's staged derive
         "decompile-fabulaw")


def scratch_decls() -> dc.Declarations:
    """The real declarations (the name is kept from the days the round's moves were declared here in scratch)."""
    return dc.load()


def _table_rows() -> list[tuple[str, ...]]:
    text = TEXT.read_text(encoding="utf-8")
    part = text[text.index("The moves `thym 1` adds or extends."):text.index("`propose` is Ascribe's:")]
    return [m.groups() for m in re.finditer(r"^\| `([a-z-]+)` \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|$", part, re.M)]


def test_the_real_declarations_are_the_texts_table_of_thym_1_moves():
    """Each row of 6.3's second table is a real declaration's `thym 1` view: its contract (where the row names one
    list), whether it asks, its scaffold; the three rows that choose by the call are held to their `-when` rules."""
    from enough.thym.contracts import BEHIND_MOVES
    d = dc.load()
    rows = _table_rows()
    assert len(rows) == 29                                 # scan and construe since 0.7 (THYM 20.9); 0.8's seven (20.10-20.12)
    # a row no declaration builds yet (contracts.BEHIND_MOVES) stays undeclared until it is built
    assert not set(BEHIND_MOVES) & set(d), "a move now declared: take it out of contracts.BEHIND_MOVES"
    rows = [r for r in rows if r[0] not in BEHIND_MOVES]
    for name, _sig, asks, contract, scaffold in rows:
        v = d[name].view(1)
        assert v is not None, name
        # "with a brief, yes; else no" (author): the declaration asks, and a call with no brief is planned as asking
        assert v.asks is (asks.startswith("yes") or asks.startswith("with ") and ", yes;" in asks), name
        if "·" not in contract and "as above" not in contract:
            # the contract is the list before any ", with …" (construe's row says which checks it reads for verse)
            assert list(v.contract) == re.findall(r"`([a-z-]+)`", contract.split(", with ")[0]), name
        if "·" not in scaffold:
            want = re.findall(r"`([a-z-]+)`", scaffold)
            assert ([v.scaffold] if v.scaffold else []) == want, name
    derive, tell = d["derive"].view(1), d["entail"].view(1)
    assert dc.chosen(derive, as_word="code")["contract"] == ("code-span", "outline-cited", "coverage",
                                                             "terms-grounded", "stance-closed", "fabula-checks",
                                                             "provenance")
    assert dc.chosen(derive, first_type="folder")["contract"] == ("fold-grounded", "atem-shape", "licence-recorded",
                                                                  "fabula-checks", "provenance")
    # cases-entailed joins `as code` (Thym 6.3's row on v080-texts, 0.8: of a cshort it holds with nothing to check)
    assert dc.chosen(tell, as_word="code")["contract"] == ("parses", "interfaces-present", "files-present", "footer",
                                                           "cases-entailed", "provenance")
    assert dc.chosen(tell, as_word="manual")["contract"] == ("coverage", "no-invention", "quotes-held", "uses-told",
                                                             "footer", "provenance")
    assert dc.chosen(tell, as_word="code")["gives"] == ("folder",)
    # a move declared ahead of the bundled text's table (contracts.AHEAD_MOVES) is no row of it until the text is synced
    from enough.thym.contracts import AHEAD_MOVES
    assert not set(AHEAD_MOVES) & {r[0] for r in rows}, "a move the text now lists: take it out of AHEAD_MOVES"
    assert {n for n in d if d[n].since >= 1} - set(AHEAD_MOVES) == {r[0] for r in rows} - {"derive", "entail", "count",
                                                                                           "words"}


def compile_with(text: str, decls: dc.Declarations, path: str | None = None):
    """Parse with the names a program of the text's version sees in `decls` (and its own move blocks), and check."""
    version = 1 if re.search(r"^\s*thym 1\s*$", text, re.M) else 0
    moves = set(decls.view(version)) | set(ps._MOVE_LINE.findall(text))
    m = ps.parse(text, path=path, moves=moves)
    return m if isinstance(m, Refusal) else ck.check(m, decls=decls)


def blocks(text: str) -> list[tuple[int, str]]:
    """Every ```thym block of a markdown text: (its line, its text)."""
    out, lines = [], text.split("\n")
    i = 0
    while i < len(lines):
        if lines[i].strip() == "```thym":
            j = i + 1
            while lines[j].strip() != "```":
                j += 1
            out.append((i + 1, "\n".join(lines[i + 1:j]) + "\n"))
            i = j
        i += 1
    return out


DRAFT_BLOCKS = [(ln, b) for ln, b in blocks(TEXT.read_text(encoding="utf-8")) if b.startswith("thym 1\n")]


def _first_name(text: str) -> str:
    mt = re.search(r"^(program|contract)\s+([a-z][a-z0-9-]*)", text, re.M)
    return mt.group(2) if mt else "?"


@pytest.mark.parametrize("line, text", DRAFT_BLOCKS, ids=[f"L{ln}-{_first_name(b)}" for ln, b in DRAFT_BLOCKS])
def test_every_thym_1_block_of_the_text_compiles(line, text):
    r = compile_with(text, scratch_decls())
    from test_thym_spec import refused_as_behind
    if refused_as_behind(text, r):                         # `run` (Thym 20.12): contracts.BEHIND_MOVES
        return
    assert not isinstance(r, Refusal), f"the block at line {line} of docs/THYM.md: {r}"


def test_folder_outline_compiles_as_the_text_now_writes_it():
    """The text's folder-outline (8.3), mended by the errata pass (a list of one type): recursion under depth and
    the collect node, as written."""
    text = next(b for _, b in DRAFT_BLOCKS if _first_name(b) == "folder-outline")
    c = compile_with(text, scratch_decls())
    assert not isinstance(c, Refusal), str(c)
    plan = pl.plan(c, [{"name": "d", "type": "folder", "path": "tool", "sha256": "1" * 64, "files": 7, "bytes": 1}])
    node = next(n for n in plan["nodes"] if n["type"] == "node")
    assert node["name"] == "tree-of d" and node["budget"] == {"attempts": 1, "output_words": 0, "depth": 12}
    assert c.module.features[0][1] == "the type folder"
    assert any(f[1] == "a move that calls itself (move tree-of)" for f in c.module.features), c.module.features


def test_the_draft_holds_the_blocks_this_round_names():
    names = sorted(_first_name(b) for _, b in DRAFT_BLOCKS)
    assert names == sorted(["plain-enough", "aims-in-brief", "folder-outline", "python-files", "decompile-verse-quick",
                            "scan-the-poem",
                            "its-own-file", "compile-python", "shorter", "drop-the-todos", "decompile-prose",
                            "settle-the-answers",
                            # 0.8: transconception (20.10), authoring (20.11), the authored entailment run (20.12)
                            "ground-the-fabulac", "begin-from-a-brief", "entail-authored-python",
                            "test-the-entailment",
                            # 0.9, the fabulam (20.13): decompile-lean opens on its contract block
                            "its-own-file", "survey-the-archive", "entail-the-pshorts",
                            # 0.9.3, a web app (20.6, 20.7): each decompile block opens on its contract block
                            "its-own-file", "its-own-file", "its-own-file", "compile-html", "compile-javascript",
                            "compile-css",
                            # 0.9.4, the fabulaw's derive (20.14): one block, opening on survey-the-canon
                            "survey-the-canon"]), names


SHIPPED_FILES = [SHIPPED / f"{n}.thym" for n in ROUND]


@pytest.mark.parametrize("path", SHIPPED_FILES, ids=[p.stem for p in SHIPPED_FILES])
def test_every_shipped_program_compiles_plans_and_enumerates(path):
    """Design 5: decompile-python (five programs), compile-python, decompile-prose, decompile-verse, settle and tighten,
    as the text has them, each a block of the text byte for byte."""
    text = path.read_text(encoding="utf-8")
    blocks = [b for _, b in DRAFT_BLOCKS]
    assert text in blocks, f"{path.name} is not a block of docs/THYM.md as written"
    d = scratch_decls()
    c = compile_with(text, d, str(path))
    assert not isinstance(c, Refusal), str(c)
    for prog in c.programs():
        plan = pl.plan(c, [{"name": p.name, "type": p.type, "path": f"{p.name}.in", "sha256": "0" * 64}
                           for p in prog.takes], program=prog.name)
        assert not isinstance(plan, Refusal), (prog.name, str(plan))
    vol = en.enumerate_checked(c)
    assert en.compile_volume(vol) == text


def test_the_shipped_programs_are_the_six_of_the_design_and_the_three_of_0_5_0():
    # author-python (0.8) is Thym 20.11's block on v080-texts, ahead of the bundled text: tests/test_fabulac_author.py
    # compiles, plans and enumerates it; it joins ROUND when the sync brings 20.11 here. entail-authored-python (0.8)
    # is Thym 20.7's second block on v080-texts, the same way: tests/test_fabulac_entail.py holds it to the text
    # the web's six (0.9.3: decompile- and compile- for html, javascript and css) joined ROUND when the 0.9.3 texts
    # were synced (cosmoes-site 8484ec7: Thym 20.6 and 20.7 carry their blocks)
    assert sorted(p.stem for p in SHIPPED.glob("*.thym")) == sorted(ROUND + (
        "open-house", "publish-story", "read-my-way", "author-python", "entail-authored-python"))
    # 0.9.4: the fabulaw's staged derive (tests/test_fabulaw_derive.py) joined ROUND when the texts of cosmoes-site
    # 51e29ae were synced (Thym 20.14 carries its block)


def test_the_shipped_programs_plan_as_the_text_says():
    """The plan shapes the text promises (THYM 7.5, 8.1, 11.1): tighten's loop that collects is one node that calls
    the move that keeps shorter; read-every-file's reading is one collect node over the folder, its members counted;
    raise-the-questions' output node carries what the program keeps."""
    d = scratch_decls()
    c = compile_with((SHIPPED / "tighten.thym").read_text(encoding="utf-8"), d)
    plan = pl.plan(c, [{"name": "s", "type": "short", "path": "s.md", "sha256": "0" * 64}])
    nodes = [n for n in plan["nodes"] if n["type"] == "node"]
    loop = nodes[0]
    assert loop["name"] == "let changes = for each l in lines of s where words l > 30"
    assert (loop["move"], loop["gives"], loop["repeats"], loop["asks"]) == ("for", "changes", True, True)
    assert loop["calls"] == ["lines", "words", "replace", "tightened", "reword"]
    assert loop["keeps"] == ["shorter"] and loop["budget"] == {"attempts": 3, "output_words": 0}
    assert nodes[1]["name"] == "edit s with changes" and nodes[1]["takes"] == ["s", "changes"]
    c = compile_with((SHIPPED / "decompile-python.thym").read_text(encoding="utf-8"), d)
    rows = [{"name": "repo", "type": "folder", "path": "tool", "sha256": "1" * 64, "files": 7, "bytes": 640},
            {"name": "f", "type": "fabula", "path": "f.cosm", "sha256": "0" * 64}]
    plan = pl.plan(c, rows, program="read-every-file")
    node = next(n for n in plan["nodes"] if n.get("move") == "for")
    assert node["members"] == {"at_most": 7} and node["takes"] == ["repo", "f"] and node["gives"] == "readings"
    assert node["keeps"] == ["its-own-file"] and node["calls"] == ["read-file", "derive"]
    plan = pl.plan(c, rows[1:], program="raise-the-questions")
    out = [n for n in plan["nodes"] if n.get("gives") == "g"]
    assert out[0]["keeps"] == ["fabula-checks"]
    items = en.enumerate_checked(c)["nodes"]
    check = next(it for it in items if it["id"] == "P:check/its-own-file")
    assert [p["name"] for p in check["params"]] == ["r", "t"] and check["order"] == 1
    assert check["steps"] == ["P:step/its-own-file.1", "P:step/its-own-file.2"]
    mv = next(it for it in items if it["id"] == "P:move/read-every-file.read-file")
    assert mv["keeps"] == ["its-own-file"]


@pytest.mark.parametrize("depth, words", [("code", "only a fabulac entails code"),
                                          ("manual", "only a fabulac entails a catem")])
def test_a_fabula_known_to_be_a_fabulap_never_entails_what_a_fabulac_does(depth, words):
    """The flavour as a static note (THYM 20.5): `derive … as verse` gives a fabulap, and `entail` of a fabulac's depth
    is refused at compile (`flavour`); a fabula input's flavour is the run's to find."""
    text = ("thym 1\n\nprogram p\n  takes poem: text\n  gives s: short\n\n  let f = derive poem as verse\n"
            f"  give entail f as {depth}\nend\n")
    if depth == "code":
        text = text.replace("gives s: short", "gives s: folder")
    r = compile_with(text, scratch_decls())
    assert isinstance(r, Refusal) and (r.check, r.line) == ("flavour", 8), r
    assert r.message == f"f is a fabulap, a poem's fabula; {words}"
    ok = compile_with(text.replace("takes poem: text", "takes poem: text, g: fabula").replace(
        f"entail f as {depth}", f"entail g as {depth}"), scratch_decls())
    assert not isinstance(ok, Refusal), ok
