"""The ground catalogues of Go and Rust (0.9.3, lane X): their first entries, cited from the Go specification and the
Rust Reference aboard the language library (cosmoes-site `library/`), and registered in `enough/languages.py`.

The citations are resolved against a copy of the two texts made in tmp from a cosmoes-site checkout beside this
repository (read only; the test skips without one). Nothing is fetched, built or run.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from enough import language_library as ll
from enough import languages as L
from enough import library_index as li
from enough import macrocosm as mc

REPO = Path(__file__).resolve().parents[1]
LIBRARY_JSON = REPO / "tests" / "fixtures" / "languages" / "library.json"
TALLY = REPO / "tests" / "fixtures" / "fabula" / "transconception" / "tally" / "inputs" / "tally.11-judged.fabulac.cosm"
COSMOES = next((p / "cosmoes-site" for p in REPO.parents
                if (p / "cosmoes-site" / "library" / "library.json").is_file()), None)
TEXTS = {"go": ("go", "spec", "1.27"), "rust": ("rust", "reference", "1.97")}
#: Entries whose gift only the standard library states: it is not aboard, so they cite nothing yet (`{nowhere}`).
STD_ONLY = {("rust", "map-order-varies")}


@pytest.mark.parametrize("name", ["go", "rust"])
def test_the_catalogue_lints_and_its_head_agrees_with_the_library(name):
    doc = L.catalogue(name)
    assert doc["language"] == name and L.lint_catalogue(doc) == []
    lib = json.loads(LIBRARY_JSON.read_text(encoding="utf-8"))
    assert L.catalogue_agrees(doc, lib) == []
    [text] = doc["texts"]
    assert (text["shelf"], text["text"], text["version"]) == TEXTS[name] and text["aboard"] is True
    assert str(text["cited-version"]).startswith(text["version"] + ".")


@pytest.mark.parametrize("name", ["go", "rust"])
def test_every_entry_cites_its_language_text_or_says_why_not(name):
    doc = L.catalogue(name)
    cited_as = doc["texts"][0]["cited-as"]
    for e in L.entries(name):
        cites = [s for s in e["stated"] if "nowhere" not in s]
        if (name, e["id"]) in STD_ONLY:
            assert not cites and all(s["nowhere"].strip() for s in e["stated"]), e["id"]
            continue
        assert cites, f"{e['id']} cites nothing in {cited_as}"
        assert all(s["in"] == cited_as for s in cites), e["id"]


@pytest.mark.parametrize("name", ["go", "rust"])
def test_every_entry_names_what_it_was_written_for(name):
    """`from` names tally's reliances (each one the fixture's fabulac carries) or the experiment's cshorts."""
    text = TALLY.read_text(encoding="utf-8")
    reliances = set(re.findall(r"^- id: C:reliance/([a-z0-9-]+)$", text, re.M))
    assert len(reliances) > 50
    for e in L.entries(name):
        assert e.get("from"), e["id"]
        for f in e["from"]:
            kind, _, what = str(f).partition(" ")
            assert kind in ("tally", "x0"), (e["id"], f)
            if kind == "tally":
                assert what in reliances, (e["id"], f)
            else:
                assert re.fullmatch(rf"{name}-(apart|beside|spike)", what), (e["id"], f)


def test_the_library_knows_the_new_cited_names():
    got = ll.catalogue_texts()
    assert got["go-spec"]["text"] == "spec" and got["rust-reference"]["text"] == "reference"
    assert got["python"]["text"] == "docs"


def _shelf(tmp_path: Path) -> ll.Library:
    """The two texts copied from cosmoes-site's library into tmp, with their registry rows: a shelf of their own."""
    src = COSMOES / "library"
    reg = json.loads((src / "library.json").read_text(encoding="utf-8"))
    keep = set(TEXTS.values())
    reg["texts"] = [t for t in reg["texts"] if (t["shelf"], t["text"], t["version"]) in keep]
    shelf = tmp_path / "shelf"
    for s, t, v in keep:
        shutil.copytree(src / s / t / v, shelf / s / t / v)
    (shelf / li.REGISTRY).write_text(json.dumps(reg), encoding="utf-8")
    return ll.Library(shelf, tmp_path / "index.db")


@pytest.mark.skipif(COSMOES is None, reason="no cosmoes-site checkout with its library beside this repository")
def test_every_citation_resolves_against_the_texts_aboard(tmp_path):
    lib = _shelf(tmp_path)
    n = 0
    for name in ("go", "rust"):
        for e in L.entries(name):
            for st in e["stated"]:
                if "nowhere" in st:
                    continue
                got = lib.cite(st)
                assert got["state"] == "resolved", (name, e["id"], st["at"], got["why"])
                assert got["hit"].digest.startswith(st["digest"]), (name, e["id"], st["at"])
                n += 1
    assert n >= 25


@pytest.mark.skipif(COSMOES is None, reason="no cosmoes-site checkout with its library beside this repository")
def test_a_wrong_anchor_or_digest_does_not_resolve(tmp_path):
    lib = _shelf(tmp_path)
    good = next(s for s in L.entries("go")[0]["stated"] if "at" in s)
    assert lib.cite({**good, "at": "doc/go_spec.html#No_such_section"})["state"] == "unplaced"
    assert lib.cite({**good, "digest": "000000000000"})["state"] == "changed"
    assert lib.cite({**good, "version": "1.26.0"})["state"] != "resolved"


def test_the_catalogues_are_read_by_the_cosm_reader_as_written():
    for name in ("go", "rust"):
        p = L.require(name).ground_path
        assert mc.yaml_load(p.read_text(encoding="utf-8")) == L.catalogue(name)
