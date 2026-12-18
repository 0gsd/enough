"""The manual's Solution To Problem chapter and the fabulaw's section 12.12, in six languages (0.9.4, lane MN).

The manual names the panel's controls by the panel's own strings, so the screen and the manual agree in every language;
the standard's terms are not in what a person reads; and the fabulaw's rulebook line is quoted word for word.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from enough import fabulaw

REPO = Path(__file__).resolve().parent.parent
I18N = REPO / "enough" / "static" / "i18n"
LANGS = ("en", "de", "es", "fr", "ja", "zh")

# Every one of these is quoted in **bold** in chapter 22, as the panel says it in that language.
PANEL_KEYS = (
    "stp.step.map", "stp.step.options", "stp.step.chances", "stp.stage.label",
    "stp.map.notConfirmed", "stp.map.confirm", "stp.map.moved", "stp.map.confirmAgain",
    "stp.opt.takes", "stp.opt.leaves", "stp.opt.add", "stp.opt.baselineName", "stp.opt.rename", "stp.opt.merge",
    "stp.opt.drop", "stp.opt.short", "stp.opt.unused", "stp.opt.answered",
    "stp.pm.head", "stp.pm.name", "stp.pm.of", "stp.pm.test",
    "stp.est.head", "stp.est.low", "stp.est.mid", "stp.est.high", "stp.est.give", "stp.est.change",
    "stp.est.given", "stp.est.assumed", "stp.est.accept", "stp.est.known",
    "stp.link.head", "stp.link.together", "stp.link.apart", "stp.link.weak", "stp.link.medium", "stp.link.strong",
    "stp.link.add",
    "stp.run.run", "stp.run.moves", "stp.run.worth", "stp.run.notYet",
    "stp.dec.yours", "stp.dec.record", "stp.dec.chose", "stp.dec.because", "stp.dec.wouldChange", "stp.dec.review",
    "stp.dec.madeOn", "stp.dec.settle", "stp.dec.settledOn", "stp.sol.head", "stp.you", "stp.est.pm",
    "chat.ctx.open",
)


def _manual(lang: str) -> str:
    path = (REPO / "docs" / "HELP_CENTER.md") if lang == "en" else (I18N / lang / "help-center.md")
    return path.read_text(encoding="utf-8")


def _catalog(lang: str) -> dict[str, str]:
    return json.loads((I18N / lang / "ui.json").read_text(encoding="utf-8"))["strings"]


def _section(text: str, head: str, end: str) -> str:
    a = re.search(rf"(?m)^{re.escape(head)}", text)
    assert a, head
    b = re.search(rf"(?m)^{end}", text[a.end():])
    return text[a.start():a.end() + (b.start() if b else len(text))]


def _chapter_22(text: str) -> str:
    return _section(text, "## 22. ", r"## 23\. ")


@pytest.mark.parametrize("lang", LANGS)
def test_the_chapter_names_the_panel_as_the_panel_says_it(lang):
    cat = _catalog(lang)
    ch = _chapter_22(_manual(lang))
    missing = [k for k in PANEL_KEYS if f"**{cat[k]}" not in ch and f"{cat[k]}**" not in ch]
    assert not missing, (lang, [(k, cat[k]) for k in missing])
    assert "Solution To Problem" in ch.splitlines()[0]


@pytest.mark.parametrize("lang", LANGS)
def test_the_chapters_sit_where_the_cross_references_say(lang):
    text = _manual(lang)
    heads = re.findall(r"(?m)^(##+ \d+(?:\.\d+)?)", text)
    for want in ("## 21", "## 22", "### 22.1", "### 22.6", "## 23", "## 24", "### 18.3", "### 18.4"):
        assert want in heads, (lang, want)
    assert "### 18.3 probability-manager" in text
    assert "merirmaid" in _section(text, "## 23. ", r"## 24\. ").splitlines()[0]


def test_what_a_person_reads_keeps_the_standards_terms_and_the_retired_words_out():
    en = _manual("en")
    read = _chapter_22(en) + _section(en, "### 18.3 ", r"### 18\.4 ")
    # The library's file name is the one place the standard's name shows: a file is called what it is called.
    words = read.replace("`plan.SIPmath`", "")
    for term in ("SIP", "SLURP", "metalog", "Metalog"):
        assert term not in words, term
    for word in ("target", "choice", "change nothing", "Change nothing"):
        assert not re.search(rf"\b{word}\b", words), word


@pytest.mark.parametrize("lang", LANGS)
def test_the_rulebooks_opening_line_is_quoted_word_for_word(lang):
    sec = _section(_manual(lang), "### 12.12 ", r"## 13\. ")
    assert fabulaw.OPENING in sec, lang


@pytest.mark.parametrize("lang", [x for x in LANGS if x != "en"])
def test_section_12_12_is_translated_and_names_the_viewer_as_it_says_it(lang):
    en_head = _section(_manual("en"), "### 12.12 ", r"## 13\. ").splitlines()[0]
    sec = _section(_manual(lang), "### 12.12 ", r"## 13\. ")
    assert sec.splitlines()[0] != en_head, lang
    assert "A canon's fabulaw" not in sec and "What it's for" not in sec, lang
    assert f"**{_catalog(lang)['fw.top.bearing']}**" in sec, lang
