"""Mode-stack scenarios — the behaviour half of the browser stage.

The layout probes ask "does this screen look right". These ask the harder
question: "does the UI still *behave* the way the MODE STACK contract says
it does". Every scenario here is a sentence from that contract in
docs/AGENT_GUIDE.md ("Change the UI" → THE MODE STACK), turned into steps
with an assertion after each one:

* modes stack, they do not supplant — two pushes, two indicators,
  top-of-stack leftmost;
* raising a buried mode is z-order only, **never** a re-enter — so an
  unsaved edit in a buried editor is still there afterwards;
* esc targets `modeTop()` only, and is inert while a modal is open or the
  composer has focus;
* a buried entry's ribbon-redx closes *that* entry, at any depth;
* read/edit's mini ↔ full toggle keeps one live instance;
* the dirty guard fires before anything can discard unsaved work;
* the sidebar toggle is layout, not lifecycle — no open mode may notice it;
* `applyI18n()` round-trips: en → ja → en restores every English original
  byte for byte, because the engine memoizes into `data-i18n-src*`.

Each scenario returns a list of failure strings; empty means it held. They
run once per language at the reference viewport — the assertions are about
DOM state, not pixels, so repeating them per viewport would buy nothing.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections.abc import Callable
from pathlib import Path

from .driver import Driver, StepError
from .screens import (ATEM_READY, CANON_CHIP_READY, CANON_VOLUME, CARDS_READY,
                      COSM_READY, DOCS_READY, COUNCIL_PAL_STATEMENT,
                      DICT_PLAIN, DICT_READY, DOC, EMF_PASSAGE, EMF_TEXT, FEED_READY,
                      GIRRAPH, HARVEST, HOLOTYPE, JOURNAL_READY, LEDGER, PRESS,
                      THYM_BAND_READY, THYM_MORPH, THYM_READING, THYM_READING_FOOTER,
                      THYM_RULES_PROGRAM, THYM_SEALED, WDL_READY,
                      FAB_CSHORT, FAB_LYRIC, FAB_POEM, FAB_TINY, FAB_TOOL,
                      DLG_ANSWER, DLG_KINDS, DLG_SELF_ASK, DLG_SITTING,
                      THYM_BROKEN, THYM_BROKEN_LINE, THYM_TWO, THYM_REPO, THYM_LONG,
                      THYM_LIST, THYM_HARVEST, THYM_SAME, THYM_PROGRAM, ALLO_HOLO, ALLO_PROGRAM, ALLO_LISTED_JS,
                      SCAFFOLD_READY, FAP_FIRST, FAP_RAN)

Scenario = Callable[[Driver], list[str]]

DIRTY_MARK = "UICHECK-UNSAVED-EDIT"


def _reset(d: Driver) -> None:
    """Back to the ground floor without a reload, so a scenario failure
    cannot poison the next one."""
    # Through the indicators' own ribbons first, so each mode's `onExit`
    # runs and stops whatever it started; `modeRemove` is only the sweep-up.
    d.js("(() => { Array.from(document.querySelectorAll("
         "'#mode-stack .mode-indicator .mode-ribbon')).reverse()"
         ".forEach((b) => { try { b.click(); } catch (e) {} });"
         " ['readedit','girraph','merirmaid','wikisink','canon',"
         "'paginated','blobview','dict','cosm','docs'].forEach((n) => { try { modeRemove(n); } "
         "catch (e) {} }); return true; })()")
    d.js("(() => { try { wdlClose(); dictCtxClose(); } catch (e) {} return true; })()")
    d.js("(() => { try { atemCardClose(); } catch (e) {} return true; })()")
    d.js("(() => { try { thymPickClose(); } catch (e) {} return true; })()")
    d.js("(() => { try { thymPackClose(true); } catch (e) {} return true; })()")
    # 0.6 (U1c): Thym at hand, and a program's text put back so no dirty guard asks.
    d.js("(() => { try { thymRefClose(); const ta = reEditTextarea(); if (ta && RE_PATH && /\\.thym$/.test(RE_PATH))"
         " { ta.value = RE_PRISTINE; RE_EDIT_BUFFER = RE_PRISTINE; } } catch (e) {} return true; })()")
    d.js("(() => { try { fabCardClose(); fabViewClose(); } catch (e) {} return true; })()")
    d.js("(() => { try { dlgClose(); DLG.drafts.clear(); DLG.putNext = []; } catch (e) {} return true; })()")
    d.js("(() => { document.querySelectorAll('[id$=\"-modal\"]').forEach("
         "(m) => m.classList.add('hidden'));"
         " document.getElementById('confirm-cancel')?.click();"
         " const c = document.getElementById('confirm-overlay');"
         " if (c) c.hidden = true; return true; })()")
    d.wait_idle()


def _names(d: Driver) -> list[str]:
    return [i["name"] for i in d.mode_stack()["indicators"]]


def _mine(d: Driver, resident: list[str]) -> list[str]:
    """The indicators this scenario opened, in indicator order.

    A scenario must not assert on the WHOLE stack. Some modes are resident
    — the composure round parks one on the stack for the life of the
    session — and a scenario that spells out the exact expected list goes
    red the day a later phase adds another. `resident` is whatever was
    standing after `_reset()`; everything else is the scenario's own doing,
    and that is what the MODE STACK contract is being tested against.
    """
    left = list(resident)
    out = []
    for name in _names(d):
        if name in left:
            left.remove(name)
        else:
            out.append(name)
    return out


# ---------------------------------------------------------------------------
# Scenarios
# ---------------------------------------------------------------------------

def scenario_stack_order(d: Driver) -> list[str]:
    """Two pushes → two indicators, top-of-stack leftmost."""
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js(f"enterGirraphMode('{GIRRAPH}')")
    d.wait_for("#girraph-mode.open")
    d.js(f"openReadEdit('{DOC}', {{size:'full', face:'read'}})")
    d.wait_for("#review-mode.open")
    d.wait_idle()

    state = d.mode_stack()
    names = _mine(d, resident)
    if names != ["readedit", "girraph"]:
        fails.append(f"indicator order is {names}, expected the top of the "
                     f"stack (readedit) leftmost: ['readedit', 'girraph'] "
                     f"(resident modes: {resident})")
    if state["top"] != "readedit":
        fails.append(f"modeTop() is {state['top']!r}, expected 'readedit'")
    if names[1:2] != ["girraph"] or any(
            i["buried"] is False and i["name"] == "girraph"
            for i in state["indicators"]):
        fails.append("girraph should be buried under readedit and marked so "
                     "(the top square is the inert one)")
    # Every STACK ENTRY is closable from its own square, even buried. The
    # composure round parks a permanent, ribbonless square at the right-hand
    # end for the base layer — composure is not a stack entry and cannot be
    # closed, only looked away from — so the invariant is about the entries,
    # not about every square in the bar.
    entries = {e["name"] for e in state["indicators"]
               if e["name"] in set(_names(d))} - {"composure"}
    for i in state["indicators"]:
        if i["name"] == "composure":
            if i["hasRibbon"]:
                fails.append("the composure base square has a ribbon-redx; "
                             "the base layer cannot be closed")
            continue
        if i["name"] in entries and not i["hasRibbon"]:
            fails.append(f"the {i['name']} indicator has no ribbon-redx; every "
                         f"stack entry must be closable from its own square, "
                         f"even buried")
    ribbonless = [i["name"] for i in state["indicators"] if not i["hasRibbon"]]
    if ribbonless not in ([], ["composure"]):
        fails.append(f"exactly one square may be ribbonless (the rightmost, "
                     f"composure's); found {ribbonless}")
    _reset(d)
    return fails


def scenario_raise_preserves_state(d: Driver) -> list[str]:
    """Clicking a buried indicator raises — it must never re-enter.

    The proof is an unsaved edit: `openReadEdit` reloads from disk, so if
    raising went through the enter path the marker would be gone.
    """
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js(f"openReadEdit('{DOC}', {{size:'full', face:'edit'}})")
    d.wait_for("#edit-mode.open .edit-textarea")
    d.js("(() => { const t = document.querySelector('#edit-mode .edit-textarea');"
         f" t.value = {DIRTY_MARK!r} + '\\n' + t.value;"
         " t.dispatchEvent(new Event('input', {bubbles: true})); return true; })()")
    d.js(f"enterGirraphMode('{GIRRAPH}')")
    d.wait_for("#girraph-mode.open")
    d.wait_idle()

    if _mine(d, resident)[:1] != ["girraph"]:
        fails.append(f"after pushing girraph the leftmost indicator is "
                     f"{_mine(d, resident)[:1]}, expected ['girraph']")

    raised = d.js("(() => { const sq = document.querySelector("
                  "'#mode-stack .mode-indicator[data-mode=\"readedit\"]');"
                  " if (!sq) return false; sq.click(); return true; })()")
    if not raised:
        return fails + ["no buried readedit indicator to click"]
    d.wait_idle()

    state = d.mode_stack()
    if state["top"] != "readedit":
        fails.append(f"clicking the buried readedit square left modeTop() = "
                     f"{state['top']!r}")
    if _mine(d, resident) != ["readedit", "girraph"]:
        fails.append(f"raising did not move readedit to the leftmost "
                     f"indicator: {_mine(d, resident)}")
    survived = d.js("(document.querySelector('#edit-mode .edit-textarea')||{})"
                    f".value?.indexOf({DIRTY_MARK!r}) === 0")
    if not survived:
        fails.append("the unsaved edit did not survive the raise — modeRaise() "
                     "re-entered the mode instead of just re-ordering it")

    # Leave no dirty editor behind for the next scenario's guards.
    d.js("(() => { const t = document.querySelector('#edit-mode .edit-textarea');"
         " if (t) { t.value = ''; t.dispatchEvent(new Event('input', {bubbles:true})); }"
         " return true; })()")
    _reset(d)
    return fails


def scenario_esc_closes_only_top(d: Driver) -> list[str]:
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js(f"enterGirraphMode('{GIRRAPH}')")
    d.wait_for("#girraph-mode.open")
    d.js("enterDocsMode({doc: 'help-center', density: 'short'})")
    d.wait_for("#docs-mode.open")
    d.wait_idle()

    d.key("Escape")
    d.wait_idle()
    names = _mine(d, resident)
    if names != ["girraph"]:
        fails.append(f"one esc left {names} of this scenario's modes open, "
                     f"expected only the top (docs) to close: ['girraph']")
    d.key("Escape")
    d.wait_idle()
    if _mine(d, resident):
        fails.append(f"a second esc left {_mine(d, resident)} standing; both "
                     f"of this scenario's modes should be gone")
    _reset(d)
    return fails


def scenario_esc_inert_under_modal_and_composer(d: Driver) -> list[str]:
    """Esc belongs to whoever owns it: a modal, or a focused text field."""
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js(f"enterGirraphMode('{GIRRAPH}')")
    d.wait_for("#girraph-mode.open")

    d.js("openUIModal()")
    d.wait_for("#ui-modal:not(.hidden)")
    d.wait_idle()
    d.key("Escape")
    d.wait_idle()
    if _mine(d, resident) != ["girraph"]:
        fails.append(f"esc with a modal open changed the stack to "
                     f"{_mine(d, resident)}; modals own esc for themselves "
                     f"(_escModalOpen)")
    if "ui-modal" in d.modals_open():
        fails.append("esc did not close the ui modal")

    composer = d.js("(() => { const el = document.querySelector("
                    "'#chat-form textarea, #chat-form input[type=text]');"
                    " if (!el) return null; el.focus(); return "
                    "document.activeElement === el; })()")
    if composer:
        d.key("Escape")
        d.wait_idle()
        if _mine(d, resident) != ["girraph"]:
            fails.append("esc while the composer had focus closed a mode; the "
                         "guard must keep esc out of text fields")
        # P6's decision: esc in the chat composer BLURS it rather than doing
        # nothing at all, so the rung below (rv-full → docked) is reachable
        # without the user having to click somewhere else first. The stack
        # must still be untouched — that is the assertion above.
        if d.js("document.activeElement && document.activeElement.id === "
                "'message'"):
            fails.append("esc in the chat composer did not blur it; the rungs "
                         "below it are unreachable while the caret is there")
        # …and the SECOND esc follows the normal order: the composer is no
        # longer focused, so it belongs to the top of the stack.
        d.key("Escape")
        d.wait_idle()
        if _mine(d, resident):
            fails.append(f"a second esc, after the composer blurred, left "
                         f"{_mine(d, resident)} standing; it should follow the "
                         f"normal order and close the top mode")
    _reset(d)
    return fails


def scenario_buried_ribbon_closes_that_entry(d: Driver) -> list[str]:
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js(f"enterGirraphMode('{GIRRAPH}')")
    d.wait_for("#girraph-mode.open")
    d.js("enterDocsMode({doc: 'help-center', density: 'short'})")
    d.wait_for("#docs-mode.open")
    d.wait_idle()

    clicked = d.js("(() => { const sq = document.querySelector("
                   "'#mode-stack .mode-indicator[data-mode=\"girraph\"]');"
                   " if (!sq) return false; const r = sq.querySelector('.mode-ribbon');"
                   " if (!r) return false; r.click(); return true; })()")
    if not clicked:
        return fails + ["the buried girraph indicator has no ribbon-redx"]
    d.wait_idle()
    names = _mine(d, resident)
    if names != ["docs"]:
        fails.append(f"closing the buried entry from its ribbon left {names}, "
                     f"expected ['docs'] — the ribbon must close THAT entry, "
                     f"not the top one")
    _reset(d)
    return fails


def scenario_mini_full_toggle(d: Driver) -> list[str]:
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js(f"openReadEdit('{DOC}', {{size:'mini', face:'read'}})")
    d.wait_for("#preview.open")
    d.wait_idle()
    if _mine(d, resident).count("readedit") != 1:
        fails.append(f"opening read/edit mini gave indicators {_names(d)}; "
                     f"exactly one readedit entry is the contract")

    toggled = d.js("(() => { const b = document.querySelector("
                   "'#preview [data-icon=\"mini2full\"]')?.closest('button');"
                   " if (b) { b.click(); return 'button'; }"
                   " if (window.mini2full) { mini2full(); return 'fn'; }"
                   " return null; })()")
    d.wait_idle()
    if toggled is None:
        fails.append("found no mini→full affordance in the read/edit chrome")
    else:
        if _mine(d, resident).count("readedit") != 1:
            fails.append(f"after mini→full the indicators are {_names(d)}; the "
                         f"toggle must not push a second entry")
        if not d.exists("#review-mode.open, #review-mode:not(.hidden)"):
            fails.append("mini→full did not bring up the full frame")
    _reset(d)
    return fails


def scenario_dirty_guard(d: Driver) -> list[str]:
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js(f"openReadEdit('{DOC}', {{size:'full', face:'edit'}})")
    d.wait_for("#edit-mode.open .edit-textarea")
    d.js("(() => { const t = document.querySelector('#edit-mode .edit-textarea');"
         f" t.value = {DIRTY_MARK!r} + '\\n' + t.value;"
         " t.dispatchEvent(new Event('input', {bubbles: true})); return true; })()")
    d.wait_idle()

    # Close it the way the user would: the readedit indicator's ribbon.
    d.js("(() => { const sq = document.querySelector("
         "'#mode-stack .mode-indicator[data-mode=\"readedit\"]');"
         " sq?.querySelector('.mode-ribbon')?.click(); return true; })()")
    try:
        d.wait_for("#confirm-overlay:not([hidden])", timeout=5)
    except StepError:
        fails.append("closing a dirty editor raised no confirm overlay — the "
                     "dirty guard is the only thing between a stray click and "
                     "an hour of lost work")
    else:
        # 0.4.1 (U2): the overlay opens with the SAFE choice focused, so a
        # reflexive Return keeps the work instead of throwing it away.
        d.wait_idle()
        if _active(d) != "#confirm-cancel":
            fails.append(f"the discard confirm opened with focus on "
                         f"{_active(d)}, not on 'keep editing' (#confirm-cancel)")
        d.key("Enter")
        d.wait_idle()
        d.js("document.getElementById('confirm-cancel')?.click()")
        d.wait_idle()
        if "readedit" not in _names(d):
            fails.append("cancelling the dirty-guard confirm still closed the "
                         "editor")
    d.js("(() => { const t = document.querySelector('#edit-mode .edit-textarea');"
         " if (t) { t.value = ''; t.dispatchEvent(new Event('input', {bubbles:true})); }"
         " return true; })()")
    _reset(d)
    return fails


def scenario_sidebar_toggle_is_layout_only(d: Driver) -> list[str]:
    fails: list[str] = []
    _reset(d)
    d.js(f"enterGirraphMode('{GIRRAPH}')")
    d.wait_for("#girraph-mode.open")
    d.js(f"openReadEdit('{DOC}', {{size:'full', face:'read'}})")
    d.wait_for("#review-mode.open")
    d.wait_idle()
    before = _names(d)

    d.click("#toggle-sidebar")
    d.wait_idle()
    collapsed = d.js("!!document.querySelector('.layout.sidebar-collapsed')")
    if not collapsed:
        fails.append("#toggle-sidebar did not put .sidebar-collapsed on .layout")
    if _names(d) != before:
        fails.append(f"toggling the sidebar changed the mode stack: {before} → "
                     f"{_names(d)}; it is layout, not lifecycle")
    d.click("#toggle-sidebar")
    d.wait_idle()
    if d.js("!!document.querySelector('.layout.sidebar-collapsed')"):
        fails.append("#toggle-sidebar did not restore the sidebar")
    if _names(d) != before:
        fails.append("restoring the sidebar changed the mode stack")
    _reset(d)
    return fails


def scenario_language_roundtrip(d: Driver) -> list[str]:
    """Switching away and back must restore every `[data-i18n]` element.

    `applyI18n()` memoizes each element's original text into a
    `data-i18n-src*` attribute on first application, which is the only
    reason a live switch can be lossless. If the memo ever stops covering a
    target, this is where it shows up — and in the product it shows up as a
    label stuck in the wrong language until the page is reloaded.

    The starting language is whatever the matrix pass is running in, NOT
    English: the harness flips the whole run's language through
    `POST /api/ui-config`, so hard-coding `en` here would compare German to
    English and call it a regression.
    """
    fails: list[str] = []
    _reset(d)
    start = d.js("I18N.lang") or "en"
    other = "ja" if start != "ja" else "de"
    original = d.i18n_snapshot()
    try:
        d.js(f"setUILanguage({other!r})")
        d.wait_for(f"html[lang={other}]", timeout=10)
        d.wait_idle()
        switched = d.i18n_snapshot()
        changed = sum(1 for k, v in switched.items() if original.get(k) != v)
        if changed == 0:
            fails.append(f"switching {start} → {other} changed no [data-i18n] "
                         f"text at all — the catalog is not being applied")
    finally:
        # Whatever happened, do not leave the scratch config in the wrong
        # language for the (screen, viewport) passes that follow.
        d.js(f"setUILanguage({start!r})")
        try:
            d.wait_for(f"html[lang={start}]", timeout=10)
        except StepError:
            pass
        d.wait_idle()

    back = d.i18n_snapshot()
    lost = [k for k, v in original.items() if back.get(k) != v]
    if lost:
        sample = ", ".join(f"{k.rsplit('#', 1)[0]}: {original[k]!r} → "
                           f"{back.get(k)!r}" for k in lost[:4])
        fails.append(f"{len(lost)} [data-i18n] element(s) did not round-trip "
                     f"back to {start}: {sample}")
    return fails


# ---------------------------------------------------------------------------
# The readvisor panel (P3's four scenarios, wired in P6c)
# ---------------------------------------------------------------------------
#
# P3 landed the panel and wrote these four down for whoever owned the
# harness; nobody did, so the four claims the panel makes have never been
# checked by anything but a human. They are, in P3's words: the panel PUSHES
# rather than covers while it is docked; raising a mode from `rv-full` is a
# re-order and never a re-enter; esc has a ladder and the panel sits on a
# known rung of it; and the two mini panels live INSIDE main.

def _rv(d: Driver) -> str:
    return d.js("document.documentElement.dataset.rv") or "closed"


def scenario_rv_docked_pushes(d: Driver) -> list[str]:
    """A docked panel takes width from the stage — it does not sit on top.

    The proof is the probe the layout half already uses: with the panel
    docked and two modes stacked, NOTHING may be covered by something in its
    own layer. A panel that overlapped would show up here as a pile of
    covered toolbar buttons rather than as a screenshot somebody squints at.
    """
    fails: list[str] = []
    _reset(d)
    d.js("rvSetState('open')")
    d.wait_idle()
    resident = _names(d)
    d.js(f"openReadEdit('{DOC}', {{size: 'full', face: 'read'}})")
    d.wait_for("#review-mode.open")
    d.js("enterCanonMode()")
    d.wait_for("#canon-mode.open")
    d.wait_idle()

    mine = _mine(d, resident)
    if mine != ["canon", "readedit"]:
        fails.append(f"two pushes gave indicators {mine}, expected "
                     f"['canon', 'readedit']")
    if _rv(d) != "open":
        fails.append(f"opening two modes changed the panel state to {_rv(d)!r}")
    items = d.js("window.__uicheck.clickables()") or []
    covered = [i["path"] for i in items
               if i.get("inView") and not i.get("hitSelf") and i.get("coveredBy")
               and i.get("layer") == i.get("coveredByLayer")
               and not i["path"].endswith(".modal-backdrop")]
    if covered:
        fails.append(f"{len(covered)} clickable(s) are covered inside their own "
                     f"layer with the panel docked: {covered[:6]}")
    _reset(d)
    d.js("rvSetState('open')")
    return fails


def scenario_rv_full_indicator_restores(d: Driver) -> list[str]:
    """Clicking an indicator while `rv-full` drops the panel AND raises.

    The mode-stack contract says the top square is inert — this is its one
    documented exception, and it has to be a raise, never a re-enter, so an
    unsaved edit and even the scroll position survive it.
    """
    fails: list[str] = []
    _reset(d)
    d.js("rvSetState('open')")
    resident = _names(d)
    d.js(f"openReadEdit('{DOC}', {{size: 'full', face: 'edit'}})")
    d.wait_for("#edit-mode.open .edit-textarea")
    d.js("(() => { const t = document.querySelector('#edit-mode .edit-textarea');"
         f" t.value = {DIRTY_MARK!r} + '\\n' + t.value;"
         " t.dispatchEvent(new Event('input', {bubbles: true}));"
         " t.scrollTop = 40; return true; })()")
    before = d.js("(() => { const t = document.querySelector("
                  "'#edit-mode .edit-textarea');"
                  " return {v: t.value.length, top: t.scrollTop}; })()")
    d.js("rvSetState('full')")
    d.wait_idle()
    if _rv(d) != "full":
        fails.append(f"rvSetState('full') left the panel at {_rv(d)!r}")

    clicked = d.js("(() => { const sq = document.querySelector("
                   "'#mode-stack .mode-indicator'); if (!sq) return false;"
                   " sq.click(); return true; })()")
    d.wait_idle()
    if not clicked:
        fails.append("there was no indicator to click")
    elif _rv(d) != "open":
        fails.append(f"clicking an indicator under rv-full left the panel at "
                     f"{_rv(d)!r}; it must drop to docked")
    after = d.js("(() => { const t = document.querySelector("
                 "'#edit-mode .edit-textarea'); if (!t) return null;"
                 " return {v: t.value.length, top: t.scrollTop}; })()")
    if after != before:
        fails.append(f"the editor did not survive the drop-and-raise: "
                     f"{before} → {after}; that is a re-enter, not a re-order")
    if "readedit" not in _names(d):
        fails.append("the readedit entry left the stack")
    d.js("(() => { const t = document.querySelector('#edit-mode .edit-textarea');"
         " if (t) { t.value = ''; t.dispatchEvent(new Event('input',"
         " {bubbles: true})); } return true; })()")
    _reset(d)
    d.js("rvSetState('open')")
    return fails


def scenario_rv_esc_ladder(d: Driver) -> list[str]:
    """The whole esc ladder, in order, including P6's new rung.

    1. a modal owns esc, and nothing under it moves;
    2. a focused chat composer BLURS (P6's decision — it used to be inert,
       which made rung 3 unreachable, because the panel focuses the composer
       whenever it opens);
    3. `rv-full` drops to docked;
    4. the top of the mode stack closes;
    5. a DOCKED panel is never closed by esc — it is a place you live in.
    """
    fails: list[str] = []
    _reset(d)
    d.js("rvSetState('open')")
    resident = _names(d)
    d.js(f"enterGirraphMode('{GIRRAPH}')")
    d.wait_for("#girraph-mode.open")
    d.js("rvSetState('full')")
    d.wait_idle()

    # 1. a modal outranks everything.
    d.js("openUIModal()")
    d.wait_for("#ui-modal:not(.hidden)")
    d.key("Escape")
    d.wait_idle()
    if _rv(d) != "full" or _mine(d, resident) != ["girraph"]:
        fails.append(f"esc with a modal open moved the ladder: rv={_rv(d)!r}, "
                     f"modes={_mine(d, resident)}")

    # 2. the composer blurs, and NOTHING else moves.
    focused = d.js("(() => { const el = document.getElementById('message');"
                   " if (!el) return false; el.focus();"
                   " return document.activeElement === el; })()")
    if not focused:
        return fails + ["could not focus the chat composer"]
    d.key("Escape")
    d.wait_idle()
    if d.js("document.activeElement && document.activeElement.id === 'message'"):
        fails.append("esc in the composer did not blur it")
    if _rv(d) != "full":
        fails.append(f"esc in the composer also dropped the panel to "
                     f"{_rv(d)!r}; blurring is the whole of that rung")
    if _mine(d, resident) != ["girraph"]:
        fails.append("esc in the composer closed a mode")

    # 3. …and now the same key reaches rv-full.
    d.key("Escape")
    d.wait_idle()
    if _rv(d) != "open":
        fails.append(f"a second esc did not drop rv-full to docked "
                     f"({_rv(d)!r}) — the rung P3 flagged as unreachable")

    # 4. the top of the stack, and 5. never the docked panel.
    d.key("Escape")
    d.wait_idle()
    if _mine(d, resident):
        fails.append(f"esc did not close the top mode: {_mine(d, resident)}")
    if _rv(d) != "open":
        fails.append(f"esc closed the DOCKED panel ({_rv(d)!r}); a docked "
                     f"panel is a place you live in, not a thing you dismiss")
    _reset(d)
    d.js("rvSetState('open')")
    return fails


def scenario_rv_minis_inside_main(d: Driver) -> list[str]:
    """Both mini panels dock inside main, to the LEFT of the panel."""
    fails: list[str] = []
    _reset(d)
    d.js("rvSetState('open')")
    d.wait_idle()
    d.js(f"openReadEdit('{DOC}', {{size: 'mini', face: 'read'}})")
    d.wait_for("#preview.open")
    d.js("enterDocsMode({doc: 'help-center', density: 'short'})")
    d.wait_for("#docs-mode.open")
    d.js("docsToggleSize()")
    d.wait_idle()

    rects = d.js("(() => { const r = (s) => { const e ="
                 " document.querySelector(s); if (!e) return null;"
                 " const b = e.getBoundingClientRect();"
                 " return {left: b.left, right: b.right, w: b.width}; };"
                 " return {panel: r('#readvisor-panel'), mini: r('#preview'),"
                 "  docs: r('#docs-mode')}; })()") or {}
    panel = rects.get("panel")
    if not panel or not panel["w"]:
        fails.append(f"the readvisor panel has no box to be left of: {panel}")
    else:
        for name in ("mini", "docs"):
            box = rects.get(name)
            if not box or not box["w"]:
                fails.append(f"#{name} is not on screen: {box}")
            elif box["right"] > panel["left"] + 2:
                fails.append(f"{name} ends at {box['right']:.0f}, past the "
                             f"panel's left edge at {panel['left']:.0f} — the "
                             f"minis dock INSIDE main")
    _reset(d)
    d.js("rvSetState('open')")
    return fails


# ---------------------------------------------------------------------------
# The composure canvas (composure round, P4c-1 + P4c-2)
# ---------------------------------------------------------------------------
#
# These assert on the MODEL and the DOM, not on pixels, and they drive the
# canvas through its own entry points — `compOpenNew`, `compDo`, the real
# keyboard — for the same reason the mode-stack scenarios do: a harness that
# reaches past the product's functions ends up testing itself.

def _comp_blank(d: Driver) -> None:
    """Back to a blank composure, with nothing queued.

    The open is AWAITED (0.9, U1). It used to be fired and forgotten, with a
    `wait_idle` after it: the page's layout can stand still while
    POST /api/composure/new is in flight, so late in a full sweep a scenario
    went on typing into the document that the blank then replaced, and read
    an empty page (composure-input-rules, 0.8's integ-w6)."""
    d.js("compToggleComments(false); compCloseMenus(); compSearchClear(true);"
         " compSetInkSelection(null); compSetMode('view');"
         " compSetTool('pointer'); compSetSelection([])")
    d.js_await("(async () => { await compOpenNew('blank'); return true; })()", timeout=30)
    d.wait_until("COMP.ready && !COMP.saving && !COMP.pending.length",
                 "a blank composure, adopted, with nothing queued")
    d.wait_idle()


#: The first page's rich text as the model holds it, for a wait on words typed.
_RICH = "((COMP.model.modules[0].pages[0] || {}).rich || '')"


def scenario_composure_input_rules(d: Driver) -> list[str]:
    """A markdown input rule converts a line at its predecessor's level.

    The regression this pins: typing `1. ` on the line after a bullet used
    to produce `<ul><li>bullet</li><ol>…</ol></ul>` — an ordered list
    nested inside an unordered one with no `<li>` around it, which is
    invalid HTML and a shape the markdown round trip cannot describe.
    """
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js("compSetMode('edit'); compSetTool('text'); compFocusFirstText()")
    d.wait_for(".comp-page[contenteditable]")
    d.js("compEl('comp-modules').querySelector('.comp-page[contenteditable]')"
         ".focus()")
    d.wait_until("document.activeElement && document.activeElement.matches('.comp-page[contenteditable]')",
                 "the blank page's text to have the caret")
    # One insertText per character: an input rule fires when the block's
    # whole text IS the marker, so the events have to arrive one at a time.
    for ch in "- bullet":
        d.type_text(ch)
    d.key("Enter")
    for ch in "1. numbered":
        d.type_text(ch)
    d.wait_idle()
    # The model takes the page's text on its own beat: wait for the words typed
    # to be in it before reading its shape (0.9, U1).
    _wait_js(d, _RICH + ".includes('numbered')")
    rich = (d.js("COMP.model.modules[0].pages[0].rich") or "").replace("\n", "")
    if "<ul><li>bullet</li></ul><ol><li>numbered</li></ol>" not in rich:
        fails.append(f"the ordered list is not a sibling of the bullet list: "
                     f"{rich!r}")
    if "<ul><li>bullet</li><ol" in rich:
        fails.append(f"an <ol> is nested directly inside the <ul>: {rich!r}")
    # Enter on an EMPTY item leaves the list.
    d.key("Enter")
    d.key("Enter")
    for ch in "plain":
        d.type_text(ch)
    d.wait_idle()
    _wait_js(d, _RICH + ".includes('plain')")
    rich = (d.js("COMP.model.modules[0].pages[0].rich") or "").replace("\n", "")
    if not rich.rstrip().endswith("<p>plain</p>"):
        fails.append(f"Enter on an empty item did not leave the list: {rich!r}")
    # Tab nests, shift+Tab pulls back out.
    d.key("Enter")
    for ch in "- a":
        d.type_text(ch)
    d.key("Enter")
    d.type_text("b")
    d.key("Tab")
    d.wait_idle()
    _wait_js(d, _RICH + ".includes('<li>b</li>')")
    rich = (d.js("COMP.model.modules[0].pages[0].rich") or "").replace("\n", "")
    if "<ul><li>a<ul><li>b</li></ul></li></ul>" not in rich:
        fails.append(f"Tab did not nest the item under its predecessor: {rich!r}")
    _comp_blank(d)
    _reset(d)
    return fails


def scenario_composure_ink(d: Driver) -> list[str]:
    """A stroke, an erase that splits it, and an undo that puts it back."""
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js_await("compOpenNew('cards')")
    d.wait_for(CARDS_READY[1])
    d.js("compSetMode('edit'); compSetTool('pencil')")
    d.js("compDo({ops: [{op: 'add_strokes', strokes: [{id: 'suicheckink',"
         " color: 'ink', width: 2, points: [[0,0],[20,0],[40,0],[60,0],"
         "[80,0],[100,0],[120,0]]}]}], undo: [{op: 'remove_strokes',"
         " ids: ['suicheckink']}]})")
    d.wait_idle()
    n0 = d.js("(COMP.model.strokes[0] || {points: []}).points.length")
    if n0 != 7:
        fails.append(f"the seeded stroke has {n0} points, expected 7")
    # The eraser's own gesture, start to finish. P5c changed what it does:
    # it clips SEGMENTS against the circle rather than dropping points, so
    # each surviving run ends (or starts) at the circle's own boundary. On
    # this stroke — 7 points 20 apart, circle r=12 at x=60 — the point at 60
    # goes and the two segments either side are cut at x=48 and x=72, so the
    # two runs are 4 points each: 6 survivors plus 2 boundary points.
    d.js("(() => { const strokes = COMP.model.strokes;"
         " COMP.drag = {kind: 'erase', changed: false,"
         "  orig: new Map(strokes.map((s) => [s.id, compStrokeSnapshot(s)]))};"
         " COMP.drag.changed = compEraseAt({x: 60, y: 0}, 12);"
         " const d = COMP.drag; COMP.drag = null; compFinishErase(d);"
         " return true; })()")
    d.wait_idle()
    after = d.js("COMP.model.strokes.map((s) => ({id: s.id,"
                 " n: s.points.length}))") or []
    if any(s["id"] == "suicheckink" for s in after):
        fails.append("the erased stroke's id survived the split")
    if len(after) != 2:
        fails.append(f"the erase left {len(after)} polylines, expected 2: {after}")
    elif sum(s["n"] for s in after) != 8:
        fails.append(f"point counts do not add up: {after} (7 points, one "
                     f"inside the circle and two segments cut at its edge, "
                     f"so 6 + 2 = 8 should survive)")
    elif any(s["n"] < 2 for s in after):
        fails.append(f"a surviving run has fewer than 2 points: {after}")
    else:
        edges = d.js("COMP.model.strokes.map((s) => [s.points[0][0],"
                     " s.points[s.points.length - 1][0]])") or []
        want = [[0.0, 48.0], [72.0, 120.0]]
        got = sorted([float(a), float(b)] for a, b in edges)
        if any(abs(g - w) > 0.2 for pair, wp in zip(got, want)
               for g, w in zip(pair, wp)):
            fails.append(f"the cut is not at the circle's edge: {got}, "
                         f"expected {want}")
    d.js("compUndo()")
    d.wait_idle()
    back = d.js("COMP.model.strokes.map((s) => ({id: s.id,"
                " n: s.points.length}))") or []
    if back != [{"id": "suicheckink", "n": 7}]:
        fails.append(f"undo did not restore the whole stroke: {back}")
    # The arrowhead's hard corners, as the renderer reads them.
    runs = d.js("compInkRuns([[0,0],[40,0],[40,0],[30,6],[30,6],[40,0],"
                "[40,0],[30,-6]]).length")
    if runs != 4:
        fails.append(f"an arrow's doubled points split into {runs} runs, "
                     f"expected 4 (shaft, barb, retrace, barb)")
    _comp_blank(d)
    _reset(d)
    return fails


def scenario_composure_search(d: Driver) -> list[str]:
    """Search is composure-wide, and jumping turns the page."""
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js_await("compOpenNew('cards')")
    d.wait_for(CARDS_READY[1])
    d.js("(() => { const ids = COMP.model.modules.slice(0, 2).map((m) => m.id);"
         " compDo({ops: [{op: 'set_page', module: ids[0], n: 1,"
         "  rich: '<p>alpha needle one</p>'},"
         " {op: 'set_page', module: ids[1], n: 1, rich: '<p>beta</p>'},"
         " {op: 'add_page', module: ids[1], n: 2,"
         "  rich: '<p>gamma needle two</p>'}], undo: []});"
         " compSetSelection([]); return true; })()")
    d.wait_idle()
    d.focus("#comp-search")
    for ch in "needle":
        d.type_text(ch)
    # The field debounces by 160ms before it searches, and `wait_idle` is
    # two settled frames — which can easily be less than that. Poll the
    # state the keystrokes are supposed to produce instead of guessing.
    for _ in range(40):
        if d.js("!!(COMP.search && COMP.search.q === 'needle')"):
            break
        d.wait_idle()
    hits = d.js("COMP.search ? COMP.search.hits.length : 0")
    if hits != 2:
        fails.append(f"search found {hits} hits across two modules and three "
                     f"pages, expected 2")
    d.key("Enter")
    d.key("Enter")
    d.wait_idle()
    turned = d.js("(() => { const h = COMP.search.hits[COMP.search.i];"
                  " return compModuleById(h.id).cur === h.n; })()")
    if not turned:
        fails.append("jumping to a hit on another page did not turn to it")
    d.key("Escape")
    d.wait_idle()
    if d.js("COMP.search !== null"):
        fails.append("esc in the search field did not clear the query")
    _comp_blank(d)
    _reset(d)
    return fails


def scenario_composure_journal(d: Driver) -> list[str]:
    """Today's page exists in memory until it is typed into."""
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js_await("compOpenNew('journal')")
    d.wait_for(JOURNAL_READY[1])
    state = d.js("({journal: COMP.journal, path: COMP.path, mode: COMP.mode,"
                 " tool: COMP.tool,"
                 " dated: !!compCurPage(compModuleById(COMP.journal.module)).date,"
                 " caret: !!compEl('comp-modules')"
                 "  .querySelector('.comp-page[contenteditable]')})")
    if not state["dated"]:
        fails.append("the journal did not land on a page stamped today")
    if state["mode"] != "edit" or state["tool"] != "text" or not state["caret"]:
        fails.append(f"the journal did not open with the caret ready: {state}")
    if state["path"]:
        fails.append(f"an untouched journal wrote a file: {state['path']}")
    if d.js("COMP.pending.length") != 0:
        fails.append("an untouched journal queued an op")
    _comp_blank(d)
    _reset(d)
    return fails


#: Every queued op on disk: a flush that finds another in flight only marks
#: `again` and returns, so wait until nothing is saving and nothing is queued.
_COMP_SETTLE = """(async () => {
  for (let i = 0; i < 200; i++) {
    if (!COMP.saving && !COMP.pending.length) return true;
    if (!COMP.saving) await compFlush();
    await new Promise((r) => setTimeout(r, 50));
  }
  return false; })()"""


def _confirm_ok(d: Driver) -> None:
    d.wait_for("#confirm-overlay:not([hidden])", timeout=8)
    d.click("#confirm-ok")
    d.wait_idle()


def scenario_composure_scaffolder(d: Driver) -> list[str]:
    """The scaffolder end to end, against the scratch server (0.8).

    A fresh scaffold offers only a box and a page; a box goes on the frame;
    its count moves as the person types, with no round trip; the words go
    out as source `ui`; a frame carries its box when it moves (the frame's
    op first); the lock closes the canvas — no edit mode, nothing queued,
    no undo — and unlocking opens version 2 as a new file beside it.
    """
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js_await("compOpenNew('scaffold')")
    d.wait_for(SCAFFOLD_READY[1])
    st = d.js("({path: COMP.path, scaffold: !!compScaffold(), mode: COMP.mode,"
              " group: !compEl('comp-scaffold-group').hidden,"
              " frames: compFrameOrder().length})")
    if not st["scaffold"] or st["frames"] != 1:
        fails.append(f"the scaffold form did not open as one frame: {st}")
    if st["path"]:
        fails.append(f"an untouched scaffold wrote a file: {st['path']}")
    if st["mode"] != "edit" or not st["group"]:
        fails.append(f"a fresh scaffold is not in edit mode with its group: {st}")
    # The "+" offers exactly a box and a frame of the thing's shape.
    d.js("compOpenTypeMenu()")
    items = d.js("Array.from(document.querySelectorAll('#comp-type-menu button'))"
                 ".map((b) => b.dataset.type || ('frame:' + b.dataset.frameShape))")
    if items != ["scaffold-box", "frame:page"]:
        fails.append(f"a scaffold's + menu offers {items}, not a box and a page")
    d.js("compCloseMenus()")
    # A box: the file is made, the box is on the frame.
    d.js_await("compAddModule('scaffold-box')")
    box = d.js("(() => { const m = compModuleById(COMP.sel[0]);"
               " return m ? {id: m.id, type: m.type, frame: (m.fields || {}).frame,"
               " path: COMP.path} : null; })()")
    frame = d.js("compFrameOrder()[0]")
    if not box or box["type"] != "scaffold-box" or box["frame"] != frame:
        _comp_blank(d)
        _reset(d)
        return fails + [f"+ scaffold-box did not put a box on the frame: {box}"]
    if not box["path"]:
        fails.append("adding a box did not write the scaffold")
    bid = box["id"]
    # Plec and target through the inspector's own door.
    d.js(f"(() => {{ const s = compEl('comp-insp-slot');"
         f" s.querySelector('[data-sfield=\"target-n\"]').value = '10';"
         f" compScaffoldField('{bid}', 'plec', 'What the box must say.');"
         f" compScaffoldField('{bid}', 'target-n', '10'); return true; }})()")
    f = d.js(f"compModuleById('{bid}').fields")
    if f.get("plec") != "What the box must say." or f.get("target") != "10c":
        fails.append(f"the inspector did not set the plec and target: {f}")
    # Typing: the live count and the over state, before any save.
    d.js(f"compSetTool('text'); compBeginEditing('{bid}', null)")
    d.js(f"compModuleEl('{bid}').querySelector('.comp-page').focus()")
    for ch in "more than ten":
        d.type_text(ch)
    live = d.js(f"(() => {{ const el = compModuleEl('{bid}');"
                f" return {{state: el.dataset.boxState,"
                f" count: el.querySelector('.comp-box-count').textContent}}; }})()")
    if live["state"] != "over" or "/ 10" not in live["count"]:
        fails.append(f"the live count did not follow the typing: {live}")
    if d.js("compBatchBody([]).source") != "ui":
        fails.append("the page's batches are not sent as the person's (`ui`)")
    d.js("compEndEditing(); compSetTool('pointer')")
    d.js_await(_COMP_SETTLE)
    # A frame move carries its box, the frame's op first.
    before = d.js(f"(() => {{ const b = compModuleById('{bid}');"
                  f" const fr = compModuleById('{frame}');"
                  f" return {{bx: b.x, fx: fr.x}}; }})()")
    d.js(f"compSetSelection(['{frame}']); compNudge(24, 0)")
    order = d.js("COMP.pending.map((o) => o.id)")
    if order[:1] != [frame] or bid not in order:
        fails.append(f"a frame's move did not carry its box after it: {order}")
    d.js_await(_COMP_SETTLE)
    d.js_await("compReload()")
    after = d.js(f"(() => {{ const b = compModuleById('{bid}');"
                 f" const fr = compModuleById('{frame}');"
                 f" return {{bx: b.x, fx: fr.x}}; }})()")
    if after["fx"] != before["fx"] + 24 or after["bx"] != before["bx"] + 24:
        fails.append(f"on disk the frame and its box did not move together: "
                     f"{before} → {after}")
    # The lock: the confirm, then a closed canvas.
    d.js("void compScaffoldLock()")
    _confirm_ok(d)
    _wait_js(d, "compScaffoldLocked() && compStage().classList.contains('comp-scaffold-locked')"
                " && compEl('comp-title').readOnly")
    locked = d.js("({locked: compScaffoldLocked(), cls: compStage().classList"
                  ".contains('comp-scaffold-locked'),"
                  " title: compEl('comp-title').readOnly})")
    if not locked["locked"] or not locked["cls"] or not locked["title"]:
        fails.append(f"the lock did not close the scaffold: {locked}")
    d.js("compSetMode('edit')")
    if d.js("COMP.mode") != "view":
        fails.append("a locked scaffold went into edit mode")
    d.js(f"compDo({{ops: [{{op: 'update_module', id: '{bid}', x: 0}}], undo: []}});"
         f" compQueue({{op: 'set_page', module: '{bid}', n: 1, rich: '<p>x</p>'}})")
    if d.js("COMP.pending.filter((o) => o.op !== 'set_meta').length") != 0:
        fails.append("an edit was queued on a locked scaffold")
    if d.js("COMP.undo.length") != 0:
        fails.append("the undo stack survived the lock")
    # Unlocking makes version 2 as a new file, and opens it.
    old = d.js("COMP.path")
    d.js("void compScaffoldUnlock()")
    _confirm_ok(d)
    _wait_js(d, "COMP.path !== %s && !compScaffoldLocked() && (compScaffold() || {}).version === 2" % json.dumps(old))
    nxt = d.js("({path: COMP.path, locked: compScaffoldLocked(),"
               " version: (compScaffold() || {}).version})")
    if nxt["path"] == old or nxt["locked"] or nxt["version"] != 2:
        fails.append(f"unlocking did not open version 2 as a new file: {old} → {nxt}")
    _comp_blank(d)
    _reset(d)
    return fails


_RAW_JS = """(async (p) => {
  const r = await fetch('/api/file/raw?path=' + encodeURIComponent(p));
  return r.ok ? await r.text() : null; })(%s)"""


def _wait_status(d: Driver, rel: str, status: int, seconds: float = 10.0) -> bool:
    """Until GET /api/file/raw of `rel` answers `status` (a fetch is a promise, which `poll` does not wait on)."""
    js = "(async (p) => (await fetch('/api/file/raw?path=' + encodeURIComponent(p))).status)(%s)" % json.dumps(rel)
    deadline = time.monotonic() + seconds
    while True:
        if d.js_await(js) == status:
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.1)


def _move_box_in_file(d: Driver, rel: str, mid: str, x: float) -> str:
    """Set a module's `data-x` in a composure file of the scratch project, as an edit outside enough would."""
    if d.project is None:
        return "this page has no scratch project"
    root = d.project.resolve()
    target = (d.project / rel).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        return f"{rel} is not a file of the scratch project"
    raw = target.read_text(encoding="utf-8")
    pat = re.compile(r'(<section[^>]*data-id="%s"[^>]*?data-x=")[^"]*"' % re.escape(mid))
    if not pat.search(raw):
        return "no data-x on the box in the file"
    target.write_text(pat.sub(lambda m: m.group(1) + f'{x:g}"', raw, count=1), encoding="utf-8")
    return "ok"


def scenario_composure_scaffold_undo_edges(d: Driver) -> list[str]:
    """The scaffold's undo edges in the page (0.9.2, lane S).

    A scaffold whose file has a box outside its frame opens with the box
    brought inside and one sentence that says so, said once for that file;
    bringing a state in is one undo step, and its undo and redo put the
    plectrum beside the composure back as it was (none, then the state's).
    """
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js_await("compOpenNew('scaffold')")
    d.wait_for(SCAFFOLD_READY[1])
    d.js_await("compAddModule('scaffold-box')")
    bid = d.js("COMP.sel[0]")
    d.js(f"compScaffoldField('{bid}', 'plec', 'What the box must say.')")
    d.js_await(_COMP_SETTLE)
    path = d.js("COMP.path")
    if not bid or not path:
        _comp_blank(d)
        _reset(d)
        return [f"a scaffold with a box was not written: {bid!r} {path!r}"]
    # The file, edited outside enough (by hand, or an older harness): the box
    # far past its frame. The page cannot write a .comp whole, so the scratch
    # project's file is edited here.
    edited = _move_box_in_file(d, path, bid, 90000)
    if edited != "ok":
        fails.append(f"could not move the box outside its frame in the file: {edited}")
    d.js("compEl('comp-notice').hidden = true")
    d.js_await(f"compOpenPath({json.dumps(path)})")
    d.wait_idle()
    got = d.js(f"(() => {{ const m = compModuleById('{bid}'); const f = compFrameOf(m);"
               f" const n = compEl('comp-notice');"
               f" return {{clamped: COMP.model.clamped, inside: !!f && m.x >= f.x && m.x + m.w <= f.x + f.w,"
               f" shown: !n.hidden, text: n.textContent}}; }})()")
    if got["clamped"] != 1 or not got["inside"]:
        fails.append(f"the box outside its frame was not brought inside on open: {got}")
    if not got["shown"] or "1" not in got["text"]:
        fails.append(f"the load clamp was not said in a sentence: {got}")
    raw = d.js_await(_RAW_JS % json.dumps(path))
    if not raw or 'data-x="90000"' not in raw:
        fails.append("opening the scaffold wrote its file")
    d.js("compEl('comp-notice').hidden = true")
    d.js_await(f"compOpenPath({json.dumps(path)})")
    d.wait_idle()
    if not d.js("compEl('comp-notice').hidden"):
        fails.append("the load clamp's sentence was said twice for one file")
    # A state brought into a fresh scaffold, undone and redone.
    state = d.js_await("""(async (p) => (await (await fetch('/api/composure/scaffold/state?path='
      + encodeURIComponent(p))).json()).text)(%s)""" % json.dumps(path))
    d.js_await("compOpenNew('scaffold')")
    d.wait_for(SCAFFOLD_READY[1])
    d.js("window.__stateIn = compScaffoldStateIn(%s)" % json.dumps(state))
    _confirm_ok(d)
    _wait_js(d, "COMP.undo.length === 1 && !!COMP.path")
    entry = d.js("(() => { const e = COMP.undo[0] || {}; return {path: COMP.path,"
                 " plectrum: e.plectrum || null}; })()")
    fresh = entry["path"] or ""
    side = fresh[: -len(".comp")] + ".plectrum.md" if fresh.endswith(".comp") else ""
    pl = entry["plectrum"] or {}
    if not pl or pl.get("before") is not None or not pl.get("after"):
        fails.append(f"the bring's undo entry does not carry the plectrum before and after: {pl}")
    if d.js_await(_RAW_JS % json.dumps(side)) != pl.get("after"):
        fails.append("the bring did not write its plectrum beside the composure")
    d.js("compUndo()")
    if not _wait_status(d, side, 404):
        fails.append("undo did not take away the plectrum the bring wrote")
    d.js_await(_COMP_SETTLE)
    d.js("compRedo()")
    if not _wait_status(d, side, 200):
        fails.append("redo did not put the state's plectrum back")
    elif d.js_await(_RAW_JS % json.dumps(side)) != pl.get("after"):
        fails.append("redo put back another plectrum than the bring's")
    d.js_await(_COMP_SETTLE)
    _comp_blank(d)
    _reset(d)
    return fails


def scenario_composure_comments(d: Driver) -> list[str]:
    """A quote anchor is marked once, however often it is re-rendered."""
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js_await("compOpenNew('cards')")
    d.wait_for(CARDS_READY[1])
    # The slider first: toggling it on reloads the sidecar, which would
    # wipe the fixture comment set below.
    d.js("compToggleComments(true)")
    d.wait_idle()
    d.js("(() => { const id = COMP.model.modules[0].id;"
         " compDo({ops: [{op: 'set_page', module: id, n: 1,"
         "  rich: '<p>the quick brown fox</p>'}], undo: []});"
         " COMP.comments = [{id: 'c_uicheck', body: 'why?',"
         "  created_at: '2026-09-17T10:00:00Z', resolved: false, replies: [],"
         "  anchor: {type: 'quote', module: id, page: 1, quote: 'brown fox'},"
         "  state: 'anchored'}];"
         " compRenderComments(); return true; })()")
    d.wait_for("#comp-comments-list .wiki-comment-card")
    marks = d.js("document.querySelectorAll('.comp-comment-mark').length")
    if marks != 1:
        fails.append(f"the quote is marked {marks} times, expected once")
    # Re-render twice more: marking must be idempotent, or every repaint
    # wraps the wrapper and the marks multiply.
    d.js("compRenderComments(); compRenderComments()")
    d.wait_idle()
    marks = d.js("document.querySelectorAll('.comp-comment-mark').length")
    if marks != 1:
        fails.append(f"after two more renders the quote is marked {marks} "
                     f"times; marking is not idempotent")
    cards = d.js("document.querySelectorAll("
                 "'#comp-comments-list .wiki-comment-card').length")
    if cards != 1:
        fails.append(f"the slider shows {cards} cards, expected 1")
    if not d.js("!!document.querySelector('#comp-comments-list .c-actions "
                "button[data-act=\"resolve\"]')"):
        fails.append("the shared comment card lost its actions row")
    d.js("COMP.comments = []; compToggleComments(false); compRenderComments()")
    _comp_blank(d)
    _reset(d)
    return fails


def scenario_composure_selection_shape(d: Driver) -> list[str]:
    """One shape, one renderer — for the canvas and for a document alike."""
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js("compSetMode('edit'); compSetTool('text'); compFocusFirstText()")
    d.wait_for(".comp-page[contenteditable]")
    d.js("compEl('comp-modules').querySelector('.comp-page[contenteditable]')"
         ".focus()")
    d.type_text("a sentence to select from")
    d.wait_idle()
    d.js("(() => { const host = compEl('comp-modules').querySelector('.comp-page');"
         " const walk = document.createTreeWalker(host, NodeFilter.SHOW_TEXT);"
         " const n = walk.nextNode(); if (!n) return false;"
         " const r = document.createRange(); r.setStart(n, 2); r.setEnd(n, 10);"
         " const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);"
         " compCaptureSelection(); return true; })()")
    d.js("rvSetState('open')")
    d.wait_idle()
    sel = d.js("rvPendingSelection()")
    if not sel or sel.get("source") != "composure":
        fails.append(f"the canvas does not answer with the shared selection "
                     f"shape: {sel}")
    else:
        for field in ("name", "locator", "text"):
            if not sel.get(field):
                fails.append(f"the selection shape is missing {field!r}: {sel}")
        # "names the page" = carries the page number and the page count.
        # NOT the English word "page", and not an `n/N` either: the phrase
        # is translated, connector and all, so this ran red against
        # 'm1 · seite 1/1' (de) and then against 'm1 · page 1 sur 1' (fr).
        # The numbers are the only part every catalog renders the same. (P6c)
        pages = d.js("(() => { const m = compModuleById(COMP.sel[0])"
                     "  || COMP.model.modules[0];"
                     " return {n: m.cur, of: m.page_count}; })()") or {}
        want = [str(pages.get("n", "?")), str(pages.get("of", "?"))]
        if not all(n in (sel.get("locator") or "") for n in want):
            fails.append(f"the locator does not name the page ({want[0]} of "
                         f"{want[1]}): {sel['locator']!r}")
    shown = d.js("rvRenderSelection(rvPendingSelection())")
    if not shown or not shown.get("preamble", "").startswith(
            "[selection · composure · "):
        fails.append(f"the one renderer did not make the preamble: {shown}")
    chip = d.js("document.getElementById('rv-chip-where').textContent")
    if shown and chip != shown.get("label"):
        fails.append(f"the chip says {chip!r}, the renderer says "
                     f"{shown.get('label')!r}")
    # A document selection goes through the SAME renderer.
    d.js(f"openReadEdit('{DOC}', {{size: 'full', face: 'read'}})")
    d.wait_for("#review-mode.open")
    d.js("(() => { const body = document.querySelector('#review-mode .review-body');"
         " if (!body) return false;"
         " const walk = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);"
         " let n = null;"
         " for (let x = walk.nextNode(); x; x = walk.nextNode()) {"
         "  if ((x.textContent || '').trim().length > 20) { n = x; break; } }"
         " if (!n) return false;"
         " const r = document.createRange(); r.setStart(n, 0); r.setEnd(n, 12);"
         " const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);"
         " if (typeof captureLastReviewSelection === 'function')"
         "  captureLastReviewSelection();"
         " return true; })()")
    d.wait_idle()
    dsel = d.js("rvPendingSelection()")
    if not dsel or dsel.get("source") != "doc":
        fails.append(f"the document mode does not answer with the shared "
                     f"shape: {dsel}")
    dshown = d.js("rvRenderSelection(rvPendingSelection())")
    if not dshown or not dshown.get("preamble", "").startswith(
            "[selection · doc · "):
        fails.append(f"the document's preamble is not the one renderer's: "
                     f"{dshown}")
    _reset(d)
    _comp_blank(d)
    return fails


def scenario_composure_council_pins_panel(d: Driver) -> list[str]:
    """P3's interplay #8, now that a council can actually be opened."""
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js("rvSetState('open')")
    d.wait_idle()
    d.js_await("compOpenNew('council')")
    d.wait_idle()
    if d.js("document.documentElement.dataset.rv") != "closed":
        fails.append("a council on the stage did not close the readvisor panel")
    if not d.js("document.getElementById('toggle-readvisor').disabled"):
        fails.append("…and did not disable its toggle")
    d.js("rvToggle()")
    d.wait_idle()
    if d.js("document.documentElement.dataset.rv") != "closed":
        fails.append("the toggle was not inert while a council held the stage")
    d.js_await("compOpenNew('blank')")
    d.wait_idle()
    if d.js("document.documentElement.dataset.rv") == "closed":
        fails.append("leaving the council did not restore the panel")
    if d.js("document.getElementById('toggle-readvisor').disabled"):
        fails.append("…and left its toggle disabled")
    _comp_blank(d)
    _reset(d)
    return fails


#: The suite has no model, and it does not need one: `POST /api/council/setup`
#: writes the meta and runs no turn, so every control's enabled/disabled state
#: and every 409 sentence can be driven on a real council file.
_SUITE_COUNCIL = "rness/io/composure/suite-council.comp"


def _council_open(d: Driver, **body) -> None:
    payload = {"path": _SUITE_COUNCIL, "title": "The decision",
               "input": "Should chapter four move to the front?",
               "output": {"kind": "answer"}, "max_rounds": 3}
    payload.update(body)
    d.js_await(
        "(async () => { await fetch('/api/council/setup', {method: 'POST',"
        " headers: {'Content-Type': 'application/json'},"
        f" body: JSON.stringify({json.dumps(payload)})}});"
        f" await compOpenPath({_SUITE_COUNCIL!r});"
        " for (let i = 0; i < 160 &&"
        " document.getElementById('comp-council-footer').hidden; i++)"
        " await new Promise((r) => setTimeout(r, 50));"
        " return true; })()")
    # The footer can show before the council's state has loaded, and under a
    # loaded machine (late in a full sweep) the 8 s above can run out: wait
    # for the state itself, with the budget kept here (0.8, fix-w5).
    _wait_js(d, "typeof COMP_COUNCIL !== 'undefined' && !!COMP_COUNCIL.state"
                " && !!COMP_COUNCIL.state.council", 20000)
    d.wait_idle()


def scenario_composure_council_setup(d: Driver) -> list[str]:
    """The setup card: the roster, the output kind, and what convene sends."""
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js_await("compOpenNew('council')")
    d.wait_idle()
    d.wait_until("!!document.querySelector('#cc-participants .cc-person')", "the council's participants", timeout=15)
    if d.js("document.getElementById('comp-council-setup').hidden"):
        fails.append("a council in `setup` did not show the setup card")
    if not d.js("document.getElementById('comp-council-footer').hidden"):
        fails.append("…and showed the footer as well")
    kinds = d.js("COMP_COUNCIL.people.map((p) => p.kind)")
    if "chief" not in (kinds or []):
        fails.append(f"the roster has no chief ({kinds})")
    if "user" not in (kinds or []):
        fails.append(f"the roster has no user row ({kinds})")
    # A pal is NOT in the roster, and P9 did not change that: it is
    # invoked per ask (`/pal` in the composer), never enrolled. It takes a
    # turn number but not a slot, takes no share of the budget, and
    # `council.speakers()` still skips it — so a checkbox for it would be
    # a promise the engine does not keep. Verified against the backend:
    # `default_participants` returns chief/readvisor/user only.
    if "pal" in (kinds or []):
        fails.append("a `pal` participant was offered — a pal is invoked per "
                     "ask, not enrolled, so it has no roster row")
    if not d.js("Array.from(document.querySelectorAll("
                "'#cc-participants input[type=\"checkbox\"]')).slice(-1)[0]"
                ".disabled"):
        fails.append("the user's row could be unticked")
    # Charges: one per NON-user row, capped at the engine's 200.
    charges = d.js("Array.from(document.querySelectorAll('#cc-participants "
                   ".cc-person')).map((r) => {"
                   " const c = r.querySelector('.cc-charge');"
                   " return c ? c.maxLength : null; })") or []
    people = d.js("COMP_COUNCIL.people.map((p) => p.kind)") or []
    for kind, cap in zip(people, charges):
        if kind == "user" and cap is not None:
            fails.append("the user's row has a charge field — you are not "
                         "something the council was told to do")
        if kind != "user" and cap != 200:
            fails.append(f"a {kind} row's charge field caps at {cap!r}, not "
                         f"the engine's 200")
    # …and a charge typed into a row reaches that row's model entry, which
    # is what convene sends back.
    d.js("(() => { const c = document.querySelector('#cc-participants "
         ".cc-charge'); c.value = 'owns continuity';"
         " c.dispatchEvent(new Event('input', {bubbles: true}));"
         " return true; })()")
    if d.js("COMP_COUNCIL.people.filter((p) => p.charge === 'owns continuity')"
            ".length") != 1:
        fails.append("a typed charge did not reach the participant row")
    # the output kind reveals its path field, and only for `document`
    if not d.js("document.getElementById('cc-output-path').hidden"):
        fails.append("the output path field was visible for an `answer` output")
    d.js("(() => { const s = document.getElementById('cc-output');"
         " s.value = 'document';"
         " s.dispatchEvent(new Event('change', {bubbles: true}));"
         " return true; })()")
    d.wait_idle()
    if d.js("document.getElementById('cc-output-path').hidden"):
        fails.append("choosing `document` did not reveal the path field")
    if not d.js("document.getElementById('cc-form-row').hidden"):
        fails.append("a `document` output offered a composure form select")
    # `composure` landed in P9: selectable, and it takes a FORM and no path.
    if d.js("document.querySelector('#cc-output option[value=\"composure\"]')"
            ".disabled"):
        fails.append("the `composure` output kind is still disabled — it "
                     "landed in P9")
    d.js("(() => { const s = document.getElementById('cc-output');"
         " s.value = 'composure';"
         " s.dispatchEvent(new Event('change', {bubbles: true}));"
         " return true; })()")
    d.wait_idle()
    if d.js("document.getElementById('cc-form-row').hidden"):
        fails.append("choosing `composure` did not reveal the form select")
    if not d.js("document.getElementById('cc-output-path').hidden"):
        fails.append("a `composure` output asked for a path — the file is "
                     "made beside the council")
    forms = d.js("Array.from(document.querySelectorAll('#cc-form option'))"
                 ".map((o) => o.value)")
    if forms != ["scaffold", "cards"]:
        fails.append(f"the form select offers {forms!r}, not the two forms "
                     f"the engine validates")
    _comp_blank(d)
    d.js("rvForceClosed(false)")
    _reset(d)
    return fails


def scenario_composure_council_controls(d: Driver) -> list[str]:
    """The footer's controls, disabled per the state machine, and a 409
    shown verbatim rather than swallowed."""
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    _council_open(d)
    state = d.js("COMP_COUNCIL.state.council.status")
    if state != "ready":
        fails.append(f"a set-up council is not `ready` ({state})")
    if d.js("document.getElementById('comp-council-setup').hidden") is False:
        fails.append("a convened council still showed the setup card")
    live = d.js("['cc-next','cc-round','cc-run','cc-conclude','cc-send']"
                ".map((i) => document.getElementById(i).disabled)")
    if any(live or [True]):
        fails.append(f"a `ready` council had a dead control ({live})")
    if not d.js("document.getElementById('cc-pause').disabled"):
        fails.append("`pause` was live on a council that is not running")
    # The status line names the round. NOT by looking for the word "round":
    # the scenarios run in every language, and this went red in de and ja
    # against a line that says exactly the right thing ("bereit · Runde 1 von
    # 3 · als Nächstes: Ed"). Assert on the numbers, which every catalog
    # renders the same way. (P6c)
    line = d.js("document.getElementById('cc-status-text').textContent") or ""
    # The model counts rounds COMPLETED; the line names the one about to
    # run (`compCouncilStatusLine`: `min(max, done + 1)`), which is what a
    # reader wants to know.
    meta = d.js("(() => { const m = COMP_COUNCIL.state.council;"
                " const max = m.max_rounds || 1; const done = m.round || 0;"
                " return {n: (m.status === 'concluded') ? done"
                "   : Math.min(max, done + 1), max: max}; })()") or {}
    want = [str(meta.get("n", "?")), str(meta.get("max", "?"))]
    if not all(n in line for n in want):
        fails.append(f"the status line does not say which round: {line!r} "
                     f"names neither {want[0]} nor {want[1]} of "
                     f"{want[0]}/{want[1]}")

    # A REFUSAL IS A SENTENCE TO SHOW, not an error to swallow. The suite's
    # scratch server has no model (`--llm-url` points at a dead port), so
    # `conclude` — which needs one chief turn — is refused deterministically
    # and without one, which is exactly the shape a 409 has: the server's own
    # words have to reach the footer's notice rather than the console.
    d.click("#cc-conclude")
    _wait_js(d, "!document.getElementById('cc-notice').hidden", 15000)
    if d.js("document.getElementById('cc-notice').hidden"):
        fails.append("a refused control showed nothing at all")
    else:
        note = d.js("document.getElementById('cc-notice').textContent") or ""
        if len(note.strip()) < 12:
            fails.append(f"the refusal was not the server's sentence ({note!r})")
    _comp_blank(d)
    d.js("rvForceClosed(false)")
    _reset(d)
    return fails


def scenario_pal_hint_row(d: Driver) -> list[str]:
    """`/` reveals the hint row; it greys itself with the gate's reason;
    Tab completes `/pal `; clearing the composer takes it away again.

    The scratch world's gate is genuinely shut — `smoke_boot.build_env()`
    gives it its own `$HOME`, so `local_models_only` is on at its default
    and there is no OpenRouter key — which makes the CLOSED row real here
    rather than mocked. The open row is a screen (`readvisor-pal-hint-open`)
    and is seeded, because opening the gate honestly would mean writing a
    key into the developer's OS keyring.
    """
    fails: list[str] = []
    _reset(d)
    d.js("rvSetState('open')")
    d.wait_idle()
    if not d.js("document.getElementById('pal-hint').hidden"):
        fails.append("the hint row was showing before anything was typed")
    # Real typing, through the real input pipeline.
    d.focus("#message")
    d.type_text("/")
    d.js_await("(async () => { for (let i = 0; i < 100 && !PAL.status; i++)"
               " await new Promise((r) => setTimeout(r, 50));"
               " palSyncHint('pal-hint', document.getElementById('message')"
               ".value); return true; })()")
    d.wait_idle()
    if d.js("document.getElementById('pal-hint').hidden"):
        fails.append("`/` did not reveal the hint row")
    status = d.js("PAL.status") or {}
    if status.get("available"):
        fails.append("the scratch world's cloud gate answered OPEN — this "
                     "run is not isolated from the developer's keyring")
    else:
        if not d.js("document.getElementById('pal-hint')"
                    ".classList.contains('pal-off')"):
            fails.append("a shut gate did not grey the row")
        gloss = d.js("document.getElementById('pal-hint-gloss').textContent") or ""
        if gloss.strip() != (status.get("reason") or "").strip():
            fails.append(f"the greyed row does not carry the gate's own "
                         f"reason: {gloss!r} vs {status.get('reason')!r}")
        if (d.js("document.querySelector('#pal-hint .pal-model').textContent")
                or "").strip():
            fails.append("a shut gate named a model anyway — there is no "
                         "model to name behind a shut door")
    # Tab completes. A greyed row still completes: it is a hint, not a gate.
    d.focus("#message")
    d.key("Tab")
    d.wait_idle()
    typed = d.js("document.getElementById('message').value")
    if typed != "/pal ":
        fails.append(f"Tab did not complete the command: {typed!r}")
    # …and it is still just text in the box. No client-side handling.
    d.js("(() => { const ta = document.getElementById('message');"
         " ta.value = ''; ta.dispatchEvent(new Event('input',"
         " {bubbles: true})); return true; })()")
    d.wait_idle()
    if not d.js("document.getElementById('pal-hint').hidden"):
        fails.append("clearing the composer left the hint row behind")
    d.js("(() => { PAL.status = null; document.getElementById('message')"
         ".blur(); return true; })()")
    _reset(d)
    return fails


def scenario_pal_gate_closed(d: Driver) -> list[str]:
    """`/pal <ask>` with the gate shut: the server's own denial as a system
    bubble, and NO turn — not a pending assistant bubble, not a
    `turn_start`, nothing that costs a window."""
    fails: list[str] = []
    _reset(d)
    d.js("rvSetState('open')")
    d.js("(() => { document.getElementById('conversation').innerHTML = '';"
         " window.__uicheckTurns = 0;"
         " return true; })()")
    # Count `turn_start` the way the page does — on the same EventSource.
    d.js("(() => { window.es && window.es.addEventListener"
         " && window.es.addEventListener('turn_start',"
         " () => { window.__uicheckTurns++; }); return true; })()")
    d.focus("#message")
    d.type_text("/pal which obligations slipped?")
    d.key("Enter")
    _wait_js(d, "!!document.querySelector('#conversation .msg.system')")
    d.wait_idle()
    said = d.js("(() => { const el = document.querySelector("
                "'#conversation .msg.system .body');"
                " return el ? el.textContent : ''; })()") or ""
    if not said.strip():
        fails.append("a `/pal` against a shut gate said nothing at all")
    elif len(said.strip()) < 40:
        fails.append(f"the denial was not the broker's sentence ({said!r})")
    # The typed line is still the user's bubble — what they wrote, not what
    # would have been sent.
    user = d.js("(() => { const el = document.querySelector("
                "'#conversation .msg.user .body');"
                " return el ? el.textContent : ''; })()") or ""
    if "/pal" not in user:
        fails.append(f"the user's bubble lost the command they typed ({user!r})")
    if d.js("!!document.getElementById('current-response')"):
        fails.append("a refused `/pal` still opened an assistant bubble — no "
                     "turn should have started")
    if d.js("document.querySelectorAll('.msg.pal, .msg.pal-sent').length"):
        fails.append("a refused `/pal` rendered pal bubbles — nothing left "
                     "the machine")
    d.js("(() => { document.getElementById('conversation').innerHTML = '';"
         " const ta = document.getElementById('message'); ta.value = '';"
         " ta.dispatchEvent(new Event('input', {bubbles: true}));"
         " PAL.status = null; return true; })()")
    _reset(d)
    return fails


def scenario_pal_bubbles(d: Driver) -> list[str]:
    """One exchange renders as two bubbles, in this order, with the model
    id in both bylines — and the outgoing prompt VERBATIM.

    The event is synthetic (there is no model in the scratch world) but it
    goes through the page's own `pal_exchange` handler, and the markup it
    produces is the one `server._render_pal_bubbles` also emits when the
    same exchange is rebuilt from history on reload."""
    fails: list[str] = []
    _reset(d)
    d.js("rvSetState('open')")
    prompt = ("Which obligations under the EU AI Act took effect in August "
              "2026, and which were postponed?")
    reply = "Two of the high-risk obligations moved to 2027."
    d.js("(() => { document.getElementById('conversation').innerHTML = '';"
         " palOnExchange(" + json.dumps({
             "model_id": "anthropic/claude-sonnet-4.5",
             "prompt": prompt, "reply": reply}) + "); return true; })()")
    d.wait_idle()
    order = d.js("Array.from(document.querySelectorAll('#conversation .msg'))"
                 ".map((el) => el.className)") or []
    if order != ["msg pal-sent", "msg pal"]:
        fails.append(f"the two bubbles are not the sent-then-received pair: "
                     f"{order!r}")
    sent = d.js("(() => { const el = document.querySelector('.msg.pal-sent');"
                " return el ? {role: el.querySelector('.role').textContent,"
                " body: el.querySelector('.body').textContent} : null; })()")
    got = d.js("(() => { const el = document.querySelector('.msg.pal');"
               " return el ? {role: el.querySelector('.role').textContent,"
               " body: el.querySelector('.body').textContent} : null; })()")
    if not sent or sent["body"] != prompt:
        fails.append("the outgoing prompt was not shown verbatim: "
                     f"{(sent or {}).get('body')!r}")
    if not sent or not sent["role"].startswith("→ pal · "):
        fails.append(f"the outgoing byline is wrong: {(sent or {}).get('role')!r}")
    if not sent or "anthropic/claude-sonnet-4.5" not in sent["role"]:
        fails.append("the outgoing byline does not name the model")
    if not got or got["body"] != reply:
        fails.append(f"the reply bubble is wrong: {(got or {}).get('body')!r}")
    if not got or got["role"] != "pal · anthropic/claude-sonnet-4.5":
        fails.append(f"the reply byline is wrong: {(got or {}).get('role')!r}")
    # A streaming assistant bubble is BELOW both, not above: the exchange
    # happened before the readvisor's next token.
    d.js("(() => { document.getElementById('conversation')"
         ".insertAdjacentHTML('beforeend', '<div class=\"msg assistant "
         "pending\" id=\"current-response\"><div class=\"role\">Ed</div>"
         "<div class=\"body\"></div></div>');"
         " palOnExchange({model_id: 'm', prompt: 'p', reply: 'r'});"
         " return true; })()")
    tail = d.js("Array.from(document.querySelectorAll('#conversation .msg'))"
                ".map((el) => el.className)") or []
    if tail[-1] != "msg assistant pending":
        fails.append(f"a pal exchange landed AFTER the streaming bubble: "
                     f"{tail!r}")
    d.js("(() => { document.getElementById('conversation').innerHTML = '';"
         " return true; })()")
    _reset(d)
    return fails


def scenario_composure_council_pal(d: Driver) -> list[str]:
    """`/pal` in the council composer: a different endpoint, and its refusal
    is a sentence in the footer's notice.

    The scratch world's gate is shut, so `POST /api/council/pal` answers
    409 with the broker's copy before it spends a single model call — which
    is the shape this asserts, and it needs no model to assert it."""
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    _council_open(d)
    before = d.js("COMP_COUNCIL.state.council.turn")
    # The hint row appears in the footer too, on the same rules.
    d.js("(() => { const ta = document.getElementById('cc-say');"
         " ta.value = '/pal'; ta.dispatchEvent(new Event('input',"
         " {bubbles: true})); return true; })()")
    d.js_await("(async () => { for (let i = 0; i < 100 && !PAL.status; i++)"
               " await new Promise((r) => setTimeout(r, 50));"
               " palSyncHint('cc-pal-hint',"
               " document.getElementById('cc-say').value); return true; })()")
    d.wait_idle()
    if d.js("document.getElementById('cc-pal-hint').hidden"):
        fails.append("`/pal` in the council composer showed no hint row")
    if not d.js("document.getElementById('cc-pal-hint')"
                ".classList.contains('pal-off')"):
        fails.append("the council's hint row did not grey itself on a shut gate")
    # A bare `/pal` never reaches the server: it is a usage note, not a turn.
    d.js("(() => { document.getElementById('cc-say').value = '/pal';"
         " return true; })()")
    d.js_await("(async () => { await compCouncilSayIt(); return true; })()")
    note = d.js("document.getElementById('cc-notice').textContent") or ""
    if "/pal" not in note:
        fails.append(f"a bare `/pal` did not explain itself ({note!r})")
    # …and with an ask, the server's own refusal reaches the same notice.
    d.js("(() => { document.getElementById('cc-say').value ="
         " '/pal what about the reveal?'; return true; })()")
    d.js_await("(async () => { await compCouncilSayIt(); return true; })()",
               timeout=30.0)
    d.wait_idle()
    note = d.js("document.getElementById('cc-notice').textContent") or ""
    if len(note.strip()) < 40:
        fails.append(f"the council's `/pal` refusal was not the server's "
                     f"sentence ({note!r})")
    after = d.js("COMP_COUNCIL.state.council.turn")
    if after != before:
        fails.append(f"a refused `/pal` still took a turn ({before} → {after})")
    d.js("(() => { const ta = document.getElementById('cc-say');"
         " ta.value = ''; ta.dispatchEvent(new Event('input',"
         " {bubbles: true})); PAL.status = null; return true; })()")

    # --- and what a pal's ANSWER looks like once it is committed ---------
    #
    # The statement is built in the MODEL only, the way
    # `composure-journal-filed` fakes a filed page: a real one wants two
    # model calls and a cloud key. What is asserted is what
    # `compPaintModule` makes of it.
    d.run_steps((COUNCIL_PAL_STATEMENT,), what="a pal statement")
    d.wait_for(".comp-module[data-speaker-kind='pal']")
    d.wait_idle()
    cls = d.js("document.querySelector('.comp-module[data-speaker-kind=\"pal\"]')"
               ".className") or ""
    if "comp-bg-gray" not in cls:
        fails.append(f"a pal statement is not gray-tinted ({cls!r})")
    if "comp-locked" not in cls:
        fails.append("a pal statement is not locked — statements belong to "
                     "the engine")
    quote = d.js("(() => { const q = document.querySelector("
                 "'.comp-module[data-speaker-kind=\"pal\"] blockquote');"
                 " return q ? {hidden: q.hidden, cls: q.className,"
                 "  text: (q.textContent || '').slice(0, 8)} : null; })()")
    if not quote:
        fails.append("a pal statement lost its outgoing prompt entirely — "
                     "that block IS the record of what left the machine")
    else:
        if not quote["hidden"]:
            fails.append("the outgoing prompt was not collapsed by default")
        if "comp-pal-prompt" not in quote["cls"]:
            fails.append(f"the leading quote was not recognised ({quote!r})")
    if not d.exists(".comp-module[data-speaker-kind='pal'] "
                    ".comp-council-pal-lead"):
        fails.append("there is no disclosure to open the outgoing prompt with")
    # A real click opens it, and a second one closes it again.
    d.click(".comp-module[data-speaker-kind='pal'] .comp-council-pal-lead")
    d.wait_idle()
    if d.js("document.querySelector('.comp-module[data-speaker-kind=\"pal\"] "
            "blockquote').hidden"):
        fails.append("the disclosure did not open the outgoing prompt")
    if d.js("document.querySelector('.comp-module[data-speaker-kind=\"pal\"] "
            ".comp-council-pal-lead').getAttribute('aria-expanded')") != "true":
        fails.append("the disclosure did not say it was open")
    d.click(".comp-module[data-speaker-kind='pal'] .comp-council-pal-lead")
    d.wait_idle()
    if not d.js("document.querySelector('.comp-module[data-speaker-kind=\"pal\"] "
                "blockquote').hidden"):
        fails.append("the disclosure would not close again")
    # The disclosure is CHROME: a repaint must not write it into the file.
    if not d.js("!!document.querySelector('.comp-module[data-speaker-kind="
                "\"pal\"] .comp-council-pal-lead[data-comp-chrome]')"):
        fails.append("the disclosure is not marked as chrome — it would be "
                     "serialized into the statement as prose")
    _comp_blank(d)
    d.js("rvForceClosed(false)")
    _reset(d)
    return fails


def scenario_composure_council_reconvene(d: Driver) -> list[str]:
    """A concluded council's footer carries the reconvene control, and a
    council that has already been reconvened shows where it went instead."""
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    _council_open(d)
    if not d.js("!!(COMP_COUNCIL.state && COMP_COUNCIL.state.council)"):
        fails.append("the council did not open (its state never loaded)")
        _comp_blank(d)
        _reset(d)
        return fails
    if d.js("!!document.getElementById('cc-reconvene')"):
        fails.append("a running council offered reconvene")
    # Concluded in the MODEL only — a real conclude wants a model, and this
    # is about the collapsed footer. (`composure-council-concluded` does
    # the same.)
    d.js("(() => { const m = COMP_COUNCIL.state.council;"
         " m.status = 'concluded'; m.round = m.max_rounds;"
         " m.transcript = 'rness/knowledge/councils/x.md';"
         " compCouncilRender(); return true; })()")
    d.wait_idle()
    if not d.js("!!document.getElementById('cc-reconvene')"):
        fails.append("a concluded council has no reconvene control")
    if not d.js("document.getElementById('cc-composer').hidden"):
        fails.append("a concluded council still shows its composer")
    # Once reconvened, the button is replaced by where it went.
    d.js("(() => { const m = COMP_COUNCIL.state.council;"
         " m.reconvened_to = 'rness/io/composure/again.comp';"
         " compCouncilRender(); return true; })()")
    d.wait_idle()
    if d.js("!!document.getElementById('cc-reconvene')"):
        fails.append("a council already reconvened offered to be again — a "
                     "council is reconvened once")
    done = d.js("document.getElementById('cc-done').textContent") or ""
    if "again.comp" not in done:
        fails.append(f"the footer does not say where it went ({done!r})")
    # …and the other end of the chain says where it came from.
    d.js("(() => { const m = COMP_COUNCIL.state.council;"
         " m.reconvened_from = 'rness/io/composure/before.comp';"
         " compCouncilRender(); return true; })()")
    d.wait_idle()
    frm = d.js("(() => { const el = document.getElementById('cc-from');"
               " return el.hidden ? '' : el.textContent; })()") or ""
    if "before.comp" not in frm:
        fails.append(f"a reconvened council does not say what it carries on "
                     f"from ({frm!r})")
    _comp_blank(d)
    d.js("rvForceClosed(false)")
    _reset(d)
    return fails


def scenario_composure_inspector_is_clickable(d: Driver) -> list[str]:
    """The inspector answers a real click.

    Every control in it lives INSIDE the viewport, so a pointerdown that
    the canvas does not stand back from lands on "the pointer tool, on
    empty desk" — and the pointer-up clears the selection, which hides the
    panel that was clicked. That is invisible to a harness driving the
    functions directly, so this one clicks.
    """
    fails: list[str] = []
    _reset(d)
    _comp_blank(d)
    d.js_await("compOpenNew('cards')")
    d.wait_for(CARDS_READY[1])
    d.js("compSetMode('edit'); compSetTool('pointer');"
         " compSetSelection([COMP.model.modules[0].id])")
    d.wait_for("#comp-inspector:not([hidden])")
    before = d.js("compModuleById(COMP.sel[0]).bg")
    d.click("#comp-insp-swatches .comp-swatch[data-bg='blue']")
    d.wait_idle()
    if d.js("COMP.sel.length") != 1:
        fails.append("clicking a swatch cleared the selection")
    if d.js("document.getElementById('comp-inspector').hidden"):
        fails.append("clicking a swatch hid the inspector")
    after = d.js("COMP.sel.length ? compModuleById(COMP.sel[0]).bg : null")
    if after != "blue":
        fails.append(f"the swatch did not repaint the module: {before!r} → "
                     f"{after!r}")
    d.js("compUndo()")
    d.wait_idle()
    _comp_blank(d)
    _reset(d)
    return fails


# --- 0.4.1 polish (U1) -----------------------------------------------------

# Waiting on state (0.9, U1). These replaced `_sleep(d, ms)`, a fixed delay
# before a read: every step now waits on the element, value or geometry it is
# about to read, within a bound, and a wait that runs out says what it waited
# for. The one wait on time left is `_hold`, for a claim that something does
# NOT happen, where there is no state to wait for.

def _settle(d: Driver, what: str, sig: str | None = None, ms: int = 8000, frames: int = 2) -> None:
    """Nothing animating and `sig` (the geometry or state about to be read; a
    JS expression) the same across `frames` frames, else a StepError naming `what`."""
    d.wait_settled(what, sig, timeout=ms / 1000, frames=frames)


def _click_when_ready(d: Driver, sel: str, ms: int = 15000) -> None:
    """Click `sel` once it is there, shown and enabled. A card paints its buttons after its last read, and a click on
    a button still disabled from the first paint does nothing (0.9, U1: fabulac-build-outline lost its click this way
    once `_ready` stopped sleeping 120 ms)."""
    d.wait_until("(() => { const b = document.querySelector(%s); return !!b && !b.disabled && !b.hidden"
                 " && b.getClientRects().length > 0; })()" % json.dumps(sel), f"{sel} shown and enabled",
                 timeout=ms / 1000)
    d.click(sel)


def _hold(d: Driver, ms: int) -> None:
    """Let `ms` pass in the page. Only for a negative claim ("this did not
    open"): there is no state to wait on, and the time given is the claim's
    own window. Every caller says why."""
    d.js_await(f"new Promise((r) => setTimeout(() => r(true), {int(ms)}))")


#: Rects of the chat column and its turns, for `_settle` in the chat scenarios.
_CHAT_SIG = ("[...document.querySelectorAll('#conversation, #conversation .msg')]"
             ".map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top]; })")


def scenario_chat_sides(d: Driver) -> list[str]:
    """The user's turns hug the left of the chat column, the readvisor's the
    right; enough's own notes keep the full width; the transcript scrolls
    and is padded (its selector went missing once — see
    tests/test_css_integrity.py); the composer never scrolls sideways,
    at any ui scale."""
    fails: list[str] = []
    _reset(d)
    d.js("rvSetState('open')")
    long = "a turn long enough to wrap inside the docked panel " * 3
    d.js("(() => { const c = document.getElementById('conversation');"
         " c.innerHTML = "
         + json.dumps(
             f'<div class="msg user"><div class="role">user</div><div class="body">{long}</div></div>'
             '<div class="msg assistant"><div class="role">Ed</div><div class="body">ok</div></div>'
             '<div class="msg system"><div class="role">enough</div><div class="body">a note</div></div>')
         + "; return true; })()")
    d.wait_idle()
    for state in ("open", "full"):
        d.js(f"rvSetState('{state}')")
        _settle(d, f"the chat column at {state}", _CHAT_SIG)
        g = d.js("(() => { const c = document.getElementById('conversation');"
                 " const cs = getComputedStyle(c); const r = c.getBoundingClientRect();"
                 " const z = UIZ(); const pl = parseFloat(cs.paddingLeft) * z,"
                 " pr = parseFloat(cs.paddingRight) * z;"
                 " const box = (s) => c.querySelector(s).getBoundingClientRect();"
                 " const u = box('.msg.user'), a = box('.msg.assistant'), s = box('.msg.system');"
                 " return {overflowY: cs.overflowY, pad: pl, inL: r.left + pl, inR: r.right - pr,"
                 " uL: u.left, uR: u.right, aL: a.left, aR: a.right, sL: s.left, sR: s.right}; })()")
        if g["overflowY"] != "auto" or g["pad"] < 8:
            fails.append(f"[{state}] .conversation is not the padded scroller "
                         f"(overflow-y {g['overflowY']}, padding {g['pad']:.0f}px)")
        if abs(g["uL"] - g["inL"]) > 1.5 or g["uR"] > g["inR"] - 20:
            fails.append(f"[{state}] the user's turn does not hug the left: {g}")
        if abs(g["aR"] - g["inR"]) > 1.5 or g["aL"] < g["inL"] + 20:
            fails.append(f"[{state}] the readvisor's turn does not hug the right: {g}")
        if abs(g["sL"] - g["inL"]) > 1.5 or abs(g["sR"] - g["inR"]) > 1.5:
            fails.append(f"[{state}] a system note is not full width: {g}")
    d.js("rvSetState('open')")
    d.js("document.getElementById('message').value = "
         + json.dumps("x" * 400 + " https://example.invalid/" + "a/b/" * 60))
    for z in (1, 1.1, 1.2):
        d.js(f"(() => {{ UI_SCALES.ui_scale = {z}; applyUIScales(); return true; }})()")
        _settle(d, f"the composer at ui {z}", "(() => { const t = document.getElementById('message');"
                " return [t.scrollWidth, t.clientWidth, t.getBoundingClientRect().width]; })()")
        sw = d.js("(() => { const t = document.getElementById('message');"
                  " return [t.scrollWidth, t.clientWidth]; })()")
        if sw[0] > sw[1]:
            fails.append(f"the composer scrolls sideways at ui {z}: "
                         f"scrollWidth {sw[0]} > clientWidth {sw[1]}")
    d.js("(() => { UI_SCALES.ui_scale = 1; applyUIScales();"
         " document.getElementById('message').value = '';"
         " document.getElementById('conversation').innerHTML = ''; return true; })()")
    _reset(d)
    return fails


def scenario_chat_tool_chip(d: Driver) -> list[str]:
    """A tool call gets its chip. The server ends the model's turn
    (`turn_end`, which releases #current-response) BEFORE it runs the call,
    so the chip has to land on the bubble that just finished; an assistant
    bubble with no tool calls keeps no empty chip row under it."""
    fails: list[str] = []
    _reset(d)
    d.js("rvSetState('open')")
    r = d.js_await("(async () => { const c = document.getElementById('conversation'); c.innerHTML ="
                   " '<div class=\"msg assistant\"><div class=\"role\">Ed</div><div class=\"body\">plain</div>'"
                   " + '<div class=\"tool-indicators\"></div></div>'"
                   " + '<div class=\"msg assistant\"><div class=\"role\">Ed</div><div class=\"body\">let me look.</div>'"
                   " + '<div class=\"tool-indicators\"></div></div>';"
                   " const ev = (status) => es.dispatchEvent(new MessageEvent('tool', {data: JSON.stringify("
                   "{name: 'dict_lookup', key: '', status})}));"
                   " ev('running'); ev('ok');"
                   " await __uicheck.settle(() => c.innerHTML, 3000);"
                   " const ti = c.querySelectorAll('.tool-indicators');"
                   " const chip = ti[1].querySelector('.tool-indicator');"
                   " return {chip: chip && chip.className, text: chip && chip.textContent,"
                   " emptyShown: getComputedStyle(ti[0]).display !== 'none'}; })()", timeout=10) or {}
    if r.get("chip") != "tool-indicator ok" or r.get("text") != "dict_lookup":
        fails.append(f"the tool chip did not land on the finished bubble: {r}")
    if r.get("emptyShown"):
        fails.append("an assistant bubble with no tool calls keeps an empty chip row")
    d.js("(() => { document.getElementById('conversation').innerHTML = ''; return true; })()")
    _reset(d)
    return fails


def scenario_topbar_no_collisions(d: Driver) -> list[str]:
    """The project title is an in-flow item: with a long name, five stacked
    modes and the doc counters showing, at ui 1.0-1.2, nothing in the top
    bar paints over anything else and the bar never overflows."""
    fails: list[str] = []
    _reset(d)
    d.js(f"enterGirraphMode('{GIRRAPH}')")
    d.wait_for("#girraph-mode.open")
    d.js("enterCanonMode()")
    d.wait_for("#canon-mode.open")
    d.js("enterDocsMode({doc: 'help-center', density: 'short'})")
    d.wait_for("#docs-mode.open")
    d.js(f"openReadEdit('{DOC}', {{size:'full', face:'read'}})")
    d.wait_for("#review-mode.open")
    d.wait_idle()
    name0 = d.js("document.getElementById('project-name').textContent")
    d.js("applyProjectName('a deliberately long project name that has to give way to the rest of the bar')")
    for z in (1, 1.1, 1.2):
        d.js(f"(() => {{ UI_SCALES.ui_scale = {z}; applyUIScales(); return true; }})()")
        _settle(d, f"the top bar at ui {z}",
                "[...document.querySelectorAll('.topbar, .topbar *')].slice(0, 80)"
                ".map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.width]; })")
        g = d.js("""(() => {
          const R = (el) => el.getBoundingClientRect();
          const bar = document.querySelector('.topbar');
          const items = [['title', document.getElementById('project-title')],
            ['counters', document.getElementById('doc-counters')],
            ['badge', document.getElementById('model-badge')],
            ['rv', document.getElementById('toggle-readvisor')]];
          document.querySelectorAll('#mode-stack .mode-indicator').forEach(
            (s, i) => items.push(['square' + i, s]));
          const vis = items.filter(([, el]) => el && R(el).width > 0);
          const hits = [];
          for (let i = 0; i < vis.length; i++) for (let j = i + 1; j < vis.length; j++) {
            const a = R(vis[i][1]), b = R(vis[j][1]);
            const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
            if (w > 0.5) hits.push(vis[i][0] + '/' + vis[j][0] + ' ' + w.toFixed(1));
          }
          return {hits, over: bar.scrollWidth - bar.clientWidth};
        })()""")
        if g["hits"]:
            fails.append(f"top bar items overlap at ui {z}: {g['hits']}")
        if g["over"] > 1:
            fails.append(f"the top bar overflows by {g['over']}px at ui {z}")
    d.js("(() => { UI_SCALES.ui_scale = 1; applyUIScales(); return true; })()")
    d.js(f"applyProjectName({json.dumps(name0 or '')})")
    _reset(d)
    return fails


def scenario_composure_autofit(d: Driver) -> list[str]:
    """A plane ends up fitted and centred after any viewport size change —
    but not while a drag owns the view, and not while it is covered."""
    fails: list[str] = []
    _reset(d)
    d.js_await("compOpenNew('cards')")
    d.wait_for(CARDS_READY[1])
    d.wait_idle()
    off = ("(() => { const vp = compViewport(), b = compBounds();"
           " const c = compWorldToStage(b.x + b.w / 2, b.y + b.h / 2);"
           " return [Math.round(c.x - vp.clientWidth / 2),"
           " Math.round(c.y - vp.clientHeight / 2)]; })()")
    pan = ("(() => { COMP.origin = {x: COMP.origin.x + 260, y: COMP.origin.y + 90};"
           " COMP.zoomed = true; compApplyView(false); return true; })()")
    centred = lambda o: o and abs(o[0]) <= 2 and abs(o[1]) <= 2  # noqa: E731
    # The page's own state says when a fit is owed: `_compFitT` is its pending
    # timer (COMP_AUTOFIT_SETTLE_MS after the last resize) and `_compFitTries`
    # counts the fits a drag has put off (0.9, U1: these were fixed sleeps).
    centred_js = ("(() => { const o = %s; return Math.abs(o[0]) <= 2 && Math.abs(o[1]) <= 2; })()" % off)
    fit_done = "!_compFitT && !document.getElementById('comp-world').classList.contains('comp-eased')"
    d.js(pan)
    d.click("#toggle-sidebar")
    _wait_js(d, centred_js + " && " + fit_done, 8000)
    if not centred(d.js(off)):
        fails.append(f"hiding the sidebar did not refit the plane: {d.js(off)}")
    d.js(pan)
    d.js("COMP.drag = {kind: 'pan'}")
    d.js("_compFitTries = 0")
    d.click("#toggle-sidebar")
    # The fit has come due and been put off by the drag at least once: what
    # would have refitted has had its turn.
    _wait_js(d, "_compFitTries > 0", 8000)
    if centred(d.js(off)):
        fails.append("the plane was refitted in the middle of a drag")
    d.js("COMP.drag = null")
    _wait_js(d, centred_js + " && " + fit_done, 8000)
    if not centred(d.js(off)):
        fails.append(f"the deferred fit never landed after the drag: {d.js(off)}")
    d.js(pan)
    d.js("rvSetState(RV_STATE === 'closed' ? 'open' : 'closed')")
    _wait_js(d, centred_js + " && " + fit_done, 8000)
    if not centred(d.js(off)):
        fails.append(f"toggling the readvisor panel did not refit: {d.js(off)}")
    d.js("rvSetState('open')")
    _reset(d)
    _comp_blank(d)
    return fails


# --- 0.4.1 modal a11y (U2) -------------------------------------------------
#
# One helper (index.html, "Modal a11y") watches every dialog's own open and
# close. These hold it to its contract: the dialog is what assistive tech
# and the keyboard can reach, nothing behind it is, focus goes in on open
# and back to the opener on close, and a confirm raised over a modal stacks.

_AX_INTERACTIVE = frozenset({
    "button", "link", "textbox", "searchbox", "combobox", "checkbox",
    "switch", "radio", "slider", "spinbutton", "menuitem", "tab",
    "PopUpButton", "ListBox", "listbox"})


def _active(d: Driver) -> str:
    return d.js("(() => { const a = document.activeElement;"
                " if (!a || a === document.body) return 'BODY';"
                " if (a.id) return '#' + a.id;"
                " return a.tagName.toLowerCase() + (a.className"
                " ? '.' + String(a.className).split(' ')[0] : ''); })()")


def _focus_inside(d: Driver, sel: str) -> bool:
    return bool(d.js(f"!!document.querySelector({json.dumps(sel)})"
                     f"?.contains(document.activeElement)"))


def _shift_tab(d: Driver) -> None:
    spec = {"key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9,
            "nativeVirtualKeyCode": 9, "modifiers": 8}
    d.page.send("Input.dispatchKeyEvent", {"type": "rawKeyDown", **spec})
    d.page.send("Input.dispatchKeyEvent", {"type": "keyUp", **spec})


def _ax_dialog(d: Driver, sel: str) -> list[str]:
    """The accessibility tree, as a screen reader gets it: one named dialog,
    its controls, and NO control from behind it."""
    fails: list[str] = []
    tree = d.page.send("Accessibility.getFullAXTree", {})
    nodes = [n for n in tree.get("nodes", []) if not n.get("ignored")]
    role = lambda n: (n.get("role") or {}).get("value")          # noqa: E731
    name = lambda n: (n.get("name") or {}).get("value") or ""    # noqa: E731
    dialogs = [n for n in nodes if role(n) == "dialog"]
    if not dialogs:
        fails.append(f"{sel}: no dialog in the accessibility tree")
    elif not any(name(n).strip() for n in dialogs):
        fails.append(f"{sel}: the dialog has no accessible name")
    inside = 0
    leaks: list[str] = []
    for n in nodes:
        if role(n) not in _AX_INTERACTIVE or not n.get("backendDOMNodeId"):
            continue
        obj = d.page.send("DOM.resolveNode",
                          {"backendNodeId": n["backendDOMNodeId"]})
        oid = (obj.get("object") or {}).get("objectId")
        if not oid:
            continue
        r = d.page.send("Runtime.callFunctionOn", {
            "objectId": oid, "returnByValue": True,
            "functionDeclaration": "function (s) { const e = this.nodeType === 1"
                                   " ? this : this.parentElement;"
                                   " return !!(e && e.closest(s)); }",
            "arguments": [{"value": sel}]})
        if (r.get("result") or {}).get("value"):
            inside += 1
        else:
            leaks.append(f"{role(n)} '{name(n)[:30]}'")
    if not inside:
        fails.append(f"{sel}: none of the dialog's controls are in the tree")
    if leaks:
        fails.append(f"{sel}: the background is exposed behind the dialog: "
                     f"{leaks[:8]}")
    return fails


def _modal_contract(d: Driver, opener: str, sel: str) -> list[str]:
    fails: list[str] = []
    _reset(d)
    d.focus(opener)
    d.click(opener)
    d.wait_for(f"{sel}:not(.hidden)")
    d.wait_idle()
    if d.js(f"document.querySelector({json.dumps(sel)}).getAttribute('aria-hidden')") != "false":
        fails.append(f"{sel}: aria-hidden is not 'false' while it is open")
    if not _focus_inside(d, sel):
        fails.append(f"{sel}: focus stayed on {_active(d)} when it opened")
    fails += _ax_dialog(d, sel)
    left = []
    for i in range(40):
        d.key("Tab")
        if not _focus_inside(d, sel):
            left.append(f"Tab {i + 1} → {_active(d)}")
    for i in range(10):
        _shift_tab(d)
        if not _focus_inside(d, sel):
            left.append(f"shift-Tab {i + 1} → {_active(d)}")
    if left:
        fails.append(f"{sel}: focus left the dialog: {left[:5]}")
    d.key("Escape")
    d.wait_gone(f"{sel}:not(.hidden)")
    d.wait_idle()
    if _active(d) != opener:
        fails.append(f"{sel}: closing it left focus on {_active(d)}, "
                     f"not on the opener {opener}")
    if d.js("document.querySelectorAll('[data-modal-inert]').length"):
        fails.append(f"{sel}: the background is still inert after it closed")
    _reset(d)
    return fails


def scenario_modal_prefs_a11y(d: Driver) -> list[str]:
    """Preferences: named dialog, background out of the a11y tree and the
    tab order, focus in on open and back on the ⚙ button on close."""
    return _modal_contract(d, "#ui-btn", "#ui-modal")


def scenario_modal_broker_a11y(d: Driver) -> list[str]:
    """The broker: the same contract, through an htmx re-fetch of its body
    that lands after the dialog opened."""
    return _modal_contract(d, "#broker-btn", "#broker-modal")


def scenario_modal_return_after_open(d: Driver) -> list[str]:
    """The QA repro: open Preferences, Tab, Return. That used to open
    wikisink BEHIND the dialog, because focus never left the top bar."""
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.focus("#ui-btn")
    d.click("#ui-btn")
    d.wait_for("#ui-modal:not(.hidden)")
    d.wait_idle()
    d.key("Tab")
    d.key("Enter")
    d.wait_idle()
    if _mine(d, resident):
        fails.append(f"Tab, Return in a fresh Preferences opened "
                     f"{_mine(d, resident)} behind it")
    if d.js("document.getElementById('wiki-mode').classList.contains('open')"):
        fails.append("Tab, Return in a fresh Preferences opened wikisink")
    _reset(d)
    return fails


def scenario_modal_confirm_stack(d: Driver) -> list[str]:
    """A confirm raised over Preferences: the confirm is the dialog, the
    prefs go inert UNDER it, esc peels one layer at a time, and focus walks
    back down the stack to where it came from."""
    fails: list[str] = []
    _reset(d)
    d.focus("#ui-btn")
    d.click("#ui-btn")
    d.wait_for("#ui-modal:not(.hidden)")
    d.wait_idle()
    under = _active(d)
    d.js("(() => { window.__u2Confirm = confirmOverlay({title: 'stacked?',"
         " message: 'a confirm over a modal'}); return true; })()")
    d.wait_for("#confirm-overlay:not([hidden])")
    d.wait_idle()
    if _active(d) != "#confirm-cancel":
        fails.append(f"the confirm opened with focus on {_active(d)}; the "
                     f"default is cancel")
    if not d.js("document.getElementById('ui-modal').inert"):
        fails.append("Preferences stayed live under the confirm")
    if d.js("document.getElementById('confirm-overlay').inert"):
        fails.append("the confirm itself is inert")
    fails += _ax_dialog(d, "#confirm-overlay")
    for i in range(12):
        d.key("Tab")
        if not _focus_inside(d, "#confirm-overlay"):
            fails.append(f"Tab {i + 1} left the confirm for {_active(d)}")
            break
    d.key("Escape")
    d.wait_gone("#confirm-overlay:not([hidden])")
    d.wait_idle()
    if d.js("document.getElementById('ui-modal').classList.contains('hidden')"):
        fails.append("esc on the confirm also closed Preferences under it")
    if d.js("document.getElementById('ui-modal').inert"):
        fails.append("Preferences stayed inert after the confirm closed")
    if _active(d) != under:
        fails.append(f"after the confirm, focus is on {_active(d)}, not back "
                     f"on {under} inside Preferences")
    d.js("(() => { window.__u2Confirm = confirmOverlay({title: 'ok?',"
         " defaultButton: 'confirm'}); return true; })()")
    d.wait_for("#confirm-overlay:not([hidden])")
    d.wait_idle()
    if _active(d) != "#confirm-ok":
        fails.append(f"defaultButton:'confirm' put focus on {_active(d)}")
    d.key("Escape")
    d.wait_gone("#confirm-overlay:not([hidden])")
    d.key("Escape")
    d.wait_gone("#ui-modal:not(.hidden)")
    d.wait_idle()
    if _active(d) != "#ui-btn":
        fails.append(f"closing the whole stack left focus on {_active(d)}")
    if d.js("document.querySelectorAll('[data-modal-inert]').length"):
        fails.append("something is still inert after the stack emptied")
    _reset(d)
    return fails


# --- 0.4.1 help find + contents, the intro (U2) ----------------------------

def _cmd_f(d: Driver) -> None:
    spec = {"key": "f", "code": "KeyF", "windowsVirtualKeyCode": 70,
            "nativeVirtualKeyCode": 70, "modifiers": 4}   # meta
    d.page.send("Input.dispatchKeyEvent", {"type": "rawKeyDown", **spec})
    d.page.send("Input.dispatchKeyEvent", {"type": "keyUp", **spec})


def _scales(d: Driver, ui: float, txt: float) -> None:
    d.js(f"(() => {{ UI_SCALES.ui_scale = {ui}; UI_SCALES.text_scale = {txt};"
         " applyUIScales(); return true; })()")
    _settle(d, f"the page at ui {ui}, text {txt}",
            "(() => { const b = document.getElementById('docs-body') || document.body;"
            " return [b.scrollHeight, b.clientWidth, b.getBoundingClientRect().width]; })()")


_FIND_OPEN = "!document.getElementById('docs-find').hidden"
_CUR_IN_VIEW = ("(() => { const h = window.CSS && CSS.highlights"
                " && CSS.highlights.get('enough-find-current');"
                " const m = document.querySelector('#docs-body mark.find-hit.current');"
                " const r = h ? [...h][0].getBoundingClientRect()"
                " : (m ? m.getBoundingClientRect() : null);"
                " if (!r) return null;"
                " const b = document.getElementById('docs-body').getBoundingClientRect();"
                " return r.top >= b.top && r.bottom <= b.bottom; })()")
_DOCS_OPEN = "document.getElementById('docs-mode').classList.contains('open')"


def _docs_open(d: Driver, doc: str, density: str = "short", anchor: str | None = None) -> None:
    """The docs viewer on `doc` at `density`, drawn. The density is always
    named: the viewer remembers one per document in localStorage."""
    opts = {"doc": doc, "density": density}
    if anchor:
        opts["anchor"] = anchor
    d.js_await("(async () => { await enterDocsMode(" + json.dumps(opts) + "); return true; })()")
    d.wait_until(DOCS_READY[1], "the docs viewer's document", timeout=30)
    d.wait_for({"short": "#docs-body .docs-sec h2[id]", "atem": "#docs-body .docs-outline",
                "fabula": "#docs-body .cosm-card.docs-prism"}[density])
    d.wait_idle()


def scenario_docs_find_contents(d: Driver) -> list[str]:
    """The help center in the docs viewer at short (0.4.1's ref-find-contents,
    re-pointed at #docs-mode — plan §5's gate): stable section ids, a
    contents list that jumps and tracks, cross-references that link, ⌘F find
    that steps through matches and keeps the current one on screen at any
    ui/text scale, esc closing the bar before the mode, a way back after a
    jump — and ⌘F left alone while the chat composer has the caret."""
    fails: list[str] = []
    _reset(d)
    _docs_open(d, "help-center")
    g = d.js("(() => { const hs = Array.from(document.querySelectorAll("
             "'#docs-body h1, #docs-body h2, #docs-body h3'));"
             " const ids = hs.map((h) => h.id);"
             " return {n: hs.length, uniq: new Set(ids).size, first: ids[1],"
             " toc: document.querySelectorAll('#docs-toc a').length,"
             " xref: document.querySelectorAll('#docs-body a.ref-xref').length,"
             " bad: Array.from(document.querySelectorAll('#docs-body a.ref-xref'))"
             ".filter((a) => !document.getElementById(a.dataset.target)).length}; })()")
    if g["uniq"] != g["n"] or g["first"] != "docs-sec-1":
        fails.append(f"heading ids are not unique/stable: {g}")
    if g["toc"] < 10:
        fails.append(f"the contents list has {g['toc']} entries")
    if not g["xref"] or g["bad"]:
        fails.append(f"section references: {g['xref']} linked, {g['bad']} dangling")

    # The contents list: a jump lands the heading at the top of the frame,
    # the list marks it, and the reader can go back.
    for ui, txt in ((1, 1), (1.2, 1.3)):
        _scales(d, ui, txt)
        d.js("docsTocToggle(true)")
        j = d.js("(() => { const body = document.getElementById('docs-body');"
                 " body.scrollTop = 0; const a = document.querySelectorAll('#docs-toc a')[25];"
                 " a.click(); const h = document.getElementById(a.dataset.target);"
                 " const off = h.getBoundingClientRect().top - body.getBoundingClientRect().top;"
                 " docsTocToggle(true);"
                 " return {off, back: !document.getElementById('docs-back').hidden,"
                 " cur: document.querySelector('#docs-toc a.current')?.dataset.target,"
                 " want: a.dataset.target}; })()")
        if not (0 <= j["off"] <= 40):
            fails.append(f"[ui {ui}/text {txt}] a contents jump put the heading "
                         f"{j['off']:.0f}px from the top of the frame")
        if j["cur"] != j["want"]:
            fails.append(f"[ui {ui}/text {txt}] the contents list marks "
                         f"{j['cur']}, not {j['want']}")
        if not j["back"]:
            fails.append(f"[ui {ui}/text {txt}] no way back after a jump")
        d.js("docsBackGo()")
        if d.js("document.getElementById('docs-body').scrollTop") > 2:
            fails.append(f"[ui {ui}/text {txt}] 'back' did not return to the top")

    # ⌘F, typing, Return/shift-Return stepping, the current match in view.
    d.js("document.activeElement && document.activeElement.blur()")
    _cmd_f(d)
    if not d.js(_FIND_OPEN):
        fails.append("⌘F in help did not open the find bar")
    elif not d.js("document.activeElement.classList.contains('find-q')"):
        fails.append(f"⌘F opened the bar but focus is on {_active(d)}")
    d.type_text("composure")
    _wait_js(d, "(DOCS_FIND.state() || {}).n >= 3")
    st = d.js("DOCS_FIND.state()")
    if not st or st["n"] < 3:
        fails.append(f"find 'composure' in the manual: {st}")
    else:
        for ui, txt in ((1, 1), (1.2, 1.3)):
            _scales(d, ui, txt)
            seen = []
            for _ in range(4):
                d.key("Enter")
                seen.append(d.js(_CUR_IN_VIEW))
            if not all(seen):
                fails.append(f"[ui {ui}/text {txt}] a current match was off "
                             f"screen after Return: {seen}")
        i0 = d.js("DOCS_FIND.state().i")
        _shift_enter = {"key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13,
                        "nativeVirtualKeyCode": 13, "text": "\r", "modifiers": 8}
        d.page.send("Input.dispatchKeyEvent", {"type": "keyDown", **_shift_enter})
        d.page.send("Input.dispatchKeyEvent", {"type": "keyUp", **_shift_enter})
        if d.js("DOCS_FIND.state().i") != i0 - 1:
            fails.append("shift-Return did not step back one match")
        cnt = d.js("document.querySelector('#docs-find .find-count').textContent")
        if cnt != f"{i0} of {st['n']}" and d.js("I18N.lang") == "en":
            fails.append(f"the count reads {cnt!r}, expected '{i0} of {st['n']}'")
    d.key("Escape")
    d.wait_idle()
    if d.js(_FIND_OPEN):
        fails.append("esc in the find field did not close the bar")
    if not d.js(_DOCS_OPEN):
        fails.append("esc in the find field closed help as well as the bar")
    if d.js("window.CSS && CSS.highlights && CSS.highlights.size") or \
            d.js("document.querySelectorAll('#docs-body mark.find-hit').length"):
        fails.append("closing find left matches painted")
    # Bar open but focus elsewhere: esc still takes the bar first.
    _cmd_f(d)
    d.js("document.activeElement.blur()")
    d.key("Escape")
    d.wait_idle()
    if d.js(_FIND_OPEN) or not d.js(_DOCS_OPEN):
        fails.append("with the bar open and unfocused, esc did not close the "
                     "bar first (and only the bar)")
    # The chat composer keeps ⌘F.
    d.js("rvSetState('open')")
    d.focus("#message")
    _cmd_f(d)
    if d.js(_FIND_OPEN):
        fails.append("⌘F with the caret in the chat composer opened help's find")
    # Mini: the contents list drops over the text and esc folds it first.
    d.js("document.activeElement.blur(); docsToggleSize(); docsTocToggle(true)")
    _settle(d, "help at mini with its contents sheet",
            "(() => { const t = document.getElementById('docs-toc'), m = document.getElementById('docs-mode');"
            " return [getComputedStyle(t).position, m.getBoundingClientRect().width]; })()")
    sheet = d.js("getComputedStyle(document.getElementById('docs-toc')).position")
    if sheet != "absolute":
        fails.append(f"in mini the contents list is not a sheet ({sheet})")
    d.key("Escape")
    d.wait_idle()
    if not d.js("document.getElementById('docs-toc').hidden"):
        fails.append("esc did not fold the contents sheet")
    if not d.js(_DOCS_OPEN):
        fails.append("esc folded the contents sheet AND closed help")
    _scales(d, 1, 1)
    _reset(d)
    return fails


def scenario_chat_intro(d: Driver) -> list[str]:
    """The empty conversation offers the intro; asking sends `/intro`
    through the chat, the chief's bubble arrives RENDERED, the composer
    comes back, the bubble is full-width on the right in docked and full
    chat, and a reload renders it again from history."""
    fails: list[str] = []
    _reset(d)
    d.js_await("fetch('/api/reset').then(() => true)")
    d.reload()
    d.wait_idle()
    d.js("rvSetState('open')")
    _wait_js(d, "!!document.querySelector('#empty-hint .intro-link')")
    if not d.exists("#empty-hint .intro-link"):
        fails.append("the empty conversation has no 'a brief introduction' link")
        return fails
    d.click("#empty-hint .intro-link")
    try:
        d.wait_for(".msg.intro .body[data-md-rendered] p")
    except StepError:
        fails.append("asking for the intro produced no rendered intro bubble")
        d.js_await("fetch('/api/reset').then(() => true)")
        return fails
    # The turn is over when the composer is given back (what `off` reads below).
    _wait_js(d, "!document.getElementById('message').disabled && !document.getElementById('send-btn').disabled")
    _settle(d, "the intro bubble", "document.querySelector('.msg.intro').innerHTML")
    g = d.js("(() => { const m = document.querySelector('.msg.intro');"
             " const b = m.querySelector('.body');"
             " return {user: !!document.querySelector('.msg.user'),"
             " strong: b.querySelectorAll('strong').length,"
             " ws: getComputedStyle(b).whiteSpace,"
             " raw: b.textContent.includes('**'),"
             " off: document.getElementById('message').disabled"
             " || document.getElementById('send-btn').disabled}; })()")
    if not g["user"]:
        fails.append("the /intro request has no user bubble")
    if g["raw"] or not g["strong"]:
        fails.append(f"the intro body is not rendered markdown: {g}")
    if g["ws"] == "pre-wrap":
        fails.append("the intro body keeps pre-wrap (blank lines between paragraphs)")
    if g["off"]:
        fails.append("the composer stayed disabled after the intro")
    for state in ("open", "full"):
        d.js(f"rvSetState('{state}')")
        _settle(d, f"the chat column at {state}", _CHAT_SIG)
        w = d.js("(() => { const c = document.getElementById('conversation');"
                 " const cs = getComputedStyle(c), r = c.getBoundingClientRect(), z = UIZ();"
                 " const inL = r.left + parseFloat(cs.paddingLeft) * z,"
                 " inR = r.right - parseFloat(cs.paddingRight) * z;"
                 " const m = document.querySelector('.msg.intro').getBoundingClientRect();"
                 " return {inL, inR, mL: m.left, mR: m.right}; })()")
        if abs(w["mR"] - w["inR"]) > 1.5 or abs(w["mL"] - w["inL"]) > 1.5:
            fails.append(f"[{state}] the intro is not full-width on the right: {w}")
    d.js("rvSetState('open')")
    d.reload()
    d.wait_idle()
    _wait_js(d, "!!document.querySelector('.msg.intro .body[data-md-rendered] strong')")
    if not d.js("!!document.querySelector('.msg.intro .body[data-md-rendered] strong')"):
        fails.append("after a reload the intro is not rendered from history")
    d.js_await("fetch('/api/reset').then(() => true)")
    d.reload()
    d.wait_idle()
    return fails


# --- FEED: the dictionary, the WDL, the context menu (0.4.1, U3) -----------

def _feed_ready(d: Driver) -> None:
    """FEED is built and answers (`window.__feedReady`, 0.9.2). Early in a run the server is still building it, and a
    lightbox opened then draws "still being built": dict-context-menu found no word in it in every short run."""
    d.wait_until(FEED_READY[1], "FEED built (window.__feedReady)", timeout=60)


def _dict_open(d: Driver, word: str | None = None) -> None:
    _feed_ready(d)
    d.js(DICT_PLAIN[1])
    d.js(f"enterDictMode({json.dumps({'word': word} if word else {})})")
    d.wait_for("#dict-mode.open")
    d.wait_until(DICT_READY[1], "the dictionary's first page", timeout=30)
    _dict_still(d, "the dictionary's first page")


def _dict_page(d: Driver) -> dict:
    return d.js("(() => { const els = Array.from(document.querySelectorAll('#dict-flow .dict-e'));"
                " return {start: DICT.start, fit: DICT.fit, n: els.length,"
                " first: els[0] && els[0].dataset.w, last: els.length ? els[els.length - 1].dataset.w : null,"
                " gl: document.getElementById('dict-gw-l').textContent,"
                " gr: document.getElementById('dict-gw-r').textContent,"
                " next: (document.querySelector('#dict-next .cw') || {}).textContent,"
                " overflowX: document.getElementById('dict-mode').scrollWidth"
                " > document.getElementById('dict-mode').clientWidth + 1}; })()") or {}


#: The dictionary shows the page that starts at entry %d, drawn.
_DICT_AT = "DICT.start === %d && !!document.querySelector('#dict-flow .dict-e')"
#: What a dictionary page is, for `_settle`: where it starts, how many fit, and its entries' frame. A re-pagination
#: after a resize (the panel's slide, then the page's own measure) changes one of these until it is done.
_DICT_SIG = ("[DICT.start, DICT.fit, document.querySelectorAll('#dict-flow .dict-e').length,"
             " document.getElementById('dict-flow').getBoundingClientRect().width]")
#: The page re-paginates 90 ms after the frame's last resize, on a timer; `DICT.relayoutDue` (0.9.2) is true from
#: the resize until that re-layout has drawn (and while it waits on a jump). It replaced a 10-frame settle that had to
#: outlast the timer. In the page: `await` this; it resolves whether the page came to rest within 6 s.
_DICT_STILL_JS = ("(async () => { const until = Date.now() + 6000; while (Date.now() < until) {"
                  " await __uicheck.settle(() => " + _DICT_SIG + ", 6000, 2);"
                  " if (!DICT.relayoutDue) return true;"
                  " await new Promise((r) => setTimeout(r, 30)); } return false; })()")


def _dict_still(d: Driver, what: str) -> None:
    """The dictionary page has stopped moving: no transition, `_DICT_SIG` the same over two frames, and no re-layout
    due (`DICT.relayoutDue`). Two frames are enough for the frame's ResizeObserver to have run and set the flag."""
    _settle(d, what, _DICT_SIG)
    d.wait_until("!DICT.relayoutDue", f"{what}: the re-layout to draw (DICT.relayoutDue)", timeout=8)
    _settle(d, what, _DICT_SIG)


def _right_click(d: Driver, root_sel: str, word: str, *, shift: bool = False) -> dict | None:
    """A real right-click (CDP mouse events) on `word` inside `root_sel`."""
    pos = d.js("(() => { const root = document.querySelector(" + json.dumps(root_sel) + ");"
               " if (!root) return null; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);"
               " const re = new RegExp('\\\\b' + " + json.dumps(word) + " + '\\\\b');"
               " for (let n = w.nextNode(); n; n = w.nextNode()) { const m = re.exec(n.data); if (!m) continue;"
               " const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length);"
               " const b = r.getBoundingClientRect(); if (!b.width || b.top < 0 || b.bottom > innerHeight) continue;"
               " return {x: b.left + b.width / 2, y: b.top + b.height / 2}; } return null; })()")
    if not pos:
        return None
    mods = 8 if shift else 0
    for typ, buttons in (("mousePressed", 2), ("mouseReleased", 0)):
        d.page.send("Input.dispatchMouseEvent", {"type": typ, "x": pos["x"], "y": pos["y"],
                                                 "button": "right", "buttons": buttons,
                                                 "clickCount": 1, "modifiers": mods})
    # The menu opens on contextmenu, or the system menu is left alone (shift). Waiting for it to open is a wait on
    # state; when the caller expects it NOT to open, the 1.5 s this then runs out is that claim's window.
    _wait_js(d, "!document.getElementById('dict-ctx-menu').hidden", 1500)
    _settle(d, "the dictionary menu", "document.getElementById('dict-ctx-menu').innerText")
    return d.js("(() => { const m = document.getElementById('dict-ctx-menu');"
                " return {open: !m.hidden, text: m.innerText}; })()")


def scenario_dict_open_flip(d: Driver) -> list[str]:
    """The launcher in Preferences opens dictionary mode on the stack; the
    page holds whole entries with guide words that match them; → turns to
    the page the foot named and ← comes back to the same page; a resize
    re-paginates without moving the first entry; esc closes the mode."""
    fails: list[str] = []
    _reset(d)
    _feed_ready(d)
    d.js(DICT_PLAIN[1])
    d.click("#ui-btn")
    d.wait_for("#ui-modal:not(.hidden)")
    d.click("#ui-dict-btn")
    d.wait_for("#dict-mode.open")
    d.wait_until(DICT_READY[1], "the dictionary's first page", timeout=30)
    d.wait_idle()
    if d.js("modeTop() && modeTop().name") != "dict":
        fails.append(f"the launcher did not push `dict`: {_names(d)}")
    if not d.js("document.getElementById('ui-modal').classList.contains('hidden')"):
        fails.append("Preferences stayed open over the dictionary")
    if d.js("document.querySelector('#mode-stack .mode-indicator[data-mode=\"dict\"] > img.svg-icon:last-child')"
            "?.dataset.icon") != "feed":
        fails.append("the stack indicator is not the feed icon")
    p0 = _dict_page(d)
    if not p0.get("n"):
        fails.append(f"no entries on the first page: {p0}")
        _reset(d)
        return fails
    if p0["gl"] != p0["first"] or (p0["n"] > 1 and p0["gr"] != p0["last"]):
        fails.append(f"guide words {p0['gl']!r}–{p0['gr']!r} are not the page's first/last "
                     f"{p0['first']!r}–{p0['last']!r}")
    if p0["overflowX"]:
        fails.append("dictionary mode overflows horizontally")
    d.focus("#dict-frame")
    d.key("ArrowRight")
    _wait_js(d, _DICT_AT % (p0["start"] + p0["fit"]))
    p1 = _dict_page(d)
    if p1.get("start") != p0["start"] + p0["fit"] or p1.get("first") != p0.get("next"):
        fails.append(f"→ went to {p1.get('start')} ({p1.get('first')!r}), not "
                     f"{p0['start'] + p0['fit']} ({p0.get('next')!r})")
    d.key("ArrowLeft")
    _wait_js(d, _DICT_AT % p0["start"])
    if _dict_page(d).get("start") != p0["start"]:
        fails.append(f"← did not come back to the first page: {_dict_page(d)}")
    first = _dict_page(d).get("first")
    d.js("rvSetState('open')")
    _dict_still(d, "the dictionary page beside the docked panel")
    after = _dict_page(d)
    if after.get("first") != first:
        fails.append(f"docking the panel moved the page: first {first!r} → {after.get('first')!r}")
    d.js("rvSetState('closed')")
    _dict_still(d, "the dictionary page with the panel closed")
    d.key("Escape")
    d.wait_idle()
    if "dict" in _names(d):
        fails.append("esc did not close dictionary mode")
    _reset(d)
    return fails


#: Waits (up to `ms`) until the dictionary has drawn the CURRENT order, and says whether it did. A new order is
#: fetched, not computed — its group index (`/api/dict/index`), the anchor's position and the page's rows — and
#: `dictViewChanged()` and the sort select's `change` return before any of it lands, so a fixed sleep is a race
#: with the server (it lost about once per full run: the domain/era sub-sort, while the machine was busy).
#: `dictEdge()` stamps the rail with the view's key and its group count once the page for that view is drawn, and
#: `dictViewChanged()` blanks the stamp first, so a stamp that matches the current store is the settled state.
_DICT_SETTLED = ("(async (ms) => { const until = Date.now() + ms; const ok = () => { const st = dictStore();"
                 " const e = document.getElementById('dict-edge');"
                 " return !!st.groups && e.dataset.key === st.key + '|' + st.groups.length && DICT.start != null"
                 " && !!document.querySelector('#dict-flow .dict-e'); };"
                 " while (!ok() && Date.now() < until) await new Promise((r) => setTimeout(r, 50)); return ok(); })")


def scenario_dict_sorts_rail(d: Driver) -> list[str]:
    """Every sort key (and a sub-sort) draws its group headings and a thumb
    index whose tabs are the server's groups; a tab click turns to that
    group's first entry."""
    fails: list[str] = []
    _reset(d)
    _dict_open(d)
    for sort in ("alpha", "length", "domain", "era", "pos", "frequency", "syllables", "added", "origin"):
        r = d.js_await("(async () => { const s = document.getElementById('dict-s1'); s.value = " + json.dumps(sort) + ";"
                       " s.dispatchEvent(new Event('change')); const settled = await " + _DICT_SETTLED + "(15000);"
                       " const st = dictStore(); return {settled, sort: DICT.view.sort, total: st.total,"
                       " groups: (st.groups || []).length, tabs: document.querySelectorAll('#dict-edge .dict-tab[data-off]').length,"
                       " here: document.querySelectorAll('#dict-edge .dict-tab.here').length,"
                       " n: document.querySelectorAll('#dict-flow .dict-e').length}; })()", timeout=25) or {}
        if r.get("sort") != sort or not r.get("n") or not r.get("settled"):
            fails.append(f"sort {sort}: no page drawn for it within 15 s ({r})")
            continue
        if r.get("tabs") != r.get("groups"):
            fails.append(f"sort {sort}: {r.get('tabs')} live tabs for {r.get('groups')} groups")
        if not r.get("here"):
            fails.append(f"sort {sort}: no tab marks the current page")
    r = d.js_await("(async () => { const tabs = document.querySelectorAll('#dict-edge .dict-tab[data-off]');"
                   " const t = tabs[Math.floor(tabs.length / 2)]; t.click(); const until = Date.now() + 15000;"
                   " const ok = () => DICT.start === +t.dataset.off && t.classList.contains('here')"
                   "   && !!document.querySelector('#dict-flow .dict-gh');"
                   " while (!ok() && Date.now() < until) await new Promise((r) => setTimeout(r, 50));"
                   " return {want: +t.dataset.off, got: DICT.start, here: t.classList.contains('here'),"
                   " gh: !!document.querySelector('#dict-flow .dict-gh')}; })()", timeout=20) or {}
    if r.get("want") != r.get("got") or not r.get("here") or not r.get("gh"):
        fails.append(f"a thumb tab did not open its group with a heading: {r}")
    r = d.js_await("(async () => { Object.assign(DICT.view, {sort: 'domain', dir: 'asc', then: 'era', thenDir: 'asc'});"
                   " dictViewChanged(); const settled = await " + _DICT_SETTLED + "(15000);"
                   " return {settled, keys: document.querySelectorAll('#dict-flow .dict-key, #dict-flow .dict-key-n').length,"
                   " d2: document.getElementById('dict-d2').disabled}; })()", timeout=20) or {}
    if not r.get("settled") or not r.get("keys") or r.get("d2"):
        fails.append(f"domain, then era: no margin keys or the sub-sort direction is off: {r}")
    # Both keys of a two-key order show on every entry (0.4.1, U4), so the
    # order is legible: "length, then era" reads "7 · middle eng.".
    r = d.js_await("(async () => { Object.assign(DICT.view, {sort: 'length', dir: 'asc', then: 'era', thenDir: 'asc'});"
                   " dictViewChanged(); const settled = await " + _DICT_SETTLED + "(15000);"
                   " const es = Array.from(document.querySelectorAll('#dict-flow .dict-e'));"
                   " const two = es.filter((e) => e.querySelector('.dict-key .dict-key-sep, .dict-key-n .dict-key-sep'));"
                   " const k = two[0] && (two[0].querySelector('.dict-key, .dict-key-n') || {}).textContent;"
                   " return {settled, n: es.length, two: two.length, k, len: two[0] && two[0].dataset.w.length}; })()",
                   timeout=20) or {}
    if not r.get("settled") or not r.get("n") or r.get("two", 0) < r.get("n", 1) * 0.8 or not str(r.get("k") or "").startswith(str(r.get("len"))):
        fails.append(f"length, then era: the entries do not show both keys: {r}")
    _reset(d)
    return fails


def scenario_dict_paging(d: Driver) -> list[str]:
    """The folio counts entries, so paging forward never makes it go down;
    ← after a jump (no forward history) draws a FULL page measured backwards
    from the anchor, even when the running entries-per-page estimate is far
    too small; ← near the top turns to the first page, full, from entry 1."""
    fails: list[str] = []
    _reset(d)
    _dict_open(d, "lantern")
    seen = []
    d.focus("#dict-frame")
    for _ in range(6):
        seen.append(d.js("(() => { const n = document.querySelector('#dict-folio .num');"
                         " return n ? +n.textContent.replace(/[^0-9]/g, '') : null; })()"))
        d.key("ArrowRight")
        _wait_js(d, "(() => { const n = document.querySelector('#dict-folio .num');"
                    " return !!n && +n.textContent.replace(/[^0-9]/g, '') !== %s; })()" % json.dumps(seen[-1]))
    if None in seen or any(b <= a for a, b in zip(seen, seen[1:])):
        fails.append(f"the folio did not count up while paging forward: {seen}")
    for word in ("gloaming", "zymurgy"):
        r = d.js_await("(async () => { DICT.avg = 4; await dictJumpTo(" + json.dumps(word) + ");"
                       " await " + _DICT_STILL_JS + ";"
                       " await dictPrev();"
                       " await " + _DICT_STILL_JS + ";"
                       " const st = dictStore(), s = DICT.start, f = DICT.fit;"
                       " const roomy = s > 0 && dictFitsAll(st, s - 1, s + f);"
                       " await dictShow(s, {keepBack: true, limit: f});"
                       " return {s, f, roomy}; })()", timeout=25) or {}
        if r.get("roomy"):
            fails.append(f"← after a jump to {word!r} left room for another entry: {r}")
    r = d.js_await("(async () => { await dictShow(3);"
                   " await " + _DICT_STILL_JS + ";"
                   " await dictPrev();"
                   " await " + _DICT_STILL_JS + ";"
                   " return {s: DICT.start, f: DICT.fit}; })()", timeout=20) or {}
    if r.get("s") != 0 or (r.get("f") or 0) <= 3:
        fails.append(f"← near the top did not turn to a full first page: {r}")
    _reset(d)
    return fails


def scenario_dict_search_jump(d: Driver) -> list[str]:
    """`/` and ⌘F focus the search; a query replaces the page with matches;
    Return on an exact word turns to that word's page in the current order
    and selects it; esc clears the search and goes back."""
    fails: list[str] = []
    _reset(d)
    _dict_open(d, "lantern")
    before = _dict_page(d).get("start")
    _cmd_f(d)
    _wait_js(d, "document.activeElement && document.activeElement.id === 'dict-q'", 3000)
    if _active(d) != "#dict-q":
        fails.append(f"⌘F in dictionary mode focused {_active(d)}, not the search")
    d.type_text("twilight")
    _wait_js(d, "DICT.view.q === 'twilight' && !!dictStore().total"
                " && !!document.querySelector('#dict-flow mark, #dict-flow .dict-hw.hit')", 15000)
    r = d.js("(() => ({q: DICT.view.q, total: dictStore().total,"
             " hits: document.querySelectorAll('#dict-flow mark, #dict-flow .dict-hw.hit').length}))()") or {}
    if r.get("q") != "twilight" or not r.get("total") or not r.get("hits"):
        fails.append(f"searching did not show marked matches: {r}")
    d.key("Escape")
    _wait_js(d, "!DICT.view.q && !document.getElementById('dict-q').value && DICT.start === %s" % json.dumps(before),
             15000)
    r = d.js("(() => ({q: DICT.view.q, start: DICT.start, value: document.getElementById('dict-q').value}))()") or {}
    if r.get("q") or r.get("value") or r.get("start") != before:
        fails.append(f"esc in the search did not clear it and go back: {r} (was at {before})")
    d.focus("#dict-q")
    d.type_text("gloaming")
    d.key("Enter")
    _wait_js(d, "!DICT.view.q && DICT.sel === 'gloaming'"
                " && !!document.querySelector('#dict-flow .dict-e[data-w=\"gloaming\"]')", 15000)
    r = d.js("(() => ({q: DICT.view.q, sel: DICT.sel,"
             " on: !!document.querySelector('#dict-flow .dict-e[data-w=\"gloaming\"]')}))()") or {}
    if r.get("q") or r.get("sel") != "gloaming" or not r.get("on"):
        fails.append(f"Return on an exact word did not turn to its page: {r}")
    # Two quick jumps: the first word's position is held back, so its answer
    # arrives last. The second jump superseded it, so the page ends there.
    r = d.js_await("(async () => { const f0 = window.fetch;"
                   " window.fetch = (u, ...a) => (String(u).includes('/api/dict/position')"
                   " && String(u).includes('word=zymurgy'))"
                   # The 700 ms is the fault this injects (a slow answer to the first jump), not a wait.
                   " ? new Promise((res) => setTimeout(res, 700)).then(() => f0(u, ...a)) : f0(u, ...a);"
                   " try { await Promise.all([dictJumpTo('zymurgy'), dictJumpTo('lantern')]); }"
                   " finally { window.fetch = f0; }"
                   " await " + _DICT_STILL_JS + ";"
                   " await __uicheck.settle(() => DICT.sel, 6000, 2);"
                   " return {sel: DICT.sel,"
                   " on: !!document.querySelector('#dict-flow .dict-e[data-w=\"lantern\"]')}; })()",
                   timeout=20) or {}
    if r.get("sel") != "lantern" or not r.get("on"):
        fails.append(f"a slow first jump overtook the jump after it: {r}")
    # A re-layout that comes due while a jump fetches its page waits for the jump (0.9.2). It used to draw the old
    # page over the jump's, and the jump then selected a word not on the page (dict-context-menu at de@1512x982@2
    # in the 0.9.0 sweep: "sel candlelight, on False"). The re-layout is fired as the jump's first page fetch leaves.
    r = d.js_await("(async () => { const f0 = window.fetch; let armed = true;"
                   " window.fetch = (u, ...a) => { if (armed && String(u).includes('/api/dict/entries')) {"
                   " armed = false; setTimeout(() => dictRelayout(), 0);"
                   # The 200 ms is the fault this injects (a slow page under the jump), not a wait.
                   " return new Promise((res) => setTimeout(res, 200)).then(() => f0(u, ...a)); }"
                   " return f0(u, ...a); };"
                   " try { await dictJumpTo('candlelight'); } finally { window.fetch = f0; }"
                   " const still = await " + _DICT_STILL_JS + ";"
                   " return {still, sel: DICT.sel,"
                   " on: !!document.querySelector('#dict-flow .dict-e[data-w=\"candlelight\"]')}; })()",
                   timeout=20) or {}
    if not r.get("still") or r.get("sel") != "candlelight" or not r.get("on"):
        fails.append(f"a re-layout during a jump drew the old page over it: {r}")
    _reset(d)
    return fails


def scenario_dict_wdl_a11y(d: Driver) -> list[str]:
    """The word data lightbox is a proper dialog: named, the background out
    of the tree and the tab order, focus in on open, Tab wraps, esc closes
    it (and only it), focus goes back to the page it came from."""
    fails: list[str] = []
    _reset(d)
    _dict_open(d, "lantern")
    d.focus("#dict-frame")
    d.js("(() => { const e = document.querySelector('#dict-flow .dict-e[data-w=\"lantern\"]')"
         " || document.querySelector('#dict-flow .dict-e');"
         " e.dispatchEvent(new MouseEvent('dblclick', {bubbles: true})); return true; })()")
    d.wait_for("#wdl-modal:not(.hidden)")
    d.wait_until(WDL_READY[1], "the lightbox's plate", timeout=30)
    d.wait_idle()
    if d.js("document.getElementById('wdl-modal').getAttribute('aria-hidden')") != "false":
        fails.append("#wdl-modal: aria-hidden is not 'false' while it is open")
    if not _focus_inside(d, "#wdl-modal"):
        fails.append(f"#wdl-modal: focus stayed on {_active(d)} when it opened")
    fails += _ax_dialog(d, "#wdl-modal")
    left = []
    for i in range(30):
        d.key("Tab")
        if not _focus_inside(d, "#wdl-modal"):
            left.append(f"Tab {i + 1} → {_active(d)}")
    for i in range(8):
        _shift_tab(d)
        if not _focus_inside(d, "#wdl-modal"):
            left.append(f"shift-Tab {i + 1} → {_active(d)}")
    if left:
        fails.append(f"#wdl-modal: focus left the dialog: {left[:5]}")
    d.key("Escape")
    d.wait_gone("#wdl-modal:not(.hidden)")
    d.wait_idle()
    if "dict" not in _names(d):
        fails.append("esc on the lightbox also closed dictionary mode under it")
    if _active(d) != "#dict-frame":
        fails.append(f"closing the lightbox left focus on {_active(d)}, not the page")
    if d.js("document.querySelectorAll('[data-modal-inert]').length"):
        fails.append("the background is still inert after the lightbox closed")
    _reset(d)
    return fails


#: The lightbox has drawn the plate of headword %s, neighbours and all (`wdlRender` sets `WDL.nb` to null as it
#: paints and fills it last); spliced with `% "word"`. WDL_READY alone is true of the plate already showing.
_WDL_HW = "(document.getElementById('wdl-hw') || {}).textContent === '%s' && !!WDL.nb"


def scenario_dict_wdl_walk(d: Driver) -> list[str]:
    """Every word in the plate walks it; the walk is kept (trail + back);
    ←/→ step through the current order; a form resolves to its headword;
    a word FEED lacks gets the not-found plate with where it would fall;
    "show on its page" turns the dictionary to the word."""
    fails: list[str] = []
    _reset(d)
    _dict_open(d)
    d.js("wdlOpen('gloaming', {fromDict: true})")
    d.wait_for("#wdl-modal:not(.hidden)")
    d.wait_until(WDL_READY[1], "the lightbox's plate")
    # WDL_READY is true of the plate already showing, so each step below waits for the plate it asked for.
    d.wait_until(_WDL_HW % "gloaming" + " && !!document.querySelector('#wdl-scroll .wdl-w[data-go=\"twilight\"]')",
                 "gloaming's plate with its synonym twilight")
    d.click("#wdl-scroll .wdl-w[data-go=\"twilight\"]")
    _wait_js(d, _WDL_HW % "twilight" + " && WDL.stack.length === 2")
    r = d.js("(() => ({hw: document.getElementById('wdl-hw').textContent, stack: WDL.stack.slice(),"
             " crumbs: document.querySelectorAll('#wdl-trail [data-trail]').length,"
             " back: !document.getElementById('wdl-back').disabled}))()") or {}
    if r.get("hw") != "twilight" or r.get("stack") != ["gloaming", "twilight"] or not r.get("crumbs") or not r.get("back"):
        fails.append(f"clicking a synonym did not walk the plate: {r}")
    d.click("#wdl-back")
    _wait_js(d, _WDL_HW % "gloaming")
    if d.js("document.getElementById('wdl-hw').textContent") != "gloaming":
        fails.append("back did not return to gloaming")
    nxt = d.js("WDL.nb && WDL.nb.next")
    d.focus("#wdl-scroll")
    d.key("ArrowRight")
    if nxt:
        _wait_js(d, _WDL_HW % nxt)
    if not nxt or d.js("document.getElementById('wdl-hw').textContent") != nxt:
        fails.append(f"→ did not step to the next entry {nxt!r}")
    d.js("wdlNav('gloamings')")
    _wait_js(d, _WDL_HW % "gloaming" + " && ((document.querySelector('.wdl-matched') || {}).textContent || '')"
                ".includes('gloamings')")
    r = d.js("(() => ({hw: document.getElementById('wdl-hw').textContent,"
             " note: (document.querySelector('.wdl-matched') || {}).textContent || ''}))()") or {}
    if r.get("hw") != "gloaming" or "gloamings" not in r.get("note", ""):
        fails.append(f"a form did not resolve to its headword with a note: {r}")
    d.js("wdlNav('glomrify')")
    _wait_js(d, "!!document.querySelector('.wdl-hw.missing') && !!WDL.nb"
                " && ((document.getElementById('wdl-where') || {}).textContent || '').includes('glom')")
    r = d.js("(() => ({missing: !!document.querySelector('.wdl-hw.missing'),"
             " where: (document.getElementById('wdl-where') || {}).textContent || ''}))()") or {}
    # the sentence is translated; the neighbouring words (glom…) are not
    if not r.get("missing") or "glom" not in r.get("where", ""):
        fails.append(f"the not-found plate did not say where it would fall: {r}")
    d.js("wdlNav('lantern')")
    d.wait_until(_WDL_HW % "lantern" + " && !!document.getElementById('wdl-show')", "lantern's plate")
    d.click("#wdl-show")
    _wait_js(d, "!wdlIsOpen() && DICT.sel === 'lantern'"
                " && !!document.querySelector('#dict-flow .dict-e[data-w=\"lantern\"]')", 15000)
    r = d.js("(() => ({wdl: wdlIsOpen(), top: modeTop() && modeTop().name, sel: DICT.sel,"
             " on: !!document.querySelector('#dict-flow .dict-e[data-w=\"lantern\"]')}))()") or {}
    if r.get("wdl") or r.get("top") != "dict" or r.get("sel") != "lantern" or not r.get("on"):
        fails.append(f"show on its page did not turn the dictionary to the word: {r}")
    _reset(d)
    return fails


def scenario_dict_context_menu(d: Driver) -> list[str]:
    """Right-click on a word: the dictionary-entry menu (read face → WDL over
    it; dictionary → turns to the word; WDL → walks there). Right-click with
    shift, or off any word, leaves the system menu alone."""
    fails: list[str] = []
    _reset(d)
    _feed_ready(d)
    d.js(f"openReadEdit('{DOC}', {{size:'full', face:'read'}})")
    d.wait_for("#review-mode.open")
    d.wait_idle()
    m = _right_click(d, "#review-body", "paragraph")
    if not m or not m.get("open") or "paragraph" not in m.get("text", ""):
        fails.append(f"no dictionary menu on a word in the read face: {m}")
    else:
        d.click("#dict-ctx-menu .ctx-item[data-act=\"entry\"]")
        d.wait_for("#wdl-modal:not(.hidden)")
        d.wait_until(WDL_READY[1], "the lightbox's plate", timeout=30)
        # The plate that is drawn, neighbours and all, before a word inside it is looked for (0.9, U1: seen to
        # find no word in a plate still being painted, on the old harness too).
        _wait_js(d, _WDL_HW % "paragraph")
        _settle(d, "the paragraph plate", "document.getElementById('wdl-scroll').innerHTML")
        if d.js("document.getElementById('wdl-hw').textContent") != "paragraph":
            fails.append("the menu did not open the lightbox on the word")
        if d.js("modeTop() && modeTop().name") != "readedit":
            fails.append("the lightbox changed the mode stack under it")
        m = _right_click(d, "#wdl-scroll .wdl-def", "text")
        if m and m.get("open"):
            d.click("#dict-ctx-menu .ctx-item[data-act=\"entry\"]")
            _wait_js(d, "WDL.stack.slice(-1)[0] === 'text' && !!WDL.nb")
            if d.js("WDL.stack.slice(-1)[0]") != "text":
                fails.append("the menu inside the lightbox did not walk it")
        else:
            fails.append(f"no dictionary menu on a word inside the lightbox: {m}")
        d.js("wdlClose()")
    m = _right_click(d, "#review-body", "paragraph", shift=True)
    if m and m.get("open"):
        fails.append("shift-right-click opened the dictionary menu instead of the system one")
    off = d.js("(() => { const b = document.getElementById('review-body').getBoundingClientRect();"
               " return {x: b.right - 6, y: b.bottom - 6}; })()")
    for typ, buttons in (("mousePressed", 2), ("mouseReleased", 0)):
        d.page.send("Input.dispatchMouseEvent", {"type": typ, "x": off["x"], "y": off["y"],
                                                 "button": "right", "buttons": buttons, "clickCount": 1})
    # A negative: the menu must NOT open. There is no state to wait for; 300 ms is the window in which an
    # opening menu (it opens on the contextmenu event itself) would have shown.
    _hold(d, 300)
    if d.js("!document.getElementById('dict-ctx-menu').hidden"):
        fails.append("a right-click off any word opened the dictionary menu")
    d.js("dictCtxClose()")
    _reset(d)
    _dict_open(d, "lambent")
    m = _right_click(d, "#dict-flow .dict-e[data-w=\"lambent\"]", "candlelight")
    if not m or not m.get("open"):
        fails.append(f"no dictionary menu on a word in the dictionary: {m} "
                     f"(page {_dict_page(d)}, rv {_rv(d)})")
    else:
        d.click("#dict-ctx-menu .ctx-item[data-act=\"entry\"]")
        _wait_js(d, "DICT.sel === 'candlelight' && !wdlIsOpen()"
                    " && !!document.querySelector('#dict-flow .dict-e[data-w=\"candlelight\"]')", 15000)
        r = d.js("(() => ({sel: DICT.sel, on: !!document.querySelector('#dict-flow .dict-e[data-w=\"candlelight\"]'),"
                 " wdl: wdlIsOpen()}))()") or {}
        if r.get("sel") != "candlelight" or not r.get("on") or r.get("wdl"):
            fails.append(f"the menu in the dictionary did not turn to the word: {r}")
    _reset(d)
    return fails


# ---------------------------------------------------------------------------
# The Canon round (0.4.3): catalogs, the cosm viewer, lenses, the spec viewer
# ---------------------------------------------------------------------------

def _dblclick(d: Driver, sel: str) -> bool:
    return bool(d.js("(() => { const el = document.querySelector(%s); if (!el) return false;"
                     " el.dispatchEvent(new MouseEvent('dblclick', {bubbles: true}));"
                     " return true; })()" % json.dumps(sel)))


def scenario_canon_open_catalog(d: Driver) -> list[str]:
    """Canon → a volume → its tiles say what they are (the catalog wears the
    cosm glyph and a "catalog" tag, a Holotype folder a "holotype" tag, a
    text with an EMF twin the twin chip) → double-click canon.cosm → the cosm
    viewer, on top of Canon, showing the volume's catalog."""
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js_await("enterCanonMode().then(() => true)")
    vol = f'#cn-store-grid .cn-tile[data-key="box:{CANON_VOLUME}"]'
    d.wait_for(vol)
    _dblclick(d, vol)
    cat = f'#cn-store-grid .cn-tile[data-key="{CANON_VOLUME}::canon.cosm"]'
    try:
        d.wait_for(cat)
    except StepError:
        fails.append("double-clicking the volume did not show its canon.cosm tile")
        _reset(d)
        return fails
    tiles = d.js("(() => { const q = (k) => document.querySelector("
                 "'#cn-store-grid .cn-tile[data-key=\"' + k + '\"]');"
                 f" const c = q('{CANON_VOLUME}::canon.cosm'), h = q('{CANON_VOLUME}::{HOLOTYPE}'),"
                 f" t = q('{CANON_VOLUME}::notes.md');"
                 " return {catTag: c && !!c.querySelector('.cn-tag'),"
                 " catIcon: c && (c.querySelector('.cn-tile-icon > img') || {}).src || '',"
                 " holoTag: h && !!h.querySelector('.cn-tag'),"
                 " emf: t && !!t.querySelector('.cn-emf'),"
                 " noTwinTile: !q('" + CANON_VOLUME + "::notes.md.cosm')}; })()")
    if not tiles.get("catTag") or "cosm" not in tiles.get("catIcon", ""):
        fails.append(f"the catalog tile has no cosm glyph / catalog tag: {tiles}")
    if not tiles.get("holoTag"):
        fails.append(f"the Holotype folder has no holotype tag: {tiles}")
    if not tiles.get("emf") or not tiles.get("noTwinTile"):
        fails.append(f"the EMF twin is not hidden behind its text with a chip: {tiles}")
    _dblclick(d, cat)
    try:
        d.wait_for("#cosm-mode.open")
        d.wait_until(COSM_READY[1], "the cosm viewer's volume", timeout=30)
    except StepError:
        fails.append("double-clicking canon.cosm did not open the cosm viewer")
        _reset(d)
        return fails
    d.wait_idle()
    st = d.js("(() => ({top: modeTop() && modeTop().name,"
              " decl: document.getElementById('cosm-decl').textContent,"
              " title: document.getElementById('cosm-title').textContent,"
              " cards: document.querySelectorAll('#cosm-body .cosm-card').length,"
              " paths: document.querySelectorAll('#cosm-body a.cosm-path').length}))()")
    if st.get("top") != "cosm":
        fails.append(f"the cosm viewer is not the top mode: {st}")
    if st.get("decl") != "canon/1" or st.get("title") != CANON_VOLUME:
        fails.append(f"the viewer is not showing the volume's catalog: {st}")
    if st.get("cards", 0) < 2 or not st.get("paths"):
        fails.append(f"the catalog's items or their path links are missing: {st}")
    mine = _mine(d, resident)
    if mine != ["cosm", "canon"]:
        fails.append(f"stack is {mine}, expected the viewer over canon: ['cosm', 'canon']")
    _reset(d)
    return fails


def scenario_cosm_lens(d: Driver) -> list[str]:
    """The viewer → a lens → merirmaid, read only, with a lens picker that
    redraws in place → shift-click a node → "show item" → back in the viewer
    (the diagram closed) with that item's card flashed and on screen."""
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js_await(f"enterCosmMode('{HOLOTYPE}').then(() => true)")
    d.wait_until(COSM_READY[1], "the cosm viewer's volume", timeout=30)
    lenses = d.js("Array.from(document.getElementById('cosm-lens').options).map((o) => o.value)"
                  ".filter(Boolean)")
    if "map" not in (lenses or []):
        fails.append(f"the lens picker does not offer the map lens: {lenses}")
        _reset(d)
        return fails
    d.js("(() => { const s = document.getElementById('cosm-lens'); s.value = 'map';"
         " s.dispatchEvent(new Event('change', {bubbles: true})); return true; })()")
    drawn = ("(async () => { for (let i = 0; i < 200 && !document.querySelector("
             "'#merirmaid-body g.pele-node'); i++) await new Promise((r) => setTimeout(r, 50));"
             " return document.querySelectorAll('#merirmaid-body g.pele-node').length; })()")
    if not d.js_await(drawn):
        fails.append("the map lens drew no nodes in merirmaid")
        _reset(d)
        return fails
    st = d.js("(() => ({top: modeTop() && modeTop().name,"
              " picker: !document.getElementById('mm-lens').hidden,"
              " lens: document.getElementById('mm-lens').value,"
              " mirror: document.getElementById('merirmaid-mode').classList.contains('mm-face-mirror')}))()")
    if st.get("top") != "merirmaid" or not st.get("picker") or st.get("lens") != "map":
        fails.append(f"merirmaid did not open on the lens with its picker: {st}")
    if not st.get("mirror"):
        fails.append("the lens is not shown read-only (mirror face)")
    # Switch lenses in place: the picker redraws, the stack does not grow.
    d.js("(() => { const s = document.getElementById('mm-lens'); s.value = 'tree';"
         " s.dispatchEvent(new Event('change', {bubbles: true})); return true; })()")
    _wait_js(d, "MM_CURRENT && MM_CURRENT.lens && MM_CURRENT.lens.lens === 'tree'"
                " && !!document.querySelector('#merirmaid-body g.pele-node')")
    sw = d.js("(() => ({lens: MM_CURRENT && MM_CURRENT.lens && MM_CURRENT.lens.lens,"
              " crumbs: document.getElementById('mm-crumbs').textContent,"
              " stack: MODE_STACK.filter((e) => e.name === 'merirmaid').length}))()")
    if sw.get("lens") != "tree" or "tree" not in (sw.get("crumbs") or "") or sw.get("stack") != 1:
        fails.append(f"switching to the tree lens did not redraw in place: {sw}")
    node = d.js("(() => { const nm = (MM_CURRENT && MM_CURRENT.nodeMap) || {};"
                " for (const g of document.querySelectorAll('#merirmaid-body g.pele-node')) {"
                " const id = mmNodeId(g); if (nm[id] && nm[id].id) {"
                " const b = g.getBoundingClientRect();"
                " g.dispatchEvent(new MouseEvent('click', {bubbles: true, shiftKey: true,"
                " clientX: b.left + b.width / 2, clientY: b.top + b.height / 2}));"
                " return nm[id].id; } } return null; })()")
    if not node:
        fails.append("no lens node resolves through node_map to an item")
        _reset(d)
        return fails
    if not d.exists('#mm-node-menu:not(.hidden) .ctx-item[data-act="lens-show"]'):
        fails.append("the node menu on a lens node has no \"show item\"")
        _reset(d)
        return fails
    d.click('#mm-node-menu .ctx-item[data-act="lens-show"]')
    card_js = ("document.querySelector('#cosm-body .cosm-card[data-key=\"' + CSS.escape(%s) + '\"]')"
               % json.dumps(node))
    _wait_js(d, "modeTop() && modeTop().name === 'cosm' && !MODE_STACK.some((e) => e.name === 'merirmaid')"
                " && !!" + card_js)
    _settle(d, "the item's card scrolled to", "(() => { const c = " + card_js + ";"
            " return c ? c.getBoundingClientRect().top : null; })()")
    back = d.js("(() => { const c = document.querySelector('#cosm-body .cosm-card[data-key=\"'"
                " + CSS.escape(%s) + '\"]'); const body = document.getElementById('cosm-body');"
                " const b = c && c.getBoundingClientRect(), br = body.getBoundingClientRect();"
                " return {top: modeTop() && modeTop().name,"
                " mm: MODE_STACK.some((e) => e.name === 'merirmaid'),"
                " card: !!c, flashed: !!c && (c.classList.contains('cosm-flash')"
                " || document.activeElement === c),"
                " inView: !!c && b.top >= br.top - 2 && b.top < br.bottom}; })()" % json.dumps(node))
    if back.get("top") != "cosm" or back.get("mm"):
        fails.append(f"\"show item\" did not come back to the viewer and close the diagram: {back}")
    if not (back.get("card") and back.get("flashed") and back.get("inView")):
        fails.append(f"the item's card ({node}) was not scrolled to and flashed: {back}")
    if _mine(d, resident) != ["cosm"]:
        fails.append(f"stack after \"show item\" is {_mine(d, resident)}, expected ['cosm']")
    _reset(d)
    return fails


def scenario_docs_contents(d: Driver) -> list[str]:
    """The spec in the docs viewer (0.4.3's cosmspec-contents, re-pointed):
    the badge names the document's edition (0.5.4: "<name> · edition
    <edition>"), headings carry `docs-sec-…` ids, "section 18.4" links while
    "§2.5", "P.7" and "its section N" do not (they name other documents'
    sections, since 0.5.4 at their own cosmoes.org homes), the contents list
    jumps (the heading lands at the top) and the back pill returns. Then
    what is new in 0.4.4: a term's popover (esc closes it first, focus goes
    back to the link), the density control (to atem on the section you were
    reading, remembered, the arrow keys, an outline row back to short),
    both launchers in the ui window (the help button is the home screen's
    too), "about this format" from the cosm viewer, and one viewer switching
    documents (the help center's ids and contents replace the spec's)."""
    fails: list[str] = []
    _reset(d)
    d.js("(() => { try { localStorage.removeItem('enough.docs.density.macrocosm-oes');"
         " localStorage.removeItem('enough.docs.density.help-center'); } catch (e) {} return true; })()")
    _docs_open(d, "macrocosm-oes")
    g = d.js("(() => ({badge: document.getElementById('docs-badge').textContent,"
             " sec: !!document.getElementById('docs-sec-18-4'),"
             " toc: document.querySelectorAll('#docs-toc a').length,"
             " xref: document.querySelectorAll('#docs-body a.ref-xref').length,"
             # 0.5.4: §, README § and P.N name other documents' sections (Comprise OES at its own home): none links.
             " other: Array.from(document.querySelectorAll('#docs-body a.ref-xref'))"
             ".filter((a) => /^(§|P\\.)/.test(a.textContent.replace(/^README\\s+/, ''))).length,"
             " its: Array.from(document.querySelectorAll('#docs-body a.ref-xref'))"
             ".filter((a) => a.previousSibling && a.previousSibling.nodeType === 3"
             " && /\\bits\\s*$/i.test(a.previousSibling.textContent)).length,"
             " bad: Array.from(document.querySelectorAll('#docs-body a.ref-xref'))"
             ".filter((a) => !document.getElementById(a.dataset.target)).length,"
             " comments: Array.from(document.querySelectorAll('#docs-body p')).filter((p) => {"
             " const c = p.cloneNode(true); c.querySelectorAll('code').forEach((x) => x.remove());"
             " return /<!--/.test(c.textContent); }).length}))()")
    # 0.5.4: "<name> · edition <edition>" (the edition is a field; no "v"), in the UI language's words.
    edition = d.js("t('docs.badge.edition', '{name} · edition {edition}')").split("{name}", 1)[1]
    want = re.escape(edition).replace(re.escape("{edition}"), r"\d+\.\d+\.\d+") + "$"
    if not re.search(want, g.get("badge") or ""):
        fails.append(f"the badge does not carry the document's edition: {g.get('badge')!r}")
    if not g.get("sec") or g.get("toc", 0) < 20:
        fails.append(f"headings/contents not built: {g}")
    if not g.get("xref") or g.get("bad"):
        fails.append(f"section references: {g.get('xref')} linked, {g.get('bad')} dangling")
    if g.get("other") or g.get("its"):
        fails.append(f"{g.get('other')} §/README §/P.N reference(s) linked (they name other documents' sections), "
                     f"{g.get('its')} \"its section N\" linked (another document's)")
    if g.get("comments"):
        fails.append(f"{g['comments']} paragraph(s) show an HTML comment (an atem/term marker)")
    for ui, txt in ((1, 1), (1.2, 1.3)):
        _scales(d, ui, txt)
        d.js("docsTocToggle(true)")
        j = d.js("(() => { const body = document.getElementById('docs-body');"
                 " body.scrollTop = 0;"
                 " const a = document.querySelector('#docs-toc a[data-target=\"docs-sec-18-4\"]')"
                 " || document.querySelectorAll('#docs-toc a')[30];"
                 " a.click(); const h = document.getElementById(a.dataset.target);"
                 " const off = h.getBoundingClientRect().top - body.getBoundingClientRect().top;"
                 " docsTocToggle(true);"
                 " return {off, back: !document.getElementById('docs-back').hidden,"
                 " cur: document.querySelector('#docs-toc a.current')?.dataset.target,"
                 " want: a.dataset.target}; })()")
        if not (0 <= j["off"] <= 40):
            fails.append(f"[ui {ui}/text {txt}] a contents jump put the heading "
                         f"{j['off']:.0f}px from the top of the frame")
        if j["cur"] != j["want"]:
            fails.append(f"[ui {ui}/text {txt}] the contents list marks {j['cur']}, not {j['want']}")
        if not j["back"]:
            fails.append(f"[ui {ui}/text {txt}] no way back after a jump")
        d.click("#docs-back")
        if d.js("document.getElementById('docs-body').scrollTop") > 2:
            fails.append(f"[ui {ui}/text {txt}] 'back' did not return to the top")
    _scales(d, 1, 1)

    # A term link opens the term's card at the fabula (U1's popover was the
    # stand-in); the back pill returns to the link (docs-term-roundtrip has
    # the rest).
    d.js("refJump('docs-sec-18-4', DOCS_CTX)")
    _wait_js(d, "!!document.getElementById('docs-sec-18-4')")
    _settle(d, "the jump to §18.4", _TOP_OF % "'docs-sec-18-4'")
    t = d.js("(() => { const a = document.getElementById('docs-sec-18-4').closest('.docs-sec')"
             ".querySelector('a.docs-term'); if (!a) return null; a.focus(); a.click();"
             " return a.dataset.term; })()")
    if not t:
        fails.append("§18.4 has no term link")
    elif not _wait_js(d, "DOCS.density === 'fabula' && document.activeElement"
                         " && document.activeElement.dataset.key === %s" % json.dumps(t)):
        fails.append(f"the term link did not open {t}'s card (focus on {_active(d)})")
    else:
        d.click("#docs-back")
        if not _wait_js(d, "DOCS.density === 'short' && document.activeElement"
                           " && document.activeElement.classList.contains('docs-term')"):
            fails.append(f"back from the card left focus on {_active(d)}, not the term link")
        if not d.js(_DOCS_OPEN):
            fails.append("back from the card closed the viewer")

    # The density control: atem keeps your place and is remembered.
    d.js("document.activeElement && document.activeElement.blur()")
    d.click('#docs-density [data-density="atem"]')
    ok = _wait_js(d, "!!document.querySelector('#docs-body .docs-outline .docs-ol-row')")
    a = d.js("(() => ({density: DOCS.density,"
             " cur: document.querySelector('#docs-body .docs-ol-row.current')?.dataset.go,"
             " sections: document.querySelectorAll('#docs-body .docs-sec').length,"
             " gloss: document.querySelectorAll('#docs-body .docs-gloss dt').length,"
             " rmini: document.querySelectorAll('#docs-body .docs-rmini').length,"
             " checked: document.querySelector('#docs-density [aria-checked=\"true\"]')?.dataset.density,"
             " kept: localStorage.getItem('enough.docs.density.macrocosm-oes')}))()")
    if not ok or a["density"] != "atem" or a["sections"]:
        fails.append(f"atem did not draw the outline: {a}")
    elif a["cur"] != "S:section/18.4":
        fails.append(f"atem marks {a['cur']!r}, not the section being read (S:section/18.4)")
    if a.get("checked") != "atem" or a.get("kept") != "atem":
        fails.append(f"the control/memory disagree with the density: {a}")
    if not a.get("gloss") or not a.get("rmini"):
        fails.append(f"atem lacks the glossary or the reference one-liners: {a}")
    # Arrow keys move the radio group's choice.
    d.focus('#docs-density [data-density="atem"]')
    d.key("ArrowRight")
    if not _wait_js(d, "DOCS.density === 'short' && !!document.querySelector('#docs-body .docs-sec h2[id]')"):
        fails.append(f"ArrowRight in the density control left it at {d.js('DOCS.density')!r}")
    elif d.js("document.activeElement && document.activeElement.dataset.density") != "short":
        fails.append(f"after ArrowRight focus is on {_active(d)}, not the short segment")
    # An outline row opens its section at short.
    d.js("docsSetDensity('atem')")
    _wait_js(d, "!!document.querySelector('#docs-body .docs-outline .docs-ol-row')")
    d.js("document.querySelector('#docs-body .docs-ol-row[data-go=\"S:section/18.2\"]').click()")
    if not _wait_js(d, "DOCS.density === 'short' && !!document.getElementById('docs-sec-18-2')"):
        fails.append("an outline row did not open its section at short")
    else:
        off = d.js("document.getElementById('docs-sec-18-2').getBoundingClientRect().top"
                   " - document.getElementById('docs-body').getBoundingClientRect().top")
        if not (0 <= off <= 40):
            fails.append(f"the outline row landed §18.2 {off:.0f}px from the top")

    # Both launchers (the help button is the home screen's too).
    _reset(d)
    d.js("openUIModal()")
    d.wait_for("#ui-modal:not(.hidden)")
    d.click("#ui-cosmspec-btn")
    if not _wait_js(d, "DOCS.data && DOCS.data.doc === 'macrocosm-oes'"
                       " && !!document.getElementById('docs-sec-18-4')"):
        fails.append("the MacroCOSM button did not open the spec in the docs viewer")
    d.js("openUIModal()")
    d.wait_for("#ui-modal:not(.hidden)")
    d.click("#ui-help-center-btn")
    if not _wait_js(d, "DOCS.data && DOCS.data.doc === 'help-center' && DOCS.density === 'short'"
                       " && !!document.getElementById('docs-sec-1')"):
        fails.append("the help button did not open the help center at short")
    # One viewer, two documents: the help center's ids replace the spec's.
    h = d.js("(() => ({toc: document.querySelectorAll('#docs-toc a').length,"
             " spec: !!document.querySelector('#docs-body [id^=\"docs-comprise\"]'),"
             " icon: document.getElementById('docs-icon').dataset.icon,"
             " stack: (modeTop() || {}).icon}))()")
    if h["toc"] < 10 or h["spec"] or h["icon"] != "hxc" or h["stack"] != "hxc":
        fails.append(f"switching to the help center left the spec behind: {h}")
    # "about this format" from the cosm viewer lands on the MiniCOSM's section.
    _reset(d)
    d.js(f"enterCosmMode('{EMF_TEXT}.cosm')")
    d.wait_for("#cosm-mode.open")
    d.wait_until(COSM_READY[1], "the cosm viewer's volume", timeout=30)
    d.click("#cosm-about-btn")
    if not _wait_js(d, "DOCS.data && DOCS.data.doc === 'macrocosm-oes' && DOCS.density === 'short'"
                       " && !!document.getElementById('docs-sec-18-4')"):
        fails.append("about this format did not open the spec at short")
    else:
        _settle(d, "the spec's jump to §18.4", _TOP_OF % "'docs-sec-18-4'")
        off = d.js("document.getElementById('docs-sec-18-4').getBoundingClientRect().top"
                   " - document.getElementById('docs-body').getBoundingClientRect().top")
        if not (0 <= off <= 40):
            fails.append(f"about this format landed §18.4 {off:.0f}px from the top")
    d.js("(() => { try { localStorage.removeItem('enough.docs.density.macrocosm-oes'); } catch (e) {}"
         " return true; })()")
    _reset(d)
    return fails


# ---------------------------------------------------------------------------
# 0.4.4 (U2): the docs viewer's fabula density — prism cards, live examples,
# the local graph
# ---------------------------------------------------------------------------

#: Where the element with id %s sits in the docs frame (and how far the frame is scrolled), for `_settle` after a
#: jump: a smooth scroll moves it every frame until it lands.
_TOP_OF = ("(() => { const h = document.getElementById(%s), b = document.getElementById('docs-body');"
           " return h && b ? [h.getBoundingClientRect().top, b.scrollTop] : null; })()")
#: The same for the card of key %s.
_CARD_TOP = ("(() => { const c = document.querySelector('#docs-body .cosm-card[data-key=\"' + CSS.escape(%s) + '\"]');"
             " return c ? [c.getBoundingClientRect().top, document.getElementById('docs-body').scrollTop,"
             " document.activeElement === c] : null; })()")
_IN_VIEW = ("(() => { const c = document.querySelector('#docs-body .cosm-card[data-key=\"' + CSS.escape(%s)"
            " + '\"]'); if (!c) return null; const b = document.getElementById('docs-body')"
            ".getBoundingClientRect(), r = c.getBoundingClientRect();"
            " return {top: r.top - b.top, focused: document.activeElement === c,"
            " atem: c.firstElementChild && c.firstElementChild.classList.contains('docs-prism-atem')"
            " ? c.firstElementChild.textContent : null,"
            " crumb: Array.from(c.querySelectorAll('.docs-crumb a[data-short]')).map((a) => a.dataset.short)}; })()")


def scenario_docs_specs(d: Driver) -> list[str]:
    """0.5.0 (lane X2): the three specifications share one chrome. Each opens
    from its item in the ui window's MacroCOSM menu (the button opens the
    menu with focus on its first item; esc closes the menu, not the window,
    and gives focus back to the button) at short,
    with its icon in the toolbar and on the mode stack, its own stack title,
    the toolbar's "specification", the badge "<title> · edition <edition>" (0.5.4) with a
    title saying where the text came from, and the
    English-only note in a translated UI (none in English). At short its
    headings carry unique ids, its section references link and none
    dangles, and its terms are links wherever the volume mentions one (Ascribe's
    0.5.4 edition defines two glossary terms nobody uses); at atem the outline holds every
    section but the title and the glossary every term; at fabula its cards
    draw."""
    fails: list[str] = []
    _reset(d)
    forget = ("(() => { try { ['macrocosm-oes', 'thym', 'ascribe', 'comprise-oes'].forEach((k) =>"
              " localStorage.removeItem('enough.docs.density.' + k)); } catch (e) {} return true; })()")
    d.js(forget)
    english = d.js("I18N.lang") == "en"
    # 0.5.4: four specifications; the badge is "<name> · edition <edition>" (names carry no number, the edition is a
    # field, never a "v"), its title says where the text came from. The edition is the catalog's (docs/specs.json or
    # a synced state.json), so the pattern is a version shape, not a number.
    edition = r" · " + d.js("t('docs.badge.edition', '{name} · edition {edition}')").split(" · ", 1)[1] \
        .replace("{edition}", r"\d+\.\d+\.\d+") + "$"
    specs = (("macrocosm-oes", "ui-cosmspec-btn", "macrocosm", r"^MacroCOSM OES" + edition,
              "t('modes.docs.spec.icon', 'MacroCOSM specification')"),
             ("thym", "ui-thym-btn", "thym", r"^Thym" + edition, "t('modes.docs.thym.icon', 'Thym specification')"),
             ("ascribe", "ui-ascribe-btn", "readvisor-rename", r"^Ascribe" + edition,
              "t('modes.docs.ascribe.icon', 'Ascribe specification')"),
             ("comprise-oes", "ui-comprise-btn", "cosm", r"^Comprise OES" + edition,
              "t('modes.docs.comprise.icon', 'Comprise OES specification')"))
    for doc, btn, icon, badge, stack in specs:
        _reset(d)
        d.js("openUIModal()")
        d.wait_for("#ui-modal:not(.hidden)")
        menu = ("(() => ({menu: !document.getElementById('ui-specs-menu').hidden,"
                " expanded: document.getElementById('ui-specs-btn').getAttribute('aria-expanded'),"
                " modal: !document.getElementById('ui-modal').classList.contains('hidden'),"
                " focus: document.activeElement && document.activeElement.id}))()")
        d.click("#ui-specs-btn")
        m = d.js(menu)
        if not m["menu"] or m["expanded"] != "true" or m["focus"] != "ui-cosmspec-btn":
            fails.append(f"the MacroCOSM button did not open the specs menu on its first item: {m}")
        if doc == "macrocosm-oes":
            d.key("Escape")
            m = d.js(menu)
            if m["menu"] or not m["modal"] or m["focus"] != "ui-specs-btn" or m["expanded"] != "false":
                fails.append(f"esc in the specs menu left {m} (want: the menu closed, the window open, "
                             f"focus on the button)")
            d.click("#ui-specs-btn")
        d.click("#" + btn)
        if not _wait_js(d, f"DOCS.data && DOCS.data.doc === {json.dumps(doc)} && DOCS.density === 'short'"
                           " && !!document.querySelector('#docs-body .docs-sec h2[id]')", ms=20000):
            fails.append(f"#{btn} did not open {doc} at short")
            continue
        g = d.js_await("(async () => { const el = (i) => document.getElementById(i);"
                 " const ids = Array.from(document.querySelectorAll('#docs-body [id]')).map((e) => e.id);"
                 " const top = modeTop() || {};"
                 " return {badge: el('docs-badge').textContent, title: el('docs-title').textContent,"
                 " spec: t('docs.title.spec', 'specification'),"
                 " icon: el('docs-icon').dataset.icon, stack: top.icon, stackTitle: top.iconTitle,"
                 " wantStack: " + stack + ","
                 " note: el('docs-note').hidden ? '' : el('docs-note').textContent,"
                 " english: t('docs.note.specEnglish', 'the specification is written in English'),"
                 " modal: !el('ui-modal').classList.contains('hidden') || !el('ui-specs-menu').hidden,"
                 " ids: ids.length, dup: ids.length - new Set(ids).size,"
                 " xref: document.querySelectorAll('#docs-body a.ref-xref').length,"
                 " bad: Array.from(document.querySelectorAll('#docs-body a.ref-xref'))"
                 ".filter((a) => !el(a.dataset.target)).length,"
                 " terms: document.querySelectorAll('#docs-body a.docs-term').length,"
                 " sections: (DOCS.data.sections || []).length,"
                 " glossary: DOCS.ix ? DOCS.ix.terms.size : -1,"
                 # 0.5.4: whether any term is mentioned outside its own definition at all (the volume's backrefs onto
                 # T: items). Ascribe's edition defines two glossary terms nobody uses, so it has nothing to link.
                 " used: await (async () => { const p = await (await fetch('/api/docs?doc=' + encodeURIComponent(DOCS.doc)"
                 " + '&density=fabula')).json(); const br = p.backrefs || {};"
                 " return Object.keys(br).filter((k) => k.startsWith('T:term/') && (br[k] || []).length).length; })()"
                 "}; })()")
        if not re.search(badge, g["badge"] or ""):
            fails.append(f"{doc}: the badge reads {g['badge']!r}")
        if g["title"] != g["spec"]:
            fails.append(f"{doc}: the toolbar says {g['title']!r}, not {g['spec']!r}")
        if g["icon"] != icon or g["stack"] != icon:
            fails.append(f"{doc}: icon {g['icon']!r} in the toolbar and {g['stack']!r} on the stack, not {icon!r}")
        if g["stackTitle"] != g["wantStack"]:
            fails.append(f"{doc}: the stack's title is {g['stackTitle']!r}, not {g['wantStack']!r}")
        if english and g["note"]:
            fails.append(f"{doc}: a note in an English UI: {g['note']!r}")
        if not english and g["note"] != g["english"]:
            fails.append(f"{doc}: the note in a translated UI reads {g['note']!r}, not {g['english']!r}")
        if g["modal"]:
            fails.append(f"#{btn} left the ui window or its specs menu open")
        if g["dup"]:
            fails.append(f"{doc}: {g['dup']} duplicate id(s) at short")
        if not g["xref"] or g["bad"]:
            fails.append(f"{doc}: {g['xref']} section references linked, {g['bad']} dangling")
        if g["used"] and not g["terms"]:
            fails.append(f"{doc}: no term is a link at short, though {g['used']} of its terms are mentioned")
        if g["terms"] and not g["used"]:
            fails.append(f"{doc}: {g['terms']} term links at short, but the volume mentions no term")
        d.js("docsSetDensity('atem')")
        if not _wait_js(d, "DOCS.density === 'atem' && !!document.querySelector('#docs-body .docs-outline .docs-ol-row')"):
            fails.append(f"{doc}: the atem density did not draw")
        else:
            a = d.js("({rows: document.querySelectorAll('#docs-body .docs-ol-row').length,"
                     " gloss: document.querySelectorAll('#docs-body dl.docs-gloss dt').length})")
            # Every section but the root (the title, drawn as the page's h1) is a row.
            if a["rows"] != g["sections"] - 1 or a["gloss"] != g["glossary"]:
                fails.append(f"{doc}: atem shows {a['rows']} outline rows / {a['gloss']} glossary entries for "
                             f"{g['sections']} sections (the root is the h1) / {g['glossary']} terms")
        d.js("docsSetDensity('fabula')")
        if not _wait_js(d, "DOCS.density === 'fabula' && !!document.querySelector('#docs-body .cosm-card.docs-prism')",
                        ms=20000):
            fails.append(f"{doc}: the fabula density did not draw its cards")
    d.js(forget)
    _reset(d)
    return fails


def scenario_docs_term_roundtrip(d: Driver) -> list[str]:
    """short → a term link → the term's prism card at the fabula (focused,
    on screen, its atem first, a breadcrumb into the short) → back (the pill)
    to the link → the card again → its breadcrumb → the short at the term's
    defining section → back to the card. Then the other ways in: a margin
    mark flips to its section's card, an atem row of the reference opens its
    card; a section page from the rail, a facet and "show everything"; find
    at the fabula searches the cards drawn and says so; the density is
    remembered."""
    fails: list[str] = []
    _reset(d)
    d.js("(() => { try { localStorage.removeItem('enough.docs.density.macrocosm-oes'); } catch (e) {}"
         " return true; })()")
    _docs_open(d, "macrocosm-oes", "short", "18.4")
    t = d.js("(() => { const a = document.getElementById('docs-sec-18-4').closest('.docs-sec')"
             ".querySelector('a.docs-term'); if (!a) return null; a.focus(); a.click();"
             " return {key: a.dataset.term, def: DOCS.ix.terms.get(a.dataset.term).defined_in,"
             " atem: DOCS.ix.terms.get(a.dataset.term).atem}; })()")
    if not t:
        fails.append("§18.4 has no term link")
        _reset(d)
        return fails
    key = json.dumps(t["key"])
    if not _wait_js(d, "DOCS.density === 'fabula' && !!document.querySelector("
                       "'#docs-body .cosm-card[data-key=\"' + CSS.escape(%s) + '\"]')" % key):
        fails.append(f"the term link did not open the fabula on {t['key']}'s card")
        _reset(d)
        return fails
    _settle(d, f"{t['key']}'s card scrolled to", _CARD_TOP % key)
    c = d.js(_IN_VIEW % key)
    if not c or not c["focused"] or not (-2 <= c["top"] <= 80):
        fails.append(f"{t['key']}'s card is not focused at the top of the frame: {c}")
    if not c or c["atem"] != t["atem"]:
        fails.append(f"the card does not open with the term's atem: {c and c['atem']!r} vs {t['atem']!r}")
    if not c or not c["crumb"] or c["crumb"][-1] != t["def"]:
        fails.append(f"the card's breadcrumb does not end at the defining section {t['def']}: {c}")
    if d.js("document.getElementById('docs-back').hidden"):
        fails.append("no back pill after the jump from the short to the card")
    # Back: the short, on the link.
    d.click("#docs-back")
    if not _wait_js(d, "DOCS.density === 'short' && document.activeElement"
                       " && document.activeElement.dataset.term === %s" % key):
        fails.append(f"back did not return to the term link at short (focus on {_active(d)})")
    else:
        off = d.js("document.activeElement.getBoundingClientRect().top"
                   " - document.getElementById('docs-body').getBoundingClientRect().top")
        h = d.js("document.getElementById('docs-body').clientHeight")
        if not (0 <= off <= h):
            fails.append(f"back left the term link off screen ({off:.0f}px)")
    # The card again, then its breadcrumb: the short at the defining section.
    d.js("document.activeElement.click()")
    _wait_js(d, "DOCS.density === 'fabula' && document.activeElement"
                " && document.activeElement.dataset.key === %s" % key)
    _settle(d, f"{t['key']}'s card again", _CARD_TOP % key)
    d.js("(() => { const c = document.querySelector('#docs-body .cosm-card[data-key=\"' + CSS.escape(%s)"
         " + '\"]'); const a = c.querySelectorAll('.docs-crumb a[data-short]'); a[a.length - 1].click();"
         " return true; })()" % key)
    dom = json.dumps(t["def"])
    if not _wait_js(d, "DOCS.density === 'short' && !!document.querySelector('#docs-body .docs-sec')"):
        fails.append("the breadcrumb did not open the short")
    else:
        _settle(d, "the breadcrumb's jump", _TOP_OF % ("DOCS.ix.dom.get(%s)" % dom))
        off = d.js("(() => { const id = DOCS.ix.dom.get(%s); const h = document.getElementById(id);"
                   " return h ? h.getBoundingClientRect().top - document.getElementById('docs-body')"
                   ".getBoundingClientRect().top : null; })()" % dom)
        if off is None or not (0 <= off <= 40):
            fails.append(f"the breadcrumb landed the defining section {t['def']} {off}px from the top")
        if d.js("document.getElementById('docs-back').hidden"):
            fails.append("no back pill after the breadcrumb")
        else:
            d.click("#docs-back")
            if not _wait_js(d, "DOCS.density === 'fabula' && document.activeElement"
                               " && document.activeElement.dataset.key === %s" % key):
                fails.append(f"back from the breadcrumb did not return to the card (focus on {_active(d)})")
            else:
                _settle(d, "the card after back", _CARD_TOP % key)
                c = d.js(_IN_VIEW % key)
                if not c or not (-200 <= c["top"] <= d.js("document.getElementById('docs-body').clientHeight")):
                    fails.append(f"back from the breadcrumb left the card off screen: {c}")
    # A margin mark at short flips to its section's card.
    _docs_open(d, "macrocosm-oes", "short", "18.4.5")
    mk = d.js("(() => { const m = document.querySelector('#docs-body .docs-sec[data-key=\"S:section/18.4.5\"]"
              " button.docs-mark'); if (!m) return null; m.click(); return m.dataset.key; })()")
    if not mk:
        fails.append("§18.4.5 has no margin mark (it holds two examples)")
    elif not _wait_js(d, "DOCS.density === 'fabula' && document.activeElement"
                         " && document.activeElement.dataset.key === 'S:section/18.4.5'"):
        fails.append(f"the margin mark did not flip to §18.4.5's card (focus on {_active(d)})")
    else:
        ex = d.js("Array.from(document.activeElement.querySelectorAll('dd[data-facet=\"examples\"] a[data-go]'))"
                  ".map((a) => a.dataset.go)")
        if sorted(ex or []) != ["S:example/4", "S:example/5"]:
            fails.append(f"§18.4.5's card lists examples {ex}, expected S:example/4 and /5")
    # An atem row of the reference opens its card.
    _docs_open(d, "macrocosm-oes", "atem")
    d.js("document.querySelector('#docs-body .docs-rmini a[data-go=\"R:kind/fabula.P.claim\"]').click()")
    if not _wait_js(d, "DOCS.density === 'fabula' && document.activeElement"
                       " && document.activeElement.dataset.key === 'R:kind/fabula.P.claim'"):
        fails.append(f"the atem row of R:kind/fabula.P.claim did not open its card (focus on {_active(d)})")
    else:
        r = d.js("(() => { const c = document.activeElement; return {crumb: Array.from(c.querySelectorAll("
                 "'.docs-crumb a[data-short]')).map((a) => a.dataset.short),"
                 " src: c.querySelector('dd[data-facet=\"identity\"] .docs-src')?.textContent || '',"
                 " schema: Array.from(c.querySelectorAll('dd[data-facet=\"schema\"] dt')).map((x) => x.textContent)}; })()")
        if not r["crumb"] or r["crumb"][-1] != "S:section/18.4":
            fails.append(f"a kind of the fabula's breadcrumb does not lead to §18.4: {r['crumb']}")
        if "fabula.manifest.cosm" not in r["src"]:
            fails.append(f"a generated item does not say which manifest declared it: {r['src']!r}")
        if not {"fields", "required", "lists"} <= set(r["schema"]):
            fails.append(f"a kind's schema facet lacks fields/required/lists: {r['schema']}")
    # A section page from the rail; a facet; "show everything".
    d.js("docsTocToggle(true)")
    pg = d.js("(() => { const a = document.querySelector('#docs-toc a[data-page=\"S:section/12\"]');"
              " if (!a) return null; a.click(); return {page: DOCS_FAB.page,"
              " on: document.querySelector('#docs-toc a.docs-page-on')?.dataset.page,"
              " head: !!document.querySelector('#docs-body .cosm-card[data-key=\"S:section/12.2\"]'),"
              " other: !!document.querySelector('#docs-body .cosm-card[data-key=\"S:section/18.4\"]')}; })()")
    if not pg or pg["page"] != "S:section/12" or pg["on"] != "S:section/12" or not pg["head"] or pg["other"]:
        fails.append(f"the rail's section page §12 did not turn the page: {pg}")
    f = d.js("(() => { document.querySelector('#docs-toc [data-facet=\"kind:term\"]').click();"
             " return {mods: Array.from(document.querySelectorAll('#docs-body .cosm-mod')).map((m) => m.dataset.mod),"
             " pressed: document.querySelector('#docs-toc [data-facet=\"kind:term\"]').getAttribute('aria-pressed'),"
             " all: !!document.querySelector('#docs-toc [data-facet=\"all\"]')}; })()")
    if f["mods"] != ["T"] or f["pressed"] != "true" or not f["all"]:
        fails.append(f"the term facet did not narrow the cards to Terms: {f}")
    d.js("document.querySelector('#docs-toc [data-facet=\"all\"]').click()")
    if d.js("document.querySelectorAll('#docs-body .cosm-mod').length") < 3:
        fails.append("\"show everything\" did not bring the modules back")
    # Find at the fabula: the cards drawn, and it says so.
    _cmd_f(d)
    if not _wait_js(d, _FIND_OPEN, 3000):
        fails.append("⌘F did not open find at the fabula")
    else:
        ph = d.js("document.querySelector('#docs-find .find-q').placeholder")
        if ph == d.js("t('find.placeholder', 'find…')"):
            fails.append(f"find at the fabula does not say it searches the cards: {ph!r}")
        d.type_text("check")
        _wait_js(d, "(FIND_BARS.docs.state() || {}).n > 0")
        n = d.js("(() => { const s = FIND_BARS.docs.state(); return s.n; })()")
        if not n:
            fails.append("find at the fabula found nothing for 'check'")
        d.key("Escape")
    if d.js("localStorage.getItem('enough.docs.density.macrocosm-oes')") != "fabula":
        fails.append("the fabula density is not remembered for the document")
    d.js("(() => { try { localStorage.removeItem('enough.docs.density.macrocosm-oes'); } catch (e) {}"
         " return true; })()")
    _reset(d)
    return fails


def _mm_shift_click_node(d: Driver) -> str | None:
    """Shift-click the first lens node whose node_map resolves to an item."""
    return d.js("(() => { const nm = (MM_CURRENT && MM_CURRENT.nodeMap) || {};"
                " for (const g of document.querySelectorAll('#merirmaid-body g.pele-node')) {"
                " const id = mmNodeId(g); if (nm[id] && nm[id].id) {"
                " const b = g.getBoundingClientRect();"
                " g.dispatchEvent(new MouseEvent('click', {bubbles: true, shiftKey: true,"
                " clientX: b.left + b.width / 2, clientY: b.top + b.height / 2}));"
                " return nm[id].id; } } return null; })()")


_MM_DRAWN = ("(async () => { for (let i = 0; i < 300 && !document.querySelector("
             "'#merirmaid-body g.pele-node'); i++) await new Promise((r) => setTimeout(r, 50));"
             " return document.querySelectorAll('#merirmaid-body g.pele-node').length; })()")


def scenario_docs_example_live(d: Driver) -> list[str]:
    """An example's prism card is live: its block loads as a volume of its own
    (POST /api/cosm/inline) and says its verdict; a lens from the picker
    draws it in merirmaid (read only, the example's name on the crumb); a
    node's "show item" closes the diagram and opens the cosm viewer on the
    example's volume at that item; closing the viewer is the way back to the
    card. "open in the cosm viewer" opens the same volume (no raw file to
    open, "about this format" there)."""
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    _docs_open(d, "macrocosm-oes", "fabula", "S:example/1")
    live = "#docs-body .cosm-card[data-key=\"S:example/1\"] .docs-live"
    if not _wait_js(d, "!!document.querySelector(%s + '[data-ready]')" % json.dumps(live)):
        fails.append("the example's live block never said its verdict")
        _reset(d)
        return fails
    v = d.js("(() => { const l = document.querySelector(%s); return {ready: l.dataset.ready,"
             " verdict: l.querySelector('.docs-live-v').textContent,"
             " lenses: Array.from(l.querySelectorAll('option')).map((o) => o.value).filter(Boolean),"
             " cosm: !l.querySelector('[data-dact=\"cosm\"]').disabled}; })()" % json.dumps(live))
    if v["ready"] != "ok" or not v["verdict"].startswith("cosm/0") or not v["cosm"]:
        fails.append(f"the live verdict is not a loaded cosm/0 volume: {v}")
    if "tree" not in v["lenses"]:
        fails.append(f"the live lens picker does not offer the tree lens: {v['lenses']}")
        _reset(d)
        return fails
    d.js("(() => { const s = document.querySelector(%s + ' .docs-live-lens'); s.value = 'tree';"
         " s.dispatchEvent(new Event('change', {bubbles: true})); return true; })()" % json.dumps(live))
    if not d.js_await(_MM_DRAWN):
        fails.append("the example's tree lens drew no nodes in merirmaid")
        _reset(d)
        return fails
    st = d.js("(() => ({top: modeTop() && modeTop().name,"
              " crumbs: document.getElementById('mm-crumbs').textContent,"
              " mirror: document.getElementById('merirmaid-mode').classList.contains('mm-face-mirror')}))()")
    if st["top"] != "merirmaid" or "Meadow" not in (st["crumbs"] or "") or not st["mirror"]:
        fails.append(f"merirmaid did not open on the example's lens, read only: {st}")
    node = _mm_shift_click_node(d)
    if not node:
        fails.append("no node of the example's lens resolves to an item")
        _reset(d)
        return fails
    menu = d.js("Array.from(document.querySelectorAll('#mm-node-menu:not(.hidden) .ctx-item'))"
                ".map((b) => b.dataset.act)")
    if "lens-show" not in (menu or []) or "lens-open" in (menu or []):
        fails.append(f"the example node's menu should offer show item and no open file: {menu}")
        _reset(d)
        return fails
    d.click('#mm-node-menu .ctx-item[data-act="lens-show"]')
    if not _wait_js(d, "modeTop() && modeTop().name === 'cosm' && COSM.data"
                       " && !!document.querySelector('#cosm-body .cosm-card[data-key=\"' + CSS.escape(%s)"
                       " + '\"]')" % json.dumps(node)):
        fails.append(f"\"show item\" did not open the cosm viewer on {node}")
        _reset(d)
        return fails
    _settle(d, "the cosm viewer on the item", "[document.getElementById('cosm-title').textContent,"
            " document.activeElement && document.activeElement.dataset.key, MODE_STACK.length]")
    sh = d.js("(() => ({mm: MODE_STACK.some((e) => e.name === 'merirmaid'),"
              " title: document.getElementById('cosm-title').textContent,"
              " raw: document.getElementById('cosm-raw-btn').hidden,"
              " about: !document.getElementById('cosm-about-btn').hidden,"
              " focused: document.activeElement && document.activeElement.dataset.key}))()")
    if sh["mm"] or sh["focused"] != node or not sh["raw"] or not sh["about"]:
        fails.append(f"after \"show item\": diagram still open, card not focused, or raw/about wrong: {sh}")
    if _mine(d, resident) != ["cosm", "docs"]:
        fails.append(f"stack after \"show item\" is {_mine(d, resident)}, expected ['cosm', 'docs']")
    # Back: closing the cosm viewer returns to the card.
    d.js("exitCosmMode()")
    if not _wait_js(d, "modeTop() && modeTop().name === 'docs' && DOCS.density === 'fabula'"
                       " && !!document.querySelector(%s)" % json.dumps(live), 4000):
        fails.append("closing the cosm viewer did not come back to the example's card")
    # "open in the cosm viewer".
    d.click(live + ' [data-dact="cosm"]')
    if not _wait_js(d, "modeTop() && modeTop().name === 'cosm' && COSM.data"
                       " && COSM.data.minicosm === 'cosm' && !!document.querySelector('#cosm-body .cosm-card')"):
        fails.append("\"open in the cosm viewer\" did not open the example's volume")
    _reset(d)
    return fails


def scenario_docs_graph_roundtrip(d: Driver) -> list[str]:
    """"graph around this" on a card draws the local graph (GET
    /api/docs/lens?lens=graph&around=…&depth=1) in merirmaid, read only, the
    item centred; a node's "show item" closes the diagram and lands on that
    item's card back at the fabula — never the default view."""
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    _docs_open(d, "macrocosm-oes", "fabula", "S:section/18.4")
    d.click('#docs-body .cosm-card[data-key="S:section/18.4"] [data-dact="graph"]')
    if not d.js_await(_MM_DRAWN):
        fails.append("\"graph around this\" drew no nodes")
        _reset(d)
        return fails
    st = d.js("(() => ({top: modeTop() && modeTop().name, around: mmTop() && mmTop().around,"
              " lens: mmTop() && mmTop().lens, focus: !!document.querySelector('#merirmaid-body g.pele-node.focus'),"
              " title: document.getElementById('merirmaid-title').textContent,"
              " nodes: document.querySelectorAll('#merirmaid-body g.pele-node').length}))()")
    if st["top"] != "merirmaid" or st["around"] != "S:section/18.4" or st["lens"] != "graph":
        fails.append(f"merirmaid did not open on the local graph around §18.4: {st}")
    if not (2 <= st["nodes"] <= 60):
        fails.append(f"the local graph has {st['nodes']} nodes (one step out should be a handful)")
    node = d.js("(() => { const nm = (MM_CURRENT && MM_CURRENT.nodeMap) || {};"
                " for (const g of document.querySelectorAll('#merirmaid-body g.pele-node')) {"
                " const id = mmNodeId(g); if (nm[id] && nm[id].id && nm[id].id !== 'S:section/18.4') {"
                " const b = g.getBoundingClientRect();"
                " g.dispatchEvent(new MouseEvent('click', {bubbles: true, shiftKey: true,"
                " clientX: b.left + b.width / 2, clientY: b.top + b.height / 2}));"
                " return nm[id].id; } } return null; })()")
    if not node:
        fails.append("no neighbour in the local graph resolves to an item")
        _reset(d)
        return fails
    d.click('#mm-node-menu .ctx-item[data-act="lens-show"]')
    if not _wait_js(d, "modeTop() && modeTop().name === 'docs' && DOCS.density === 'fabula'"
                       " && document.activeElement && document.activeElement.dataset.key === %s" % json.dumps(node)):
        fails.append(f"\"show item\" did not return to {node}'s card (focus on {_active(d)})")
    elif _mine(d, resident) != ["docs"]:
        fails.append(f"stack after \"show item\" is {_mine(d, resident)}, expected ['docs']")
    _reset(d)
    return fails


# ---------------------------------------------------------------------------
# Checkpoint B (0.4.3): the Canon chip, the EMF face, atems
# ---------------------------------------------------------------------------

def _wait_js(d: Driver, cond: str, ms: int = 10000) -> bool:
    """Wait for a JS condition, `ms` in all, asking the page in short calls (0.6, U1c).

    It used to be ONE evaluate that looped in the page for up to `ms`, under js_await's own 20 s reply limit: a
    wait of 30 s for a job ("the build did not finish") failed as "no reply within 20.0s" whenever another sweep
    shared the machine. Each call now reads the condition and returns at once; the budget is kept here.
    Since 0.9 (U1) it is `Driver.poll`, the one such loop, which `wait_until` turns into a named failure."""
    return d.poll(cond, timeout=ms / 1000)


# The ready states of this round's cards, as conditions `_wait_js` polls (the screens' FAB_READY, FABV_READY,
# COSM_READY and DLG_READY are the same kind of condition since 0.9, polled by the `ready` step).
_FAB_OK = ("FAB.open && (FAB.face === 'text' ? !!FAB.flavour : (FAB.build !== null && (FAB.build.error"
           " || !FAB.build.exists || FAB.compiled !== null)))")
_FABV_OK = ("FABV.open && (FABV.error || (FABV.data && (FABV.kind === 'catem' || FABV.text !== null"
            " || FABV.ferror)))")
_COSM_OK = "!!document.querySelector('#cosm-body .cosm-card, #cosm-body .cosm-refusal, #cosm-body .cosm-error')"
_DLG_OK = ("DLG.open && (DLG.face === 'iso' ? (DLG.iso.programs !== null || DLG.iso.error)"
           " : ((DLG.data && DLG.cosm !== null) || DLG.error))")


def _ready(d: Driver, cond: str, ms: int = 60000) -> bool:
    """A card or viewer has read what it shows (one of the conditions above), polled within a minute, and
    its paint after the read has settled (0.9, U1: this was a fixed 120 ms)."""
    ok = _wait_js(d, cond, ms)
    if ok:
        _settle(d, "the card's paint after its read")
    return ok


def _select_text(d: Driver, root_sel: str, text: str) -> dict | None:
    """Select `text` (one text node's worth) inside `root_sel`; the point at its middle."""
    return d.js("(() => { const root = document.querySelector(" + json.dumps(root_sel) + ");"
                " if (!root) return null; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);"
                " for (let n = w.nextNode(); n; n = w.nextNode()) { const i = n.data.indexOf(" + json.dumps(text) + ");"
                " if (i < 0) continue; const r = document.createRange(); r.setStart(n, i);"
                " r.setEnd(n, i + " + str(len(text)) + "); const s = getSelection(); s.removeAllRanges();"
                " s.addRange(r); const b = r.getClientRects()[0];"
                " return {x: b.left + Math.min(40, b.width / 2), y: b.top + b.height / 2}; } return null; })()")


def _emf_items(d: Driver, path: str, letter: str) -> int:
    """How many items module `letter` of `path`'s EMF twin holds (0: no twin)."""
    return int(d.js_await("(async () => { const r = await fetch('/api/fabula/twin?path=' + encodeURIComponent("
                          + json.dumps(path) + ")); if (!r.ok) return 0; const j = await r.json();"
                          " const m = (j.cosm.modules || []).find((x) => x.letter === " + json.dumps(letter)
                          + "); return m ? m.count : 0; })()") or 0)


def scenario_twin_flip(d: Driver) -> list[str]:
    """A text with an EMF twin: the chip says so → "twin" turns the reader to
    the twin, in place of the text (the button reads as pressed) → the face
    follows the reader to the mini size and back → "back to the text" shows
    the text again. One read/edit instance throughout."""
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js(f"openReadEdit('{EMF_TEXT}', {{size:'full', face:'read'}})")
    d.wait_for("#review-mode.open")
    d.wait_until(CANON_CHIP_READY[1], "the Canon chip's twin state", timeout=30)
    chip = d.js("(() => { const c = document.getElementById('canon-chip-review');"
                " const b = c.querySelector('[data-cnc=\"badge\"]');"
                " return {shown: !c.hidden, badge: b.className, icon: (b.querySelector('img') || {}).src || '',"
                " title: c.querySelector('[data-cnc=\"twin\"]').title}; })()") or {}
    if not chip.get("shown") or "state-fresh" not in chip.get("badge", "") or "twin-on" not in chip.get("icon", ""):
        fails.append(f"the Canon chip does not show a fresh EMF twin: {chip}")
        _reset(d)
        return fails
    d.click('#canon-chip-review [data-cnc="twin"]')
    if not _wait_js(d, "document.querySelector('#review-emf:not([hidden]) .cosm-card')"):
        fails.append("\"twin\" did not turn the reader to the EMF face")
        _reset(d)
        return fails
    st = d.js("(() => ({text: getComputedStyle(document.getElementById('review-body')).display,"
              " title: document.querySelector('#review-emf [data-ef=\"title\"]').textContent,"
              " atem: !!document.querySelector('#review-emf .cosm-atem-line'),"
              " pressed: document.querySelector('#canon-chip-review [data-cnc=\"twin\"]').getAttribute('aria-pressed'),"
              " top: modeTop() && modeTop().name}))()") or {}
    if st.get("text") != "none" or "notes.md" not in (st.get("title") or "") or not st.get("atem"):
        fails.append(f"the face is not in place of the text with the twin's atem and cards: {st}")
    if st.get("pressed") != "true":
        fails.append(f"the twin button does not read as pressed while the face is up: {st}")
    d.click("#review-mini-btn")
    if not _wait_js(d, "document.querySelector('#preview.open #preview-emf:not([hidden]) .cosm-card')"):
        fails.append("the face did not follow the reader to the mini size")
    d.click("#mini-full-btn")
    if not _wait_js(d, "document.querySelector('#review-emf:not([hidden]) .cosm-card')"):
        fails.append("the face did not come back with the reader at full size")
    d.click('#review-emf [data-ef="back"]')
    _wait_js(d, "document.getElementById('review-emf').hidden"
                " && getComputedStyle(document.getElementById('review-body')).display !== 'none'"
                " && document.querySelector('#canon-chip-review [data-cnc=\"twin\"]').getAttribute('aria-pressed') === 'false'")
    back = d.js("(() => ({face: !document.getElementById('review-emf').hidden,"
                " text: getComputedStyle(document.getElementById('review-body')).display,"
                " pressed: document.querySelector('#canon-chip-review [data-cnc=\"twin\"]').getAttribute('aria-pressed')}))()") or {}
    if back.get("face") or back.get("text") == "none" or back.get("pressed") != "false":
        fails.append(f"\"back to the text\" did not show the text again: {back}")
    if _mine(d, resident) != ["readedit"]:
        fails.append(f"stack is {_mine(d, resident)}, expected one read/edit: ['readedit']")
    _reset(d)
    return fails


def scenario_atem_selection(d: Driver) -> list[str]:
    """Select a sentence in the read face → right-click it → "atem of
    selection" → the atem card: its source names the file, the line and the
    three parts are there, and with no model the scaffold note says so →
    close leaves the reader as it was."""
    fails: list[str] = []
    _reset(d)
    resident = _names(d)
    d.js(f"openReadEdit('{EMF_TEXT}', {{size:'full', face:'read'}})")
    d.wait_for("#review-mode.open")
    d.wait_idle()
    pos = _select_text(d, "#review-body", EMF_PASSAGE)
    if not pos:
        fails.append(f"could not select the passage in the read face: {EMF_PASSAGE!r}")
        _reset(d)
        return fails
    for typ, buttons in (("mousePressed", 2), ("mouseReleased", 0)):
        d.page.send("Input.dispatchMouseEvent", {"type": typ, "x": pos["x"], "y": pos["y"],
                                                 "button": "right", "buttons": buttons, "clickCount": 1})
    _wait_js(d, "!!document.querySelector('#dict-ctx-menu:not([hidden]) .ctx-item[data-act=\"atem\"]')", 5000)
    if not d.exists('#dict-ctx-menu:not([hidden]) .ctx-item[data-act="atem"]'):
        m = d.js("(() => { const m = document.getElementById('dict-ctx-menu');"
                 " return {open: !m.hidden, text: m.innerText, sel: getSelection().toString()}; })()")
        fails.append(f"right-clicking the selection offered no \"atem of selection\": {m}")
        _reset(d)
        return fails
    d.click('#dict-ctx-menu .ctx-item[data-act="atem"]')
    d.wait_until(ATEM_READY[1], "the atem card's answer", timeout=30)
    card = d.js("(() => ({open: !document.getElementById('atem-modal').classList.contains('hidden'),"
                " source: document.getElementById('atem-source').textContent,"
                " line: (document.querySelector('#atem-modal .cosm-atem-line') || {}).textContent || '',"
                " parts: document.querySelectorAll('#atem-modal dl.cosm-atem-parts > dt').length,"
                " defs: Array.from(document.querySelectorAll('#atem-modal dl.cosm-atem-parts > dt')).every((x) => !!x.title),"
                " scaffold: !!document.querySelector('#atem-modal .atem-note'),"
                " pin: !document.getElementById('atem-pin').hidden,"
                " error: (document.querySelector('#atem-modal .atem-error') || {}).textContent || ''}))()") or {}
    if not card.get("open") or card.get("error"):
        fails.append(f"the atem card did not open with an answer: {card}")
    else:
        if "notes.md" not in (card.get("source") or ""):
            fails.append(f"the card's masthead does not name where the passage is from: {card}")
        if not card.get("line") or card.get("parts") != 3 or not card.get("defs"):
            fails.append(f"the card lacks the line, or focus/push/pull with their definitions: {card}")
        if not card.get("scaffold"):
            fails.append(f"no model is running, but the card does not say it is a scaffold: {card}")
        if not card.get("pin"):
            fails.append(f"a passage of a file can be pinned, but \"pin to twin\" is missing: {card}")
    d.click("#atem-close")
    _wait_js(d, "document.getElementById('atem-modal').classList.contains('hidden')"
                " && modeTop() && modeTop().name === 'readedit'")
    after = d.js("(() => ({open: !document.getElementById('atem-modal').classList.contains('hidden'),"
                 " top: modeTop() && modeTop().name, review: document.getElementById('review-mode').classList.contains('open')}))()") or {}
    if after.get("open") or after.get("top") != "readedit" or not after.get("review"):
        fails.append(f"closing the card did not leave the reader as it was: {after}")
    if _mine(d, resident) != ["readedit"]:
        fails.append(f"stack is {_mine(d, resident)}, expected ['readedit']")
    _reset(d)
    return fails


def scenario_atem_pin(d: Driver) -> list[str]:
    """A text → the atem of a passage → "pin to twin" → the button says
    pinned, the chip repaints (the text now has an EMF twin) and the twin
    gains an X:atem item (GET /api/canon/emf)."""
    fails: list[str] = []
    _reset(d)
    before = _emf_items(d, LEDGER, "X")
    d.js(f"openReadEdit('{LEDGER}', {{size:'full', face:'read'}})")
    d.wait_for("#review-mode.open")
    d.wait_until(CANON_CHIP_READY[1], "the Canon chip's twin state", timeout=30)
    d.wait_idle()
    pos = _select_text(d, "#review-body", "Next year we want a second press")
    if not pos:
        fails.append("could not select a passage of the ledger")
        _reset(d)
        return fails
    d.js_await("(async () => { const sel = canonSelectionAt({target: document.elementFromPoint(%s, %s),"
               " clientX: %s, clientY: %s}); await canonAtemSelection(sel, {path: sel && sel.path,"
               " where: sel && sel.where}); return true; })()" % (pos["x"], pos["y"], pos["x"], pos["y"]))
    d.wait_until(ATEM_READY[1], "the atem card's answer", timeout=30)
    if not d.exists("#atem-modal:not(.hidden) #atem-pin:not([hidden])"):
        fails.append("the passage's card offers no \"pin to twin\"")
        _reset(d)
        return fails
    d.click("#atem-pin")
    if not _wait_js(d, "document.getElementById('atem-pin').disabled && ATEM.pinned"):
        fails.append("\"pin to twin\" did not say it was pinned")
    if not _wait_js(d, "CANON.doc && CANON.doc.state === 'fresh' && document.querySelector("
                       "'#canon-chip-review [data-cnc=\"badge\"]').classList.contains('state-fresh')"):
        st = d.js("CANON.doc && {state: CANON.doc.state, badge: document.querySelector("
                  "'#canon-chip-review [data-cnc=\"badge\"]').className}")
        fails.append(f"the chip did not repaint to show the twin the pin wrote: {st}")
    after = _emf_items(d, LEDGER, "X")
    if after != before + 1:
        fails.append(f"the twin's X:atem items went {before} → {after}, expected one more")
    d.js("atemCardClose()")
    _reset(d)
    return fails


def _short_count(d: Driver, text: str) -> int:
    """How many shorts the text's EMF twin records (its catalog's `shorts:` list)."""
    return int(d.js_await("(async () => { const r = await fetch('/api/fabula/twin?path=' + encodeURIComponent("
                          + json.dumps(text) + ")); if (!r.ok) return -1; const j = await r.json();"
                          " const s = (j.cosm.catalog || {}).shorts; return Array.isArray(s) ? s.length : 0; })()")
               or 0)


def scenario_compile_short(d: Driver) -> list[str]:
    """SHORT (plan §15), rules mode: a text's EMF face → the caret opens the
    tiny menu (two orders, "as the author told it" marked as the default) →
    Esc closes only the menu → "compile a short" → the toast says "wrote
    press.short-….md" and offers open → the file is there beside the text,
    told in the author's order, ending with the footer line → the twin
    records it → open shows the short in read/edit."""
    fails: list[str] = []
    _reset(d)
    before = _short_count(d, PRESS)
    d.js(f"openReadEdit('{PRESS}', {{size:'full', face:'read'}})")
    d.wait_for("#review-mode.open")
    d.wait_until(CANON_CHIP_READY[1], "the Canon chip's twin state", timeout=30)
    d.click('#canon-chip-review [data-cnc="twin"]')
    if not _wait_js(d, "document.querySelector('#review-emf:not([hidden]) .cosm-card')"):
        fails.append("\"twin\" did not turn the reader to the EMF face")
        _reset(d)
        return fails
    d.click('#review-emf [data-ef="short-menu"]')
    menu = d.js("(() => { const m = document.querySelector('#review-emf .emf-short-menu');"
                " const items = Array.from(m.querySelectorAll('.emf-short-item'));"
                " return {open: !m.hidden, n: items.length,"
                " expanded: document.querySelector('#review-emf [data-ef=\"short-menu\"]').getAttribute('aria-expanded'),"
                " marked: items.filter((b) => !b.querySelector('.emf-short-def').hidden).map((b) => b.dataset.ef),"
                " focus: document.activeElement && document.activeElement.dataset.ef}; })()") or {}
    if not menu.get("open") or menu.get("n") != 2 or menu.get("expanded") != "true":
        fails.append(f"the caret did not open the two-order menu: {menu}")
    if menu.get("marked") != ["short-told"]:
        fails.append(f"a twin of a text that is there should mark \"as the author told it\" as the default: {menu}")
    if menu.get("focus") != "short-told":
        fails.append(f"the menu did not take the focus on its first item: {menu}")
    d.key("Escape")
    _wait_js(d, "document.querySelector('#review-emf .emf-short-menu').hidden", 5000)
    esc = d.js("(() => ({menu: !document.querySelector('#review-emf .emf-short-menu').hidden,"
               " face: !document.getElementById('review-emf').hidden,"
               " reader: document.getElementById('review-mode').classList.contains('open')}))()") or {}
    if esc.get("menu") or not esc.get("face") or not esc.get("reader"):
        fails.append(f"Esc should close only the menu, leaving the face and the reader: {esc}")
    d.click('#review-emf [data-ef="compile"]')
    if not _wait_js(d, "Array.from(document.querySelectorAll('#convert-toasts .convert-toast.state-done .ct-msg'))"
                       ".some((m) => /press\\.short-\\d{4}-\\d{2}-\\d{2}-\\d{4}(-\\d+)?\\.md/.test(m.textContent))"):
        toasts = d.js("Array.from(document.querySelectorAll('#convert-toasts .convert-toast'))"
                      ".map((t) => t.className + ': ' + t.textContent)")
        fails.append(f"no toast said it wrote the short: {toasts}")
        _reset(d)
        return fails
    toast = d.js("(() => { const t = Array.from(document.querySelectorAll('#convert-toasts .convert-toast.state-done'))"
                 ".find((x) => /press\\.short-/.test(x.querySelector('.ct-msg').textContent));"
                 " const name = (t.querySelector('.ct-msg').textContent.match(/press\\.short-[0-9-]+\\.md/) || [''])[0];"
                 " return {name, buttons: Array.from(t.querySelectorAll('.ct-btn')).map((b) => b.textContent)}; })()") or {}
    name = toast.get("name") or ""
    if len(toast.get("buttons") or []) < 2:
        fails.append(f"the toast offers no \"open\": {toast}")
    short = "orchard/" + name
    body = d.js_await("(async () => { const r = await fetch('/api/file/raw?path=' + encodeURIComponent("
                      + json.dumps(short) + ")); return r.ok ? await r.text() : null; })()")
    if not body:
        fails.append(f"the short {short} is not there beside the text")
    else:
        last = body.rstrip("\n").splitlines()[-1]
        if not (last.startswith("*a short of press.md, told as the author told it, compiled from its fabula on ")
                and last.endswith(" by rules, without a model*")):
            fails.append(f"the short does not end with the footer line: {last!r}")
        if not body.startswith("# The Hollins Lane orchard") or "## What it claims" in body:
            fails.append("the short is not told in the author's order")
    after = _short_count(d, PRESS)
    if after != before + 1:
        fails.append(f"the twin's shorts: went {before} → {after}, expected one more")
    d.js("(() => { const t = Array.from(document.querySelectorAll('#convert-toasts .convert-toast.state-done'))"
         ".find((x) => /press\\.short-/.test(x.querySelector('.ct-msg').textContent));"
         " if (t) t.querySelector('.ct-btn').click(); })()")
    if not _wait_js(d, "typeof RE_PATH === 'string' && /press\\.short-/.test(RE_PATH)"):
        fails.append("\"open\" did not show the short in read/edit")
    _reset(d)
    return fails


# ---------------------------------------------------------------------------
# 0.6 (U1a): the fabula card, a fabulac built by rules, a cshort read
# ---------------------------------------------------------------------------

def _fab_card(d: Driver) -> dict:
    return d.js("(() => ({open: !document.getElementById('fabula-modal').classList.contains('hidden'),"
                " face: FAB.face, flavour: FAB.flavour, suggested: FAB.suggested,"
                " checked: (document.querySelector('#fab-main input[name=\"fab-fl\"]:checked') || {}).value || null,"
                " cloud: !!document.querySelector('#fab-route-box input[value=\"cloud\"]'),"
                " line: (document.querySelector('#fab-route-box .fab-model-line') || {}).textContent || '',"
                " go: document.getElementById('fab-go').textContent,"
                " focusIn: document.getElementById('fabula-modal').contains(document.activeElement)}))()") or {}


def scenario_fabula_decompile_card(d: Driver) -> list[str]:
    """A poem with no twin: "decompile" opens the card, not a job → verse is
    preselected as the suggestion → the model line says here and offers no
    cloud (the gate is shut here) → Esc closes it and nothing was written →
    open again, decompile → by rules the twin lands under the verse name,
    declared a fabulap → the call went to /api/fabula/derive with route local."""
    fails: list[str] = []
    _reset(d)
    d.js("(() => { window.__fabCalls = []; if (!window.__fabFetch) { window.__fabFetch = window.fetch;"
         " window.fetch = (u, o) => { try { window.__fabCalls.push([String(u), o && o.body ? String(o.body) : '']); }"
         " catch (e) {} return window.__fabFetch(u, o); }; } return true; })()")
    d.js(f"canonDecompileAsk('{FAB_POEM}', 'absent')")
    _ready(d, _FAB_OK)
    c = _fab_card(d)
    if not c.get("open") or c.get("face") != "text":
        fails.append(f"\"decompile\" did not open the fabula card: {c}")
        _reset(d)
        return fails
    if c.get("suggested") != "fabulap" or c.get("checked") != "fabulap":
        fails.append(f"a poem should be suggested and preselected as verse (fabulap): {c}")
    if c.get("cloud") or not (c.get("line") or "").strip():
        fails.append(f"with the gate shut the model line should say here and offer no cloud: {c}")
    if not c.get("focusIn"):
        fails.append(f"the card did not take the focus: {c}")
    before = (_raw(d, FAB_POEM + ".fabulap.cosm"), _raw(d, FAB_POEM + ".fabulan.cosm"))
    d.key("Escape")
    _wait_js(d, "document.getElementById('fabula-modal').classList.contains('hidden')", 5000)
    # A negative follows (closing wrote no twin): a write would be a request already sent by now; 300 ms is the
    # window for it to reach the disk, and there is no state of "a write that did not happen" to wait on.
    _hold(d, 300)
    if _fab_card(d).get("open"):
        fails.append("Esc did not close the fabula card")
    if (_raw(d, FAB_POEM + ".fabulap.cosm"), _raw(d, FAB_POEM + ".fabulan.cosm")) != before:
        fails.append("closing the card wrote a twin")
    d.js(f"canonDecompileAsk('{FAB_POEM}', 'absent')")
    _ready(d, _FAB_OK)
    _click_when_ready(d, "#fab-go")
    if not _wait_js(d, "Array.from(document.querySelectorAll('#convert-toasts .convert-toast.state-done')).length > 0", 90000):
        fails.append("no toast said the fabula was written")
    # Asked of the server until the file is there, within 10 s (the page's own loop: `_raw` is a fetch).
    twin = d.js_await("(async () => { for (let i = 0; i < 40; i++) {"
                      " const r = await fetch('/api/file/raw?path=' + encodeURIComponent("
                      + json.dumps(FAB_POEM + ".fabulap.cosm") + ")); if (r.ok) return await r.text();"
                      " await new Promise((res) => setTimeout(res, 250)); } return null; })()", timeout=30)
    if not twin or "oes: fabula/1" not in twin or "flavour: fabulap" not in twin:
        fails.append(f"the verse twin did not land as a fabulap: {(twin or '')[:120]!r}")
    calls = d.js("window.__fabCalls") or []
    derive = [b for u, b in calls if "/api/fabula/derive" in u]
    if not derive or '"route":"local"' not in derive[-1] or '"what":"fabula"' not in derive[-1]:
        fails.append(f"the decompile did not go to /api/fabula/derive with what fabula and route local: {derive}")
    if any("/api/canon/derive" in u or "/api/canon/emf" in u or "/api/canon/compile" in u for u, _ in calls):
        fails.append("the page still called a retired /api/canon/ route")
    _reset(d)
    return fails


def scenario_fabulac_build_outline(d: Driver) -> list[str]:
    """A folder of Python: its option-click menu offers "build its fabulac…"
    → the card says there is none yet → build: no model here, so the job
    lands the outline (survey and history) and says, in the job's words,
    what waits → the stages read two landed → "take up again" is offered →
    "open the fabulac" opens it in the cosm viewer, which offers "build and
    compile…" and says it is an outline."""
    fails: list[str] = []
    _reset(d)
    d.js("(() => { showTreeContextMenu(40, 40, {kind: 'dir', path: %s, name: 'tiny-tool'}); return true; })()"
         % json.dumps(FAB_TINY))
    item = d.js("(() => { const b = document.querySelector('#tree-context-menu [data-act=\"fab-build\"]');"
                " return b ? b.textContent : null; })()")
    if not item:
        fails.append("a folder's menu has no \"build its fabulac…\"")
        d.js("hideTreeContextMenu()")
        d.js(f"fabFolderOpen('{FAB_TINY}')")
    else:
        d.click('#tree-context-menu [data-act="fab-build"]')
    _ready(d, _FAB_OK)
    first = d.js("(() => ({open: FAB.open, exists: FAB.build && FAB.build.exists, landed: FAB.build && FAB.build.landed,"
                 " go: document.getElementById('fab-go').textContent}))()") or {}
    if not first.get("open"):
        fails.append(f"the fabulac card did not open: {first}")
        _reset(d)
        return fails
    _click_when_ready(d, "#fab-go")
    if not _wait_js(d, "FAB.result !== null || FAB.error !== null", 90000):
        fails.append("the build did not finish")
        _reset(d)
        return fails
    _wait_js(d, "document.querySelectorAll('#fab-main ol.fab-stages li.landed').length >= 2", 8000)
    st = d.js("(() => ({error: FAB.error, msg: FAB.result && (FAB.result.message || (FAB.result.refusal || {}).message), refusal: !!(FAB.result && FAB.result.refusal),"
              " landed: FAB.build && FAB.build.landed, complete: FAB.build && FAB.build.complete,"
              " marks: Array.from(document.querySelectorAll('#fab-main ol.fab-stages li.landed')).length,"
              " says: document.querySelector('#fab-main').textContent,"
              " go: document.getElementById('fab-go').textContent,"
              " open: !document.getElementById('fab-open').hidden, fabulac: FAB.build && FAB.build.fabulac}))()") or {}
    if st.get("error"):
        fails.append(f"the build failed: {st.get('error')}")
    if st.get("landed") != 2 or st.get("complete") or st.get("marks") != 2:
        fails.append(f"a build by rules should land survey and history only: {st}")
    if not st.get("refusal") or not st.get("msg") or st.get("msg") not in (st.get("says") or ""):
        fails.append(f"the card does not say what waits in the job's words: {st}")
    if not st.get("open"):
        fails.append(f"no \"open the fabulac\" once it exists: {st}")
    _click_when_ready(d, "#fab-open")
    d.wait_for("#cosm-mode.open")
    _ready(d, _COSM_OK)
    cv = d.js("(() => ({btn: !document.getElementById('cosm-fab-btn').hidden,"
              " outline: !!document.querySelector('#cosm-rail .cosm-scaffold')}))()") or {}
    if not cv.get("btn") or not cv.get("outline"):
        fails.append(f"the fabulac in the cosm viewer should offer build and compile… and say it is an outline: {cv}")
    _reset(d)
    return fails


_FV_STATE = """(() => { const v = document.getElementById('fab-verse');
  const li = (s) => v.querySelector('li[data-fv-step="' + s + '"]');
  return {
    steps: v.querySelectorAll('ol.fv-steps > li').length,
    landed: v.querySelectorAll('ol.fv-steps > li.landed').length,
    axes: v.querySelectorAll('ul.fv-axes li').length,
    refused: !!(li('read-closely') && li('read-closely').querySelector('.fv-refused')),
    where: (li('read-closely') && (li('read-closely').querySelector('.fv-where') || {}).textContent) || '',
    go: (document.getElementById('fv-go') || {}).textContent || '',
    goOff: !!(document.getElementById('fv-go') || {}).disabled,
    result: (v.querySelector('.fv-result') || {}).textContent || '',
    form: (v.querySelector('.fv-form .fv-name') || {}).textContent || '',
    rules: v.querySelectorAll('.fv-form ul.fv-rules li').length,
    parts: v.querySelectorAll('.fv-parts ul.fv-list li').length,
    again: !!v.querySelector('.fv-parts .fv-meta'),
    hook: (v.querySelector('.fv-hook .fv-cue') || {}).textContent || '',
    cues: v.querySelectorAll('.fv-devices .fv-cue').length,
    questions: !!document.getElementById('fab-dlg-open'),
    vresult: !!FAB.vresult, verror: FAB.verror,
  }; })()"""


def scenario_fabulap_steps(d: Driver) -> list[str]:
    """0.7 (V2c): a lyric with no twin, agent-free on: the card's verse face
    shows the three steps (scan, hear, read closely with its seven axes) and
    read closely refuses plainly → "scan and hear" lands the two rules steps
    and says, in the job's words, what waits → what they found is drawn: the
    C:form with its rules, the lyric's parts (the chorus sung again), its hook,
    the devices' cues → the twin is a fabulap with a C:form → its questions
    are offered → agent-free off: read closely shows where the model runs,
    and the build offers to take up again."""
    fails: list[str] = []
    _reset(d)
    try:
        d.js_await("(async () => { await agentFreeSet(true); return true; })()")
        if not _wait_js(d, "agentFreeOn() && !AF_BUSY", 15000):
            fails.append("agent-free did not come on")
            return fails
        d.js_await(f"(async () => {{ await fabDecompileOpen('{FAB_LYRIC}', 'absent'); return true; }})()")
        _ready(d, _FAB_OK + " && FAB.verse !== null")
        st = d.js(_FV_STATE) or {}
        if st.get("steps") != 3 or st.get("axes") != 7:
            fails.append(f"the verse face should show three steps and read closely's seven axes: {st}")
        if not st.get("refused"):
            fails.append(f"agent-free: read closely should be refused plainly: {st}")
        if st.get("goOff"):
            fails.append(f"the build in steps is not offered: {st}")
        d.click("#fv-go")
        if not _wait_js(d, "FAB.vresult !== null || FAB.verror !== null", 90000):
            fails.append("the build in steps did not finish")
            return fails
        _wait_js(d, "document.querySelectorAll('#fab-verse ol.fv-steps > li.landed').length >= 2"
                    " && !!document.querySelector('#fab-verse .fv-form')", 8000)
        # the questions line is drawn when its own fetch answers (dlgFabLine), after the steps land
        _wait_js(d, "!!document.getElementById('fab-dlg-open')", 8000)
        st = d.js(_FV_STATE) or {}
        if st.get("verror"):
            fails.append(f"the build failed: {st.get('verror')}")
        if st.get("landed") != 2:
            fails.append(f"agent-free should land scan and hear only: {st}")
        if "agent-free is on" not in (st.get("result") or "") or "waits" not in (st.get("result") or ""):
            fails.append(f"the card does not say what waits, and why, in the job's words: {st}")
        if not st.get("form") or st.get("parts") != 5 or not st.get("again"):
            fails.append(f"the form and the lyric's parts (the chorus sung again) are not drawn: {st}")
        if st.get("hook") != "“Carry the light”" or not st.get("cues"):
            fails.append(f"the hook and the devices' cues are not drawn: {st}")
        if not st.get("questions"):
            fails.append(f"the fabulap's questions are not offered: {st}")
        twin = _raw(d, FAB_LYRIC + ".fabulap.cosm") or ""
        if "flavour: fabulap" not in twin or "C:form/" not in twin or "completeness: outline" not in twin:
            fails.append(f"the twin did not land as a fabulap outline with its C:form: {twin[:160]!r}")
        d.js("fabCardClose()")
        d.js_await("(async () => { await agentFreeSet(false); return true; })()")
        _wait_js(d, "!agentFreeOn() && !AF_BUSY", 15000)
        d.js_await(f"(async () => {{ await fabDecompileOpen('{FAB_LYRIC}', 'fresh'); return true; }})()")
        _ready(d, _FAB_OK + " && FAB.verse !== null && FAB.verse.landed === 2")
        st = d.js(_FV_STATE) or {}
        if st.get("refused") or not st.get("where"):
            fails.append(f"agent-free off: read closely should say where the model runs: {st}")
        if st.get("landed") != 2 or st.get("goOff"):
            fails.append(f"agent-free off: the outline stands and taking up again is offered: {st}")
    finally:
        d.js_await("(async () => { try { await agentFreeSet(false); } catch (e) {}"
                   " if (agentFreeOn()) await fetch('/api/ui-config', {method: 'POST',"
                   " headers: {'Content-Type': 'application/json'},"
                   " body: JSON.stringify({agent_free: false})}); return true; })()")
        _reset(d)
    return fails


def scenario_cshort_read(d: Driver) -> list[str]:
    """A built fabulac's card lists what it made → "open" on the cshort
    opens the viewer: the line that says enough never runs it, its files;
    a click on a .py file shows it as text in a <pre> → no control in the
    viewer offers to run, open a terminal or download → Esc closes the
    viewer only, and the card under it keeps the focus."""
    fails: list[str] = []
    _reset(d)
    d.js(f"fabFolderOpen('{FAB_TOOL}')")
    _ready(d, _FAB_OK)
    # The card reads its build before it paints what the build made: wait for the list it is about to read
    # (0.9, U1: the fixed 120 ms in `_ready` used to cover this, and lost once without it).
    _wait_js(d, "!!document.querySelector('#fab-compile ul.fab-made-list button[data-fab=\"view\"]')")
    rows = d.js("Array.from(document.querySelectorAll('#fab-compile ul.fab-made-list button[data-fab=\"view\"]'))"
                ".map((b) => b.dataset.fabPath)") or []
    if FAB_CSHORT not in rows:
        fails.append(f"the card does not list the cshort with open: {rows}")
        d.js(f"fabViewOpen('{FAB_CSHORT}')")
    else:
        d.click('#fab-compile button[data-fab="view"][data-fab-path="%s"]' % FAB_CSHORT)
    _ready(d, _FABV_OK)
    d.js("(() => { const b = Array.from(document.querySelectorAll('#fabv-body button[data-fab=\"file\"]'))"
         ".find((x) => /cli\\.py$/.test(x.dataset.fabPath)); if (b) b.click(); return true; })()")
    _wait_js(d, "FABV.file && /cli\\.py$/.test(FABV.file) && FABV.text !== null", 8000)
    v = d.js("(() => { const m = document.getElementById('cshort-modal');"
             " return {open: !m.classList.contains('hidden'), never: /never runs it/.test(m.textContent) || !!m.querySelector('.fabv-note strong'),"
             " pre: (m.querySelector('pre.fabv-code') || {}).textContent || '',"
             " files: m.querySelectorAll('button[data-fab=\"file\"]').length,"
             " risky: Array.from(m.querySelectorAll('button, a')).map((b) => b.textContent.trim().toLowerCase())"
             ".filter((x) => /^(run|execute|open in terminal|download)/.test(x))}; })()") or {}
    if not v.get("open") or v.get("files", 0) < 2:
        fails.append(f"the cshort viewer did not list its files: {v}")
    if "def " not in (v.get("pre") or ""):
        fails.append(f"a .py file is not shown as text in a <pre>: {(v.get('pre') or '')[:80]!r}")
    if v.get("risky"):
        fails.append(f"the viewer offers to run or download: {v.get('risky')}")
    d.key("Escape")
    _wait_js(d, "document.getElementById('cshort-modal').classList.contains('hidden')", 5000)
    after = d.js("(() => ({viewer: !document.getElementById('cshort-modal').classList.contains('hidden'),"
                 " card: !document.getElementById('fabula-modal').classList.contains('hidden'),"
                 " focus: document.getElementById('fabula-modal').contains(document.activeElement)}))()") or {}
    if after.get("viewer") or not after.get("card"):
        fails.append(f"Esc should close the viewer only: {after}")
    if not after.get("focus"):
        fails.append(f"the focus did not come back to the card: {after}")
    _reset(d)
    return fails


# ---------------------------------------------------------------------------
# 0.6 (U1b): the dialectic card — every kind answered by keyboard, a refusal
# in the server's words, a sitting sent and settled by rules; a holograph's
# card offers no cloud and never sends `who`
# ---------------------------------------------------------------------------

#: Every request the page makes, with its body, from here on (window.__dlgCalls).
_DLG_WIRE = ("(() => { window.__dlgCalls = []; if (!window.__dlgFetch) { window.__dlgFetch = window.fetch;"
             " window.fetch = (u, o) => { try { (window.__dlgCalls || []).push([String(u), o && o.body ? String(o.body) : '']); }"
             " catch (e) {} return window.__dlgFetch(u, o); }; } return true; })()")


def _dlg_lang(d: Driver) -> str:
    return d.js("I18N.lang") or "en"


def _tab_to(d: Driver, cond: str, most: int = 14) -> bool:
    """Tab (the keyboard, nothing else) until the focused element matches `cond`
    (a JS expression over `a`, the active element)."""
    for _ in range(most):
        if d.js(f"(() => {{ const a = document.activeElement; return !!a && ({cond}); }})()"):
            return True
        d.key("Tab")
    return bool(d.js(f"(() => {{ const a = document.activeElement; return !!a && ({cond}); }})()"))


def _dlg_check_text(d: Driver, i: int, want: str | None, ms: int = 6000) -> str:
    """The words beside question i once the live check has answered (`want` in them, or empty)."""
    cond = (f"((document.getElementById('dlg-chk-{i}') || {{}}).textContent || '').includes({json.dumps(want)})"
            if want else f"!((document.getElementById('dlg-chk-{i}') || {{}}).textContent || '').trim()"
                         f" && !DLG.timers.size")
    _wait_js(d, cond, ms)
    return d.js(f"(document.getElementById('dlg-chk-{i}') || {{}}).textContent || ''") or ""


_DLG_SHOWN = "Array.from(document.querySelectorAll('#dlg-main .dlg-q')).map((q) => q.dataset.dlgKey)"


def _dlg_shown(d: Driver) -> list[str]:
    return d.js(_DLG_SHOWN) or []


def _dlg_turned(d: Driver, before: list[str]) -> None:
    """After "keep these, and the next": the card shows other questions than `before`, and has stopped painting.
    The check after it says which ones; this only waits for the turn (0.9, U1: a fixed 200 ms)."""
    _wait_js(d, "JSON.stringify(%s) !== %s" % (_DLG_SHOWN, json.dumps(json.dumps(before, separators=(",", ":")))))
    _settle(d, "the dialectic card's next questions", _DLG_SHOWN)


def scenario_dialectic_answer_kinds(d: Driver) -> list[str]:
    """A fabulan with an open question of every kind, from the cosm viewer:
    questions (with its count) opens the card → each kind answered by keyboard
    alone (Tab, typing, arrows, Enter): text, a choice and its "other:", yes-no,
    a number (30 refused out of its range, in the server's words, then 5), a
    date (2019-13 refused, then 2019-06), a ref, a span, a whole item's
    question, and an open field answered "I don't know" → send the sitting:
    each question recorded in the server's words, written beside the twin →
    settle by rules: the job's message, and the item a model must read again
    listed as waiting → the wire: no `who`, the settle's route local."""
    fails: list[str] = []
    _reset(d)
    vol = DLG_ANSWER.format(lang=_dlg_lang(d))
    d.js(_DLG_WIRE)
    d.js(f"enterCosmMode({json.dumps(vol)})")
    d.wait_for("#cosm-mode.open")
    _ready(d, _COSM_OK)
    if not _wait_js(d, "!document.getElementById('cosm-dlg-btn').hidden", 8000):
        fails.append("the cosm viewer offers no questions button on a fabulan")
        _reset(d)
        return fails
    n = d.js("document.getElementById('cosm-dlg-n').textContent")
    if n != "9":
        fails.append(f"the toolbar should count 9 open questions, not {n!r}")
    d.focus("#cosm-dlg-btn")
    d.key("Enter")
    d.wait_for("#dialectic-modal:not(.hidden)")
    _ready(d, _DLG_OK)
    if not _focus_inside(d, "#dialectic-modal"):
        fails.append(f"the card did not take the focus: {_active(d)}")

    def step(name: str, cond: str) -> bool:
        if _tab_to(d, cond):
            return True
        fails.append(f"Tab never reached {name} (focus on {_active(d)})")
        return False

    # 1. text, and a choice with other:
    if step("the first answer", "a.id === 'dlg-in-0'"):
        d.type_text("An owner rang support twice in a week.")
    if step("the choice", "a.name === 'dlg-r-1'"):
        for _ in range(3):
            d.key("ArrowDown")                 # plain → warm → formal → other:
    if step("the other: field", "a.id === 'dlg-other-1'"):
        d.type_text("dry")
    _wait_js(d, "(() => { const x = DLG.drafts.get(DLG.vol).get('D:question/tone');"
                " return !!x && dlgValueOf(x) === 'dry' && !DLG.timers.size; })()")
    v = d.js("(() => { const x = DLG.drafts.get(DLG.vol).get('D:question/tone'); return x ? dlgValueOf(x) : null; })()")
    if v != "dry":
        fails.append(f"the choice's other: did not take the word typed: {v!r}")
    shown = _dlg_shown(d)
    if step("keep these, and the next", "a.id === 'dlg-next'"):
        d.key("Enter")
    _dlg_turned(d, shown)
    # 2. yes-no, and a number refused then right
    if _dlg_shown(d)[:2] != ["D:question/meant-to-reassure", "D:question/retry-hour"]:
        fails.append(f"the next pair is not yes-no and number: {_dlg_shown(d)}")
    if step("yes / no", "a.name === 'dlg-r-0'"):
        d.key("ArrowDown")
        d.key("ArrowLeft")                     # no → yes
    said = _dlg_check_text(d, 0, "true")
    if "true" not in said:
        fails.append(f"yes should be said back as written: true, not {said!r}")
    if step("the number", "a.id === 'dlg-in-1'"):
        d.type_text("30")
    said = _dlg_check_text(d, 1, "0 to 23")
    if "is not from 0 to 23" not in said:
        fails.append(f"30 should be refused in the server's words beside the field: {said!r}")
    if not d.js("document.getElementById('dlg-in-1').getAttribute('aria-invalid') === 'true'"):
        fails.append("the refused number is not marked aria-invalid")
    if d.js("!document.getElementById('dlg-chk-1').closest('[aria-live]') && document.getElementById('dlg-chk-1').getAttribute('aria-live') !== 'polite'"):
        fails.append("the check's words are not in a live region")
    d.focus("#dlg-in-1")
    d.key("Backspace")
    d.key("Backspace")
    d.type_text("5")
    _wait_js(d, "!(document.getElementById('dlg-chk-1').textContent || '').trim()", 6000)
    if (d.js("document.getElementById('dlg-chk-1').textContent") or "").strip():
        fails.append("5 is inside the range and should clear the refusal: "
                     + repr(d.js("[document.getElementById('dlg-in-1').value, document.getElementById('dlg-chk-1').textContent]")))
    shown = _dlg_shown(d)
    if step("keep these, and the next", "a.id === 'dlg-next'"):
        d.key("Enter")
    _dlg_turned(d, shown)
    # 3. a date refused then right, and a ref
    if step("the date", "a.id === 'dlg-in-0'"):
        d.type_text("2019-13")
    said = _dlg_check_text(d, 0, "not a date")
    if "not a date" not in said:
        fails.append(f"2019-13 should be refused as not a date: {said!r}")
    d.key("Backspace")
    d.key("Backspace")
    d.type_text("06")
    if step("the ref", "a.id === 'dlg-in-1'"):
        d.type_text("E:person/support-lead")
    _dlg_check_text(d, 1, None)
    shown = _dlg_shown(d)
    if step("keep these, and the next", "a.id === 'dlg-next'"):
        d.key("Enter")
    _dlg_turned(d, shown)
    # 4. a span, and a whole item's question
    if step("the span", "a.id === 'dlg-in-0'"):
        d.type_text("7")
    if step("the item's question", "a.id === 'dlg-in-1'"):
        d.type_text("Right, but the retry at five is part of it.")
    shown = _dlg_shown(d)
    if step("keep these, and the next", "a.id === 'dlg-next'"):
        d.key("Enter")
    _dlg_turned(d, shown)
    # 5. an open field, "I don't know"
    if step("I don't know", "a.id === 'dlg-alt-dont_know-0'"):
        d.key("Enter")
    if d.js("document.getElementById('dlg-alt-dont_know-0').getAttribute('aria-pressed')") != "true":
        fails.append("I don't know is not pressed")
    # send
    if step("send the sitting", "a.id === 'dlg-send'"):
        d.key("Enter")
    if not _wait_js(d, "DLG.sent !== null && !DLG.sending"
                       " && !document.querySelector('#dlg-sitting button[data-dlg=unhold]')", 15000):
        fails.append("the sitting was not sent")
        _reset(d)
        return fails
    sent = d.js("DLG.sent") or {}
    if sent.get("error"):
        fails.append(f"the sitting was refused: {sent.get('error')}")
    rows = sent.get("rows") or []
    if len(rows) != 9 or any(r.get("refused") for r in rows):
        fails.append(f"nine answers should be recorded, none refused: {rows}")
    shown = d.js("Array.from(document.querySelectorAll('#dlg-sitting .dlg-row-what')).map((x) => x.textContent)") or []
    # (An open field answered by its address comes back "answered" whatever was
    # said: the reply's entry for an address carries no state; see the lane note.)
    if len(shown) != 9 or not all("answered" in x or "unknown" in x for x in shown):
        fails.append(f"the card should say per question what was recorded, in the server's words: {shown}")
    written = sent.get("written") or ""
    if ".answers-" not in written or not _raw(d, written):
        fails.append(f"no answers volume was written beside the twin: {written!r}")
    # settle, by rules (no model here)
    if not _wait_js(d, "!!document.getElementById('dlg-settle-go')", 8000):
        fails.append("settle is not offered after the sitting")
        _reset(d)
        return fails
    if not d.js("!!document.querySelector('#dlg-settle .fab-model-line')"):
        fails.append("a fabula's settle should show the model line (here)")
    if step("settle the answers", "a.id === 'dlg-settle-go'"):
        d.key("Enter")
    if not _wait_js(d, "DLG.result !== null || DLG.jerror !== null", 30000):
        fails.append("the settle did not finish")
        _reset(d)
        return fails
    st = d.js("({res: DLG.result, err: DLG.jerror, settle: document.getElementById('dlg-settle').textContent})") or {}
    if st.get("err"):
        fails.append(f"the settle failed: {st.get('err')}")
    msg = (st.get("res") or {}).get("message") or ""
    if "settled" not in msg or msg not in (st.get("settle") or ""):
        fails.append(f"the card should say the settle's message: {msg!r}")
    _wait_js(d, "(DLG.data.sittings || []).length === 0 && (DLG.data.waiting || []).length > 0"
                " && !document.getElementById('dlg-settle-go')", 8000)
    wt = d.js("Array.from(document.querySelectorAll('#dlg-settle .dlg-row-what')).map((x) => x.textContent)") or []
    if not any("The close runs" in x for x in wt):
        fails.append(f"the whole item's answer should wait for a model to read The close runs again: {wt}")
    calls = d.js("window.__dlgCalls") or []
    ans = [b for u, b in calls if "/api/dialectic/answers" in u]
    if not ans or '"dont_know":true' not in ans[-1]:
        fails.append(f"I don't know was not sent as such: {ans[-1:]}")
    if not ans or '"who"' in ans[-1] or '"through":"person"' not in ans[-1]:
        fails.append(f"the sitting should go through person, with no who: {ans[-1:] }")
    stl = [b for u, b in calls if "/api/dialectic/settle" in u]
    if not stl or '"route":"local"' not in stl[-1]:
        fails.append(f"the settle should say route local: {stl}")
    _reset(d)
    return fails


def scenario_dialectic_holograph_no_cloud(d: Driver) -> list[str]:
    """With the cloud gate made to read open: a fabula's card offers the cloud
    for its settle (so the probe can see it) and a holograph's card never does —
    no model line, no route radio, before and after a sitting → the card says
    the questions are for the holder alone → an email address typed as an
    answer is refused in the server's words, beside the field, while typing and
    again when sent (the rest of the sitting kept) → nothing sent names a
    `who`, a `route` or a `model`."""
    fails: list[str] = []
    _reset(d)
    lang = _dlg_lang(d)
    holo = DLG_SELF_ASK.format(lang=lang)
    d.js(_DLG_WIRE)
    gate = ("(() => { const f = window.fetch; if (!window.__dlgGate) { window.__dlgGate = true;"
            " window.fetch = (u, o) => window.__dlgGate && String(u).startsWith('/api/fabula/models')"
            " ? Promise.resolve(new Response(JSON.stringify({agent_free: false, local: {running: false, model: 'g40-04', window: null},"
            " cloud: {open: true, model: 'cloud/test-model', window: 32768, reason: null}}),"
            " {headers: {'Content-Type': 'application/json'}})) : f(u, o); } return true; })()")
    d.js(gate)
    # the probe can see a cloud offer: a fabula with a sitting waiting
    d.js_await(f"(async () => {{ await dlgOpen({json.dumps(DLG_ANSWER.format(lang=lang))}); return true; }})()")
    _ready(d, _DLG_OK)
    d.js("(() => { DLG.result = {message: 'probe'}; DLG.mainKey = null; dlgPaint(); return true; })()")
    sitting = d.js("(DLG.data.sittings || []).length")
    if sitting and not d.js("!!document.querySelector('#dlg-settle input[name=\"dlg-route\"][value=\"cloud\"]')"):
        fails.append("with the gate open a fabula's settle should offer the cloud (the probe sees nothing)")
    d.js("dlgClose()")
    d.js_await(f"(async () => {{ await dlgOpen({json.dumps(holo)}); return true; }})()")
    _ready(d, _DLG_OK)

    def no_cloud(when: str) -> None:
        bad = d.js("(() => { const m = document.getElementById('dialectic-modal');"
                   " return {route: m.querySelectorAll('input[name=\"dlg-route\"]').length,"
                   " line: m.querySelectorAll('.fab-model-line').length,"
                   " cloud: /test-model/.test(m.textContent)}; })()") or {}
        if bad.get("route") or bad.get("line") or bad.get("cloud"):
            fails.append(f"a holograph's card offered a model or the cloud ({when}): {bad}")

    no_cloud("on opening")
    if not d.js("!!document.querySelector('#dlg-rules .dlg-holo strong')"):
        fails.append("a holograph's card does not say its questions are for the holder alone")
    if not _tab_to(d, "a.id === 'dlg-in-0'"):
        fails.append(f"Tab never reached the first answer (focus on {_active(d)})")
        _reset(d)
        return fails
    d.type_text("write to me at wren@example.com")
    said = _dlg_check_text(d, 0, "personal data")
    if "reads like personal data" not in said:
        fails.append(f"an email address should be refused in the server's words beside the field: {said!r}")
    if not _tab_to(d, "a.id === 'dlg-in-1'"):
        fails.append("Tab never reached the second answer")
    d.type_text("How the tides turn at the harbour mouth.")
    _wait_js(d, "!DLG.timers.size && (document.getElementById('dlg-in-1') || {}).value"
                " === 'How the tides turn at the harbour mouth.'")
    if _tab_to(d, "a.id === 'dlg-send'"):
        d.key("Enter")
    if not _wait_js(d, "DLG.sent !== null && !DLG.sending"
                       " && !document.querySelector('#dlg-sitting button[data-dlg=unhold]')", 15000):
        fails.append("the sitting was not sent")
        _reset(d)
        return fails
    rows = (d.js("DLG.sent") or {}).get("rows") or []
    if not any(r.get("refused") and "personal data" in (r.get("what") or "") for r in rows):
        fails.append(f"the email should come back refused in the server's words: {rows}")
    if not any(not r.get("refused") for r in rows):
        fails.append(f"the other answer should be kept: {rows}")
    kept = d.js("(() => { const x = DLG.drafts.get(DLG.vol); const k = x && Array.from(x.values()).find((y) => y.refused);"
                " return k ? dlgValueOf(k) : null; })()")
    if kept != "write to me at wren@example.com":
        fails.append(f"what was typed in the refused answer was lost: {kept!r}")
    no_cloud("after the sitting")
    if d.js("!!document.getElementById('dlg-settle-go')"):
        d.focus("#dlg-settle-go")
        d.key("Enter")
        _wait_js(d, "DLG.result !== null || DLG.jerror !== null", 15000)
    no_cloud("after settling")
    calls = d.js("window.__dlgCalls") or []
    for u, b in calls:
        if "/api/dialectic/" in u and any(k in b for k in ('"who"', '"route"', '"model"')):
            fails.append(f"a holograph's request named a who, a route or a model: {u} {b[:160]}")
    d.js("(() => { window.__dlgGate = false; return true; })()")
    _reset(d)
    d.reload()
    return fails


# ---------------------------------------------------------------------------
# 0.5.0: Thym — a run lands and its trace opens; a reading wears its label
# ---------------------------------------------------------------------------

def _raw(d: Driver, path: str) -> str | None:
    """A project file's text as the server reads it (None: not there)."""
    return d.js_await("(async () => { const r = await fetch('/api/file/raw?path=' + encodeURIComponent("
                      + json.dumps(path) + ")); return r.ok ? await r.text() : null; })()")


def scenario_thym_run_roundtrip(d: Driver) -> list[str]:
    """"run with…" on a text, rules mode, a program that asks no model: the
    programs are listed → choosing count-words plans it ("it can run") → run
    → the card shows what it made, and "show the trace" opens it in the cosm viewer, one record with its
    checks → what landed beside the text is in the tree."""
    fails: list[str] = []
    _reset(d)
    if not d.js_await("(async () => (await fetch('/api/thym/programs')).ok)()"):
        return ["GET /api/thym/programs did not answer (lane P1's route): the round trip cannot run"]
    d.js_await("(async () => { await thymRunOpen({input: %s}); return true; })()" % json.dumps(HARVEST))
    radio = '#thym-list input[value="%s"]' % THYM_RULES_PROGRAM
    if not _wait_js(d, "!!document.querySelector(%s)" % json.dumps(radio)):
        fails.append(f"the run card did not list {THYM_RULES_PROGRAM}: "
                     + str(d.js("document.getElementById('thym-list').innerText")))
        _reset(d)
        return fails
    # Each radio says its place (U1d: a project file at the top may share a shipped program's bare name).
    order = d.js("Array.from(document.querySelectorAll('#thym-list .thym-opt input')).map((i) => [i.value, i.dataset.where || ''])") or []
    places = [w for _v, w in order]
    if "shipped" in places and any(w != "shipped" for w in places[places.index("shipped"):]):
        fails.append(f"shipped programs should come after the project's: {order}")
    d.click(radio)
    if not _wait_js(d, "!!document.querySelector('#thym-plan .thym-fits') && !document.getElementById('thym-go').disabled"):
        fails.append("choosing the program did not show a plan that can run: "
                     + str(d.js("document.getElementById('thym-plan').innerText")))
        _reset(d)
        return fails
    cost = d.js("(document.querySelector('#thym-plan .thym-atem-line') || {}).textContent || ''") or ""
    if "count-words" not in cost:
        fails.append(f"the plan's cost line does not name the program: {cost!r}")
    d.click("#thym-go")
    # 0.6 (U1c): a landed run stays on the card with what it made; the trace is one button away.
    if not _wait_js(d, "!!document.querySelector('#thym-status [data-topen]') && !document.getElementById('thym-trace-btn').hidden", 20000):
        fails.append("the landed run did not show what it made on the card: "
                     + str(d.js("(document.getElementById('thym-status') || {}).innerText")))
    d.click("#thym-trace-btn")
    if not _wait_js(d, "document.getElementById('cosm-mode').classList.contains('open')"
                       " && /^thym(-run)?:/.test(String(COSM.path))"
                       " && !!document.querySelector('#cosm-body [data-kind=\"R/record\"] .cosm-card')", 20000):
        fails.append("the trace did not open in the cosm viewer: "
                     + str(d.js("({modal: document.getElementById('thym-status') && document.getElementById('thym-status').innerText,"
                                " cosm: COSM.path})")))
        _reset(d)
        return fails
    trace = d.js("(() => ({modal: !document.getElementById('thym-modal').classList.contains('hidden'),"
                 " records: document.querySelectorAll('#cosm-body [data-kind=\"R/record\"] .cosm-card').length,"
                 " checks: Array.from(document.querySelectorAll('#cosm-body .thym-checks li')).map((li) => li.className),"
                 " atem: (document.querySelector('#cosm-body .thym-trace-card .thym-atem-line') || {}).textContent || '',"
                 " outs: Array.from(document.querySelectorAll('#cosm-body .thym-trace-card a[data-open]')).map((a) => a.textContent)}))()") or {}
    if trace.get("modal"):
        fails.append("the run card stayed open over the trace")
    if trace.get("records") != 1:
        fails.append(f"a one-node program's trace should hold one record card: {trace}")
    if any(c != "ok" for c in trace.get("checks") or []):
        fails.append(f"a check failed on a deterministic run: {trace}")
    if "count-words" not in (trace.get("atem") or ""):
        fails.append(f"the trace's title line is not its atem: {trace.get('atem')!r}")
    outs = trace.get("outs") or []
    if not outs:
        fails.append(f"the trace card names no output landed beside the text: {trace}")
    for rel in outs:
        if not _wait_js(d, "!!document.querySelector('#tree li[data-path=' + JSON.stringify(%s) + ']')" % json.dumps(rel)):
            fails.append(f"{rel} landed beside the text but is not in the tree")
    _reset(d)
    return fails


def scenario_thym_read_labelled(d: Driver) -> list[str]:
    """A reading opened in the reader wears its label — "read through
    <name>" and the footer line — as a band under the header, at every size
    and face, for as long as it is open; the text it reads is untouched."""
    fails: list[str] = []
    _reset(d)
    text_before = _raw(d, EMF_TEXT)
    reading_before = _raw(d, THYM_READING)
    if text_before is None or reading_before is None:
        return [f"the seeded text or reading is missing: {EMF_TEXT} / {THYM_READING}"]
    d.js(f"openReadEdit('{THYM_READING}', {{size:'full', face:'read'}})")
    d.wait_for("#review-mode.open")
    d.wait_until(THYM_BAND_READY[1], "the reading's band", timeout=30)
    band = d.js("(() => { const b = document.getElementById('read-band-review');"
                " return {shown: !b.hidden, lead: b.querySelector('.read-band-lead').textContent,"
                " want: t('thym.band.lead', 'read through {name}').replace('{name}', 'null'),"
                " line: b.querySelector('.read-band-line').textContent,"
                " under: b.getBoundingClientRect().top >= document.getElementById('review-toolbar').getBoundingClientRect().bottom - 1,"
                " help: !!b.querySelector('[data-help=\"reading\"]')}; })()") or {}
    if not band.get("shown"):
        fails.append("the reading opened without its band")
    if band.get("lead") != band.get("want"):
        fails.append(f"the band should say {band.get('want')!r}: {band.get('lead')!r}")
    if band.get("line") != THYM_READING_FOOTER.strip("*"):
        fails.append(f"the band should carry the reading's footer line: {band.get('line')!r}")
    if not band.get("under"):
        fails.append("the band is hidden under the toolbar")
    if not band.get("help"):
        fails.append("the band has no (?) for the reading bubble")
    for step, want in (("reSetSize('mini')", "read-band-mini"), ("reSetFace('edit')", "read-band-mini"),
                       ("reSetSize('full')", "read-band-edit"), ("reSetFace('read')", "read-band-review")):
        d.js_await(f"(async () => {{ await {step}; return true; }})()")
        if not _wait_js(d, "!document.getElementById(%s).hidden" % json.dumps(want), 4000):
            fails.append(f"after {step} the band is not shown ({want})")
    d.js("_teardownReadEdit()")
    gone = d.js("['read-band-mini', 'read-band-review', 'read-band-edit']"
                ".every((id) => document.getElementById(id).hidden)")
    if not gone:
        fails.append("the band outlived the reading")
    if _raw(d, EMF_TEXT) != text_before:
        fails.append(f"{EMF_TEXT} changed: a reading must never touch its text")
    if _raw(d, THYM_READING) != reading_before:
        fails.append(f"{THYM_READING} changed by being read")
    _reset(d)
    return fails


# ---------------------------------------------------------------------------
# 0.5.0 (U2): a package made and sealed, its key shown once, a package unpacked
# ---------------------------------------------------------------------------

#: A key in the right shape that opens nothing.
_WRONG_KEY = "AAAA-BBBB-CCCC-DDDD-EEEE-FFFF"


def _sha_of(d: Driver, path: str) -> str | None:
    """The sha256 of a project file's text as the server reads it (utf-8)."""
    return d.js_await("(async () => { const r = await fetch('/api/file/raw?path=' + encodeURIComponent("
                      + json.dumps(path) + ")); if (!r.ok) return null;"
                      " const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(await r.text()));"
                      " return Array.from(new Uint8Array(buf)).map((b) => b.toString(16).padStart(2, '0')).join(''); })()")


def _unpack_status(d: Driver, path: str, key: str) -> int | None:
    """POST /api/canon/unpack straight to the route: its HTTP status."""
    return d.js_await("(async () => (await fetch('/api/canon/unpack', {method: 'POST', headers:"
                      " {'Content-Type': 'application/json'}, body: JSON.stringify({path: %s, key: %s})})).status)()"
                      % (json.dumps(path), json.dumps(key)))


def scenario_thym_package_roundtrip(d: Driver) -> list[str]:
    """"package…" on the orchard notes with the seal box ticked: the card says
    what goes in (the morph beside them found), the route packs by rule (no
    model here), the card lists both forms and the sealed file and shows the
    key once, large and monospaced with copy; esc and the backdrop only point
    at "I have it", no storage holds it, and it is the key that opens what it
    sealed; "I have it" closes the card and takes the key with it; the tree
    has all three, the sealed one with its lock. Then "unpack…" on the sealed
    copy that came in a folder of its own: no key and a wrong key are refused
    in the card in the route's words, the seeded key unpacks it, the text opens
    in the reader, and its bytes are the packed text's."""
    from . import server as uiserver

    fails: list[str] = []
    _reset(d)
    seeded_key = uiserver.THYM_SEALED_KEY
    if not seeded_key:
        return ["the seed holds no sealed package's key (server._seed_sealed did not run in this process)"]
    folder = EMF_TEXT.rsplit("/", 1)[0]
    want = {"package": f"{folder}/notes.package.cosm", "folder": f"{folder}/notes.thym",
            "sealed": f"{folder}/notes.thym.enc"}

    # --- package…, sealed too ---
    d.js_await("(async () => { await thymPackOpen(%s); return true; })()" % json.dumps(EMF_TEXT))
    if not _wait_js(d, "THYM_PACK.open && THYM_PACK.morph !== undefined"):
        _reset(d)
        return ["the package card did not open on the notes"]
    card = d.js("(() => ({parts: Array.from(document.querySelectorAll('#thym-pack-parts li')).map((li) => li.textContent),"
                " morph: THYM_PACK.morph, help: !!document.querySelector('#thym-pack-modal [data-help=\"package\"]')}))()") or {}
    if len(card.get("parts") or []) != 4:
        fails.append(f"the card should say the four things that go in: {card.get('parts')}")
    if card.get("morph") != THYM_MORPH:
        fails.append(f"the card should find the morph beside the notes ({THYM_MORPH}): {card.get('morph')!r}")
    if not card.get("help"):
        fails.append("the package card has no (?) for the package bubble")
    d.click("#thym-pack-seal")
    if d.js("THYM_PACK.seal") is not True:
        fails.append("ticking the seal box did not take")
    d.click("#thym-pack-go")
    if not _wait_js(d, "!THYM_PACK.busy && (!!THYM_PACK.result || !!THYM_PACK.error)", 20000):
        _reset(d)
        return fails + ["package… never answered: the card is still busy"]
    err = d.js("THYM_PACK.error")
    if err:
        _reset(d)
        return fails + [f"the package route refused: {err}"]
    got = d.js("(() => { const code = document.getElementById('thym-key-code'); const cs = getComputedStyle(code);"
               " return {result: THYM_PACK.result, key: code.textContent, shown: !document.getElementById('thym-pack-key').hidden,"
               " size: parseFloat(cs.fontSize), font: cs.fontFamily,"
               " once: (document.querySelector('#thym-pack-key .thym-key-once') || {}).textContent || '',"
               " copy: !!document.getElementById('thym-key-copy'),"
               " have: !document.getElementById('thym-pack-have').hidden,"
               " closers: !document.getElementById('thym-pack-close').hidden || !document.getElementById('thym-pack-x').hidden,"
               " landed: Array.from(document.querySelectorAll('#thym-pack-status code')).map((c) => c.textContent)}; })()") or {}
    res = got.get("result") or {}
    for part, rel in want.items():
        if res.get(part) != rel:
            fails.append(f"the route's {part} should be {rel}: {res.get(part)!r}")
        if rel not in (got.get("landed") or []):
            fails.append(f"the card does not list the {part} ({rel}): {got.get('landed')}")
    if "key" in res:
        fails.append("the card's result keeps a copy of the key")
    key = got.get("key") or ""
    if not re.fullmatch(r"[A-Z2-7]{4}(?:-[A-Z2-7]{4}){5}", key):
        fails.append(f"the key is not shown as six groups of four: {key!r}")
    if not got.get("shown") or (got.get("size") or 0) < 18 or "mono" not in str(got.get("font") or "").lower():
        fails.append(f"the key should show large and monospaced: {got.get('size')}px, {got.get('font')!r}")
    if not got.get("copy") or not got.get("once"):
        fails.append("the key has no copy button or no shown-once line")
    if not got.get("have") or got.get("closers"):
        fails.append("with the key showing, only “I have it” may close the card")
    stored = d.js("(() => { const out = []; for (const s of [localStorage, sessionStorage]) {"
                  " for (let i = 0; i < s.length; i++) { const k = s.key(i); out.push(k + '=' + s.getItem(k)); } }"
                  " return out.join('\\n') + '\\n' + document.cookie + '\\n' + document.title; })()") or ""
    if key and (key in stored or key.replace("-", "") in stored):
        fails.append("the key is in the page's storage, a cookie or the title")
    sealed_text = _raw(d, want["sealed"]) or ""
    if not sealed_text:
        fails.append(f"{want['sealed']} is not there to read")
    elif key and (key in sealed_text or key.replace("-", "") in sealed_text):
        fails.append("the key is written in the sealed file")
    d.key("Escape")
    d.js("(() => { document.querySelector('#thym-pack-modal .modal-backdrop').click(); return true; })()")
    after = d.js("({open: !document.getElementById('thym-pack-modal').classList.contains('hidden'),"
                 " same: THYM_PACK.key === document.getElementById('thym-key-code').textContent,"
                 " nudge: !document.getElementById('thym-key-nudge').hidden})") or {}
    if not after.get("open") or not after.get("same"):
        fails.append("esc or the backdrop closed the card while the key showed")
    if not after.get("nudge"):
        fails.append("esc while the key shows should say why the card stays")
    # The key the card showed is the one that opens the file it sealed: a wrong
    # key is the route's 400; this one gets past the cipher (409 here, since the
    # twin beside the notes differs from the package's re-written one).
    if _unpack_status(d, want["sealed"], _WRONG_KEY) != 400:
        fails.append("a wrong key should be refused with a 400")
    status = _unpack_status(d, want["sealed"], key)
    if status not in (200, 409):
        fails.append(f"the key the card showed does not open {want['sealed']}: HTTP {status}")
    for rel in (want["package"], want["folder"]):
        if not _wait_js(d, "!!document.querySelector('#tree li[data-path=' + JSON.stringify(%s) + ']')" % json.dumps(rel)):
            fails.append(f"{rel} landed but is not in the tree")
    if not _wait_js(d, "!!document.querySelector('#tree li[data-path=' + JSON.stringify(%s) + '] .tree-sealed-tag')"
                    % json.dumps(want["sealed"])):
        fails.append(f"{want['sealed']} is not in the tree with its lock")
    d.click("#thym-pack-have")
    gone = d.js("({hidden: document.getElementById('thym-pack-modal').classList.contains('hidden'),"
                " key: THYM_PACK.key, code: !!document.getElementById('thym-key-code')})") or {}
    if not gone.get("hidden") or gone.get("key") or gone.get("code"):
        fails.append(f"“I have it” should close the card and take the key with it: {gone}")

    # --- unpack… the sealed copy that came on its own ---
    target = THYM_SEALED.rsplit("/", 1)[0] + "/notes.md"
    d.js_await("(async () => { await thymUnpackOpen(%s); return true; })()" % json.dumps(THYM_SEALED))
    if not _wait_js(d, "THYM_PACK.open && THYM_PACK.parts !== null && !!document.getElementById('thym-unpack-key')"):
        _reset(d)
        return fails + ["the unpack card did not open on the sealed package with a key field"]
    rows = d.js("Array.from(document.querySelectorAll('#thym-pack-parts code')).map((c) => c.textContent)") or []
    if rows[:2] != [target, target + ".cosm"]:
        fails.append(f"the card should say the text and its twin land beside it: {rows}")
    for label, value, word in (("no key", "", "sealed"), ("a wrong key", _WRONG_KEY, "key")):
        d.js("(() => { document.getElementById('thym-unpack-key').value = %s; return true; })()" % json.dumps(value))
        d.click("#thym-pack-go")
        if not _wait_js(d, "!THYM_PACK.busy && !!THYM_PACK.error"):
            fails.append(f"unpacking with {label} was not refused in the card")
            continue
        said = d.js("({open: THYM_PACK.open, text: (document.querySelector('#thym-pack-status .thym-refusal') || {}).textContent || ''})") or {}
        if not said.get("open") or word not in said.get("text", ""):
            fails.append(f"unpacking with {label} should stay in the card with the route's words: {said}")
    d.js("(() => { document.getElementById('thym-unpack-key').value = ''; return true; })()")
    d.focus("#thym-unpack-key")
    d.type_text(seeded_key)
    d.key("Enter")
    if not _wait_js(d, "!THYM_PACK.open && document.getElementById('review-mode').classList.contains('open')"
                       " && RE_PATH === %s" % json.dumps(target), 20000):
        fails.append("the seeded key did not unpack it into the reader: "
                     + str(d.js("({open: THYM_PACK.open, error: THYM_PACK.error, path: typeof RE_PATH === 'string' ? RE_PATH : null})")))
        _reset(d)
        return fails
    packed = hashlib.sha256((uiserver.COSM_FIXTURES / "emf" / "notes.md").read_bytes()).hexdigest()
    if _sha_of(d, target) != packed or _sha_of(d, EMF_TEXT) != packed:
        fails.append(f"{target} is not byte for byte the text that was packed")
    orchard = uiserver.THYM_ORCHARD
    if orchard is not None:
        unpacked = orchard / uiserver.THYM_RECEIVED / "notes.md"
        if not unpacked.is_file() or unpacked.read_bytes() != (orchard / "notes.md").read_bytes():
            fails.append(f"on disk, {target} differs from {EMF_TEXT}")
    if not _wait_js(d, "!!document.querySelector('#tree li[data-path=' + JSON.stringify(%s) + ']')" % json.dumps(target)):
        fails.append(f"{target} was unpacked but is not in the tree")
    _reset(d)
    return fails


# ---------------------------------------------------------------------------
# 0.4.4: agent-free mode (docs/docoes-044-plan.md §13)
# ---------------------------------------------------------------------------

#: The slider's state as the page shows it, in one read.
_AF_STATE = """(() => {
  const sw = document.getElementById('am-ui-switch');
  const shown = (el) => !!el && getComputedStyle(el).display !== 'none';
  const order = Array.from(sw.querySelectorAll('.am-word'))
    .filter(shown).sort((a, b) => a.getBoundingClientRect().left - b.getBoundingClientRect().left)
    .map((w) => w.textContent);
  const phrase = Array.from(sw.querySelectorAll('.am-phrase')).filter(shown).map((w) => w.textContent);
  return {
    on: agentFreeOn(), busy: AF_BUSY,
    attr: document.documentElement.dataset.agentFree === '1',
    rv: document.documentElement.dataset.rv,
    checked: sw.getAttribute('aria-checked'),
    mirror: document.getElementById('am-model-switch').getAttribute('aria-checked'),
    phrases: sw.classList.contains('am-phrases'), order, phrase,
    want: {on: t('agentmode.on', 'agent free'), off: t('agentmode.off', 'free agent'),
           free: t('agentmode.free', 'free'), agent: t('agentmode.agent', 'agent')},
    toggle: shown(document.getElementById('toggle-readvisor')),
    panel: getComputedStyle(document.getElementById('readvisor-panel')).visibility,
    sections: Array.from(document.querySelectorAll('.sidebar-section'))
      .filter(shown).map((s) => s.dataset.section),
    badge: document.querySelector('#model-badge .cute').textContent,
    status: (document.getElementById('switch-status') || {}).textContent || '',
  }; })()"""


def scenario_agentfree_toggle(d: Driver) -> list[str]:
    """The slider turns agent-free on: everything that needs a model goes at
    once, the panel collapses and stays collapsed, the chat shortcuts and the
    composer are inert. Off again (by keyboard), the page restores and polls
    /api/llm-status for the model. Switched in the run's SCRATCH ui.json."""
    fails: list[str] = []
    _reset(d)
    d.js("rvSetState('open')")
    d.wait_idle()
    try:
        # --- on, through the real control --------------------------------
        d.js("openUIModal()")
        d.wait_for("#ui-modal:not(.hidden)")
        d.click("#am-ui-switch")
        if not _wait_js(d, "agentFreeOn() && !AF_BUSY", 15000):
            fails.append("the slider did not turn agent-free on (or its save never answered)")
            return fails
        _settle(d, "the slider's knob, words and column", _AF_STATE)
        st = d.js(_AF_STATE) or {}
        want = st.get("want") or {}
        if not (st.get("attr") and st.get("checked") == "true" and st.get("mirror") == "true"):
            fails.append(f"on: <html data-agent-free> / aria-checked on both copies not set: {st}")
        if st.get("phrases"):
            if st.get("phrase") != [want.get("on")]:
                fails.append(f"on: the phrase shown is {st.get('phrase')}, expected [{want.get('on')!r}]")
        elif st.get("order") != [want.get("agent"), want.get("free")]:
            fails.append(f"on: the words read {st.get('order')}, expected "
                         f"{[want.get('agent'), want.get('free')]} (they swap order)")
        if st.get("rv") != "closed" or st.get("panel") != "hidden":
            fails.append(f"on: the readvisor panel is {st.get('rv')}/{st.get('panel')}, expected closed/hidden")
        if st.get("toggle"):
            fails.append("on: #toggle-readvisor is still shown")
        if st.get("sections") != ["project"]:
            fails.append(f"on: the sidebar shows {st.get('sections')}, expected only the project tree")
        if st.get("badge") != want.get("on"):
            fails.append(f"on: the model badge says {st.get('badge')!r}, expected {want.get('on')!r}")
        saved = d.js_await("fetch('/api/ui-config').then((r) => r.json()).then((j) => j.agent_free)")
        if saved is not True:
            fails.append(f"on: the scratch ui config says agent_free={saved!r}")
        d.key("Escape")
        d.wait_gone("#ui-modal:not(.hidden)")
        # --- inert while on ------------------------------------------------
        inert = d.js_await("""(async () => {
          let sent = false;
          const spy = (e) => { if (e.detail && e.detail.elt && e.detail.elt.id === 'chat-form') sent = true; };
          document.body.addEventListener('htmx:beforeRequest', spy);
          const kd = (init) => document.dispatchEvent(new KeyboardEvent('keydown',
            Object.assign({bubbles: true, cancelable: true, metaKey: true}, init)));
          kd({key: '/', code: 'Slash'});
          kd({key: '/', code: 'Slash', shiftKey: true});
          kd({key: 'k', code: 'KeyK'});
          rvSetState('open');
          rvAsk();
          const msg = document.getElementById('message');
          msg.value = 'uicheck: this must never be sent';
          document.getElementById('chat-form').requestSubmit();
          // A negative (nothing is sent): 400 ms is the window a send would show in; there is no state to wait on.
          await new Promise((r) => setTimeout(r, 400));
          msg.value = '';
          document.body.removeEventListener('htmx:beforeRequest', spy);
          return {rv: document.documentElement.dataset.rv,
                  focus: (document.activeElement || {}).id || '', sent}; })()""") or {}
        if inert.get("rv") != "closed":
            fails.append(f"inert: ⌘/, ⇧⌘/, ⌘K, rvSetState or rvAsk opened the panel ({inert.get('rv')})")
        if inert.get("focus") == "message":
            fails.append("inert: the chat composer took focus while agent-free")
        if inert.get("sent"):
            fails.append("inert: the chat form posted /api/chat while agent-free")
        # --- off, by keyboard ----------------------------------------------
        d.js("(() => { window.__afPolls = 0; if (!window.__afFetch) { window.__afFetch = window.fetch;"
             " window.fetch = (u, o) => { if (String(u).startsWith('/api/llm-status')) window.__afPolls++;"
             " return window.__afFetch(u, o); }; } return true; })()")
        d.js("openUIModal()")
        d.wait_for("#ui-modal:not(.hidden)")
        d.focus("#am-ui-switch")
        d.key("Enter")
        if not _wait_js(d, "!agentFreeOn() && !AF_BUSY && window.__afPolls > 0"
                           " && LLM_STATUS && LLM_STATUS.agent_free === false", 15000):
            fails.append("off: Enter on the slider did not turn agent-free off, or "
                         "/api/llm-status was never polled after it")
        _settle(d, "the slider's knob, words and column", _AF_STATE)
        st = d.js(_AF_STATE) or {}
        want = st.get("want") or {}
        if st.get("attr") or st.get("checked") != "false" or st.get("mirror") != "false":
            fails.append(f"off: the page still says agent-free: {st}")
        if not st.get("phrases") and st.get("order") != [want.get("free"), want.get("agent")]:
            fails.append(f"off: the words read {st.get('order')}, expected "
                         f"{[want.get('free'), want.get('agent')]}")
        if st.get("rv") != "open" or not st.get("toggle"):
            fails.append(f"off: the panel was not given back (rv={st.get('rv')}, toggle shown={st.get('toggle')})")
        if st.get("sections") != ["paradigm", "roles", "skills", "project"]:
            fails.append(f"off: the sidebar shows {st.get('sections')}")
        if st.get("badge") == want.get("on"):
            fails.append("off: the model badge still says the agent-free word")
        if not st.get("status"):
            fails.append("off: the model window's status line said nothing about the model")
    finally:
        d.js_await("(async () => { if (window.__afFetch) { window.fetch = window.__afFetch;"
                   " delete window.__afFetch; } try { await agentFreeSet(false); } catch (e) {}"
                   " if (agentFreeOn()) await fetch('/api/ui-config', {method: 'POST',"
                   " headers: {'Content-Type': 'application/json'},"
                   " body: JSON.stringify({agent_free: false})}); return true; })()")
        _reset(d)
    return fails



# ---------------------------------------------------------------------------
# 0.6 (U1c): writing, checking, planning and running Thym
# ---------------------------------------------------------------------------

#: Every request the page makes from now on is written down (`window.__u1cWire`), to say what checking did not do.
_WIRE_ON = ("(() => { if (!window.__u1cWireOn) { const real = window.fetch; window.__u1cWireOn = true;"
            " window.fetch = (u, o) => { (window.__u1cWire = window.__u1cWire || []).push(String(u)); return real(u, o); }; }"
            " window.__u1cWire = []; return true; })()")


def _ed_text(d: Driver) -> str:
    return d.js("(document.querySelector('#thym-ed .thym-ed-state') || {}).textContent || ''") or ""


def _ed_restore(d: Driver) -> None:
    d.js("(() => { try { const ta = reEditTextarea(); if (ta) { ta.value = RE_PRISTINE; RE_EDIT_BUFFER = RE_PRISTINE; } }"
         " catch (e) {} return true; })()")


def scenario_thym_editor_checks(d: Driver) -> list[str]:
    """A program refused at line 9, written by keyboard: the strip says the compiler's own words at line 9
    (byte for byte what POST /api/thym/compile says) → F8 puts the caret on line 9, the whole line → typing
    a fix over it, the strip says it compiles, after a pause and with no click → shift+F8 does nothing once
    clean → checking asked nothing but the compile route: no plan, no run, no model."""
    fails: list[str] = []
    _reset(d)
    want = d.js_await("(async () => { const src = await (await fetch('/api/file/raw?path=' + encodeURIComponent(%s))).text();"
                      " const r = await fetch('/api/thym/compile', {method: 'POST', headers: {'Content-Type': 'application/json'},"
                      " body: JSON.stringify({text: src})}); return r.ok ? await r.json() : null; })()" % json.dumps(THYM_BROKEN))
    if not want or not want.get("refusal"):
        return [f"POST /api/thym/compile did not refuse {THYM_BROKEN}: {want}"]
    msg = want["refusal"]["message"]
    d.js(_WIRE_ON)
    d.js_await("(async () => { await openReadEdit(%s, {size: 'full', face: 'edit'}); return true; })()" % json.dumps(THYM_BROKEN))
    if not _wait_js(d, "!!document.querySelector('#thym-ed.refused')"):
        fails.append(f"the strip did not show the refusal: {_ed_text(d)!r}")
        _ed_restore(d)
        _reset(d)
        return fails
    said = _ed_text(d)
    if msg not in said:
        fails.append(f"the strip does not carry the compiler's words ({msg!r}): {said!r}")
    if str(THYM_BROKEN_LINE) not in (d.js("(document.querySelector('#thym-ed [data-ted=\"go\"]') || {}).textContent || ''") or ""):
        fails.append(f"the refusal's line is not line {THYM_BROKEN_LINE}: {said!r}")
    live = d.js("(document.querySelector('#thym-ed .thym-ed-state') || {}).getAttribute('aria-live')")
    if live != "polite":
        fails.append(f"the strip's words are not a polite live region: aria-live={live!r}")
    if "thym 1" not in (d.js("document.querySelector('#thym-ed .thym-ed-detail').textContent") or ""):
        fails.append("the strip does not say which version line the program reads")
    d.focus("#edit-textarea")
    d.js("(() => { const ta = document.getElementById('edit-textarea'); ta.setSelectionRange(0, 0); return true; })()")
    d.key("F8")
    sel = d.js("(() => { const ta = document.getElementById('edit-textarea');"
               " return {active: document.activeElement === ta, text: ta.value.slice(ta.selectionStart, ta.selectionEnd),"
               " line: ta.value.slice(0, ta.selectionStart).split('\\n').length}; })()") or {}
    if not sel.get("active") or sel.get("line") != THYM_BROKEN_LINE or "frobnicate" not in (sel.get("text") or ""):
        fails.append(f"F8 did not select line {THYM_BROKEN_LINE} in the editor: {sel}")
    d.type_text("  let x = words story")
    if not _wait_js(d, "!!document.querySelector('#thym-ed.clean')", 8000):
        fails.append(f"after typing a fix the strip did not say it compiles: {_ed_text(d)!r}")
    d.key("Shift+F8")
    still = d.js("document.activeElement && document.activeElement.id") or ""
    if still != "edit-textarea":
        fails.append(f"shift+F8 on a clean program moved focus to {still!r}")
    wire = d.js("window.__u1cWire || []") or []
    bad = [u for u in wire if re.search(r"/api/thym/(plan|run)\b|/api/chat|/api/fabula/(derive|compile)", u)]
    if bad:
        fails.append(f"checking a program asked for more than a compile: {bad}")
    if not any("/api/thym/compile" in u for u in wire):
        fails.append(f"the strip never asked the compiler: {wire}")
    _ed_restore(d)
    _reset(d)
    return fails


def scenario_thym_moves_put(d: Driver) -> list[str]:
    """The moves at hand, by keyboard: from the editor's strip, "the moves…" opens Thym at hand with the search
    focused → typing "cut" leaves the moves that say it → arrow down reaches cut's "put it in" → Enter closes the
    dialog and writes `cut short` at the caret, `short` selected for the person to rename, focus in the text →
    the strip checks again. Esc closes the dialog and gives focus back to the button that opened it."""
    fails: list[str] = []
    _reset(d)
    d.js_await("(async () => { await openReadEdit(%s, {size: 'full', face: 'edit'}); return true; })()" % json.dumps(THYM_TWO))
    if not _wait_js(d, "!!document.querySelector('#thym-ed.clean')"):
        fails.append(f"{THYM_TWO} did not compile clean in the strip: {_ed_text(d)!r}")
    d.js("(() => { const ta = document.getElementById('edit-textarea'); const at = ta.value.indexOf('  give n:');"
         " ta.focus(); ta.setSelectionRange(at, at); return true; })()")
    d.focus("#thym-ed [data-ted='moves']")
    d.key("Enter")
    if not _wait_js(d, "!document.getElementById('thym-ref-modal').classList.contains('hidden')"
                       " && document.activeElement && document.activeElement.id === 'thym-ref-q'"
                       " && !!document.querySelector('#thym-ref-list article.tref-move')"):
        fails.append("the moves did not open with the search focused: "
                     + str(d.js("({active: document.activeElement && document.activeElement.id,"
                                " body: (document.getElementById('thym-ref-body') || {}).innerText})")))
        _reset(d)
        return fails
    groups = d.js("Array.from(document.querySelectorAll('#thym-ref-list .thym-ref-group h4 code')).map((c) => c.textContent)") or []
    if not groups or groups[0] != "thym/1" or "fabula/1" not in groups:
        fails.append(f"the moves are not grouped by the format that declares them: {groups}")
    d.type_text("cut")
    if not _wait_js(d, "Array.from(document.querySelectorAll('#thym-ref-list article.tref-move')).every((a) =>"
                       " a.textContent.toLowerCase().includes('cut')) && !!document.querySelector('[data-tref-put=\"cut\"]')"):
        fails.append("searching for cut did not leave only the moves that say it")
    d.key("ArrowDown")
    if d.js("(document.activeElement || {}).dataset && document.activeElement.dataset.trefPut") != "cut":
        fails.append("arrow down from the search did not reach cut's \"put it in\": "
                     + str(d.js("document.activeElement && document.activeElement.outerHTML.slice(0, 120)")))
        d.focus("[data-tref-put='cut']")
    d.key("Enter")
    if not _wait_js(d, "document.getElementById('thym-ref-modal').classList.contains('hidden')"
                       " && document.activeElement && document.activeElement.id === 'edit-textarea'"):
        fails.append("\"put it in\" did not close the dialog and return to the text")
    got = d.js("(() => { const ta = document.getElementById('edit-textarea'); return {sel: ta.value.slice(ta.selectionStart,"
               " ta.selectionEnd), before: ta.value.slice(Math.max(0, ta.selectionStart - 4), ta.selectionStart)}; })()") or {}
    if got.get("sel") != "short" or not str(got.get("before", "")).endswith("cut "):
        fails.append(f"the call was not written at the caret with its operand selected: {got}")
    # Esc gives focus back to the opener.
    d.focus("#thym-ed [data-ted='moves']")
    d.key("Enter")
    _wait_js(d, "!document.getElementById('thym-ref-modal').classList.contains('hidden')")
    d.js("(() => { const q = document.getElementById('thym-ref-q'); if (q) { q.value = ''; q.dispatchEvent(new Event('input', {bubbles: true})); } return true; })()")
    d.key("Escape")
    if not _wait_js(d, "document.getElementById('thym-ref-modal').classList.contains('hidden')"
                       " && document.activeElement && document.activeElement.dataset.ted === 'moves'", 4000):
        fails.append("Esc did not close Thym at hand and return focus to \"the moves…\": "
                     + str(d.js("document.activeElement && document.activeElement.outerHTML.slice(0, 120)")))
    _ed_restore(d)
    _reset(d)
    return fails


def scenario_thym_run_folder_outputs(d: Driver) -> list[str]:
    """Run with… a thym 1 program that takes a folder and a short, inputs typed by keyboard: one field per input,
    the folder field offering the project's folders → the plan reads the loop with its passes, the folder's files
    and the two outputs and where they land → run → the card stays, both outputs by name with "open" → the
    landed files are in the tree → opened again, the program remembers what it was given."""
    fails: list[str] = []
    _reset(d)
    d.js_await("(async () => { localStorage.removeItem('enough.thym.inputs'); await thymRunOpen({program: %s});"
               " return true; })()" % json.dumps(THYM_TWO))
    if not _wait_js(d, "document.querySelectorAll('#thym-inputs input[data-take]').length === 2"
                       " && document.activeElement && document.activeElement.dataset.take === 'repo'"):
        fails.append("the card did not show two inputs with the first focused: "
                     + str(d.js("(document.getElementById('thym-inputs') || {}).innerText")))
        _reset(d)
        return fails
    offered = d.js("Array.from(document.querySelectorAll('#thym-in-0-dl option')).map((o) => o.value)") or []
    if THYM_REPO not in offered or any(not v.endswith("/") for v in offered):
        fails.append(f"the folder input does not offer the project's folders only: {offered[:8]}")
    d.type_text(THYM_REPO)
    d.key("Tab")
    d.type_text(THYM_LONG)
    d.key("Enter")
    if not _wait_js(d, "!!document.querySelector('#thym-plan ol.thym-plan-read') && !document.getElementById('thym-go').disabled", 60000):
        fails.append("the plan did not come: " + str(d.js("(document.getElementById('thym-plan') || {}).innerText")))
        _reset(d)
        return fails
    plan = d.js("document.getElementById('thym-plan').innerText") or ""
    # the loop's line by its number (the words around it are the UI language's)
    lines = d.js("Array.from(document.querySelectorAll('#thym-plan ol.thym-plan-read .thym-plan-line'))"
                 ".map((x) => (x.textContent.match(/\\d+/) || [''])[0])") or []
    if "9" not in lines:
        fails.append(f"the plan does not show the loop at line 9: {lines}")
    for want in ("little-repo.n.", "little-repo.listing."):
        if want not in plan:
            fails.append(f"the plan does not say {want!r}: {plan!r}")
    if not d.js("!!document.querySelector('#thym-plan .thym-plan-sub')"):
        fails.append("the plan says nothing of the loop or the folder it reads")
    d.focus("#thym-go")
    d.key("Enter")
    if not _wait_js(d, "document.querySelectorAll('#thym-status [data-topen]').length === 2", 90000):
        fails.append("a landed run did not list its two outputs: "
                     + str(d.js("(document.getElementById('thym-status') || {}).innerText")))
        _reset(d)
        return fails
    names = d.js("Array.from(document.querySelectorAll('#thym-status ul.thym-outs li > code')).map((c) => c.textContent)") or []
    if names != ["n", "listing"]:
        fails.append(f"the outputs are not shown by name in the program's order: {names}")
    if d.js("document.activeElement && document.activeElement.dataset.topen") is None:
        fails.append("focus did not move to the first output's open")
    for rel in ("orchard/little-repo.n.txt", "orchard/little-repo.listing.md"):
        if not _wait_js(d, "!!document.querySelector('#tree li[data-path=' + JSON.stringify(%s) + ']')" % json.dumps(rel)):
            fails.append(f"{rel} landed but is not in the tree")
    d.key("Escape")
    _wait_js(d, "document.getElementById('thym-modal').classList.contains('hidden')")
    d.js_await("(async () => { await thymRunOpen({program: %s}); return true; })()" % json.dumps(THYM_TWO))
    _wait_js(d, "document.querySelectorAll('#thym-inputs input[data-take]').length === 2")
    kept = d.js("Array.from(document.querySelectorAll('#thym-inputs input[data-take]')).map((i) => i.value)") or []
    if kept != [THYM_REPO, THYM_LONG]:
        fails.append(f"opened again, the program did not remember its inputs: {kept}")
    _reset(d)
    return fails


def scenario_thym_shipped_copy(d: Driver) -> list[str]:
    """The shipped programs are a place to start: the programs tab lists all nine with their why: lines → "copy
    into this project to change it" on tighten writes a copy in the project's programs/, byte for byte the shipped
    source, and opens it in the editor saying it is a copy → the shipped file is untouched."""
    fails: list[str] = []
    _reset(d)
    shipped = d.js_await("(async () => { const r = await fetch('/api/thym/programs'); const j = await r.json();"
                         " return j.programs.filter((p) => p.where === 'shipped').length; })()")
    before = d.js_await("(async () => (await (await fetch('/api/thym/program?path=tighten.thym')).json()).source)()")
    d.js("(() => { thymRefOpen('programs'); return true; })()")
    if not _wait_js(d, "document.querySelectorAll('#thym-ref-list article.tref-prog').length > 0"):
        fails.append("the programs tab listed nothing")
        _reset(d)
        return fails
    listed = d.js("document.querySelectorAll('#thym-ref-list article.tref-prog').length")
    if listed != shipped:
        fails.append(f"the programs tab lists {listed} programs; {shipped} are shipped")
    whys = d.js("document.querySelectorAll('#thym-ref-list article.tref-prog p.tref-says').length")
    if whys != shipped:
        fails.append(f"{whys} of {shipped} programs show their why: line")
    d.click("[data-tref-copy='tighten.thym']")
    if not _wait_js(d, "typeof RE_PATH === 'string' && /^programs\\/tighten(-\\d+)?\\.thym$/.test(RE_PATH) && RE_FACE === 'edit'"
                       " && !!document.querySelector('#thym-ed.clean')", 12000):
        fails.append("the copy did not open in the editor: " + str(d.js("({path: RE_PATH, face: RE_FACE})")))
        _reset(d)
        return fails
    copy = d.js("RE_PATH")
    text = _raw(d, copy)
    if text != before:
        fails.append(f"{copy} is not the shipped source byte for byte")
    if "tighten.thym" not in (d.js("document.querySelector('#thym-ed .thym-ed-detail').textContent") or ""):
        fails.append("the editor does not say the program is a copy of tighten.thym")
    shipped_now = d.js_await("(async () => { const r = await fetch('/api/thym/programs'); const j = await r.json();"
                             " const p = j.programs.find((x) => x.where === 'shipped' && x.rel === 'tighten.thym');"
                             " return p ? p.name : null; })()")
    if shipped_now != "tighten":
        fails.append(f"the shipped tighten is not listed as it was: {shipped_now!r}")
    _reset(d)
    return fails


def scenario_thym_settle_from_dialectic(d: Driver) -> list[str]:
    """The dialectic's second run, offered where it makes sense: on a fabula with a sitting, the card offers
    settle-the-answers on that sitting → the run card opens on the shipped program with its fabula and the
    sitting's answers given, and its plan (here: refused, no model, at its statement) shows before anything runs."""
    fails: list[str] = []
    _reset(d)
    d.js_await("(async () => { await dlgOpen(%s); return true; })()" % json.dumps(DLG_SITTING))
    if not _wait_js(d, "!!document.querySelector('[data-dlg=\"thym-settle\"]')", 10000):
        fails.append("the dialectic card does not offer settle-the-answers on its sitting: "
                     + str(d.js("(document.getElementById('dlg-body') || document.getElementById('dialectic-modal') || {}).innerText")))
        _reset(d)
        return fails
    said = d.js("document.querySelector('[data-dlg=\"thym-settle\"]').dataset.dlgPath")
    d.click("[data-dlg='thym-settle']")
    if not _wait_js(d, "!document.getElementById('thym-modal').classList.contains('hidden')"
                       " && !!document.querySelector('#thym-plan .thym-refusal, #thym-plan ol.thym-plan-read')", 12000):
        fails.append("the run card did not open with a plan")
        _reset(d)
        return fails
    got = d.js("Object.fromEntries(Array.from(document.querySelectorAll('#thym-inputs input[data-take]')).map((i) => [i.dataset.take, i.value]))") or {}
    if got.get("f") != DLG_SITTING or got.get("said") != said:
        fails.append(f"the program's inputs are not the fabula and the sitting: {got}")
    if d.js("document.getElementById('dialectic-modal').classList.contains('hidden')") is not True:
        fails.append("the dialectic card stayed open under the run card")
    _reset(d)
    return fails


#: Every request from now on is written down with its body (`window.__u1dWire`: `[{url, body}]`), to say what the
#: page sent the routes (a list as a JSON array; `where`).
_WIRE_BODIES_ON = ("(() => { window.__u1dWire = []; if (!window.__u1dWireOn) { const real = window.fetch; window.__u1dWireOn = true;"
                   " window.fetch = (u, o) => { let b = null; try { b = o && typeof o.body === 'string' ? JSON.parse(o.body) : null; }"
                   " catch (e) { b = null; } (window.__u1dWire = window.__u1dWire || []).push({url: String(u), body: b});"
                   " return real(u, o); }; } return true; })()")


def _wire(d: Driver, pattern: str) -> list[dict]:
    """The requests written down since `_WIRE_BODIES_ON` whose URL matches `pattern` (a regex), in order."""
    rows = d.js("window.__u1dWire || []") or []
    return [r for r in rows if re.search(pattern, str(r.get("url", "")))]


def scenario_thym_run_list(d: Driver) -> list[str]:
    """Run with… a program that takes a list (0.6, U1d), by keyboard: one member field, focused, offering only
    what fits a member (shorts) → typed + Tab reaches "add another" → Enter adds a second field, focused → typed +
    Enter plans with both members sent as a JSON array in that order → the plan reads them in order, its loop at
    most two passes, and each output's path from the plan's `writes` → run lands both outputs, the notes joined
    in the order given → reopened, both members remembered in order → "remove" on the first leaves the second,
    focus in the list, planned on it alone."""
    fails: list[str] = []
    _reset(d)
    d.js(_WIRE_BODIES_ON)
    d.js_await("(async () => { localStorage.removeItem('enough.thym.inputs'); await thymRunOpen({program: %s});"
               " return true; })()" % json.dumps(THYM_LIST))
    if not _wait_js(d, "document.querySelectorAll('#thym-inputs input[data-member]').length === 1"
                       " && document.activeElement && document.activeElement.dataset.member === '0'"):
        fails.append("the card did not show one member field, focused: "
                     + str(d.js("(document.getElementById('thym-inputs') || {}).innerText")))
        _reset(d)
        return fails
    if d.js("document.querySelector('#thym-inputs .thym-in-list').getAttribute('role')") != "group":
        fails.append("the list input is not a labelled group")
    offered = d.js("Array.from(document.querySelectorAll('#thym-in-0-dl option')).map((o) => o.value)") or []
    if THYM_LONG not in offered or any(v.endswith("/") or v.endswith(".cosm") for v in offered):
        fails.append(f"a member of a list of shorts is offered what does not fit: {offered[:8]}")
    d.type_text(THYM_LONG)
    d.key("Tab")
    if d.js("(document.activeElement || {}).dataset && document.activeElement.dataset.tinAdd") != "notes":
        fails.append("Tab from the member did not reach \"add another\": "
                     + str(d.js("document.activeElement && document.activeElement.outerHTML.slice(0, 120)")))
        d.focus("[data-tin-add='notes']")
    d.key("Enter")
    if not _wait_js(d, "document.querySelectorAll('#thym-inputs input[data-member]').length === 2"
                       " && document.activeElement && document.activeElement.dataset.member === '1'", 4000):
        fails.append("\"add another\" did not add a second member field with focus in it")
        _reset(d)
        return fails
    d.type_text(THYM_HARVEST)
    d.key("Enter")
    if not _wait_js(d, "document.querySelectorAll('#thym-plan ol.thym-plan-members li').length === 2"
                       " && !document.getElementById('thym-go').disabled", 60000):
        fails.append("the plan did not come with two members: " + str(d.js("(document.getElementById('thym-plan') || {}).innerText")))
        _reset(d)
        return fails
    sent = [r.get("body") or {} for r in _wire(d, r"/api/thym/plan$")]
    last = sent[-1].get("inputs", {}).get("notes") if sent else None
    if last != [THYM_LONG, THYM_HARVEST]:
        fails.append(f"the list was not sent as a JSON array in its order: {last!r}")
    shown = d.js("Array.from(document.querySelectorAll('#thym-plan ol.thym-plan-members li')).map((l) => l.textContent)") or []
    if shown != [THYM_LONG, THYM_HARVEST]:
        fails.append(f"what it reads does not show the members in order: {shown}")
    most = d.js("(() => { const p = THYM_PICK.plan && THYM_PICK.plan.plan; const n = p && (p.nodes || []).find((x) => x.members);"
                " return n ? n.members.at_most : null; })()")
    if most != 2:
        fails.append(f"the plan's loop is not at most two passes: {most!r}")
    paths = d.js("Array.from(document.querySelectorAll('#thym-plan ul.thym-plan-io > li > .thym-plan-path')).map((x) => x.textContent)") or []
    want = [w.get("rel") for w in (d.js("(THYM_PICK.plan && THYM_PICK.plan.writes) || []") or [])]
    if not want or paths != want or not all(str(p).endswith(".md") for p in paths):
        fails.append(f"what it will write is not the plan's writes, extension included: shown {paths}, writes {want}")
    d.focus("#thym-go")
    d.key("Enter")
    if not _wait_js(d, "document.querySelectorAll('#thym-status [data-topen]').length === 2", 90000):
        fails.append("a landed run did not list its two outputs: "
                     + str(d.js("(document.getElementById('thym-status') || {}).innerText")))
        _reset(d)
        return fails
    landed = d.js("(THYM_PICK.result && THYM_PICK.result.outputs || []).map((o) => o.rel)") or []
    if landed != want:
        fails.append(f"the run landed {landed}; its plan said {want}")
    allp = next((p for p in landed if p and ".all." in p), None)
    text = _raw(d, allp) if allp else None
    long_at = (text or "").find("A short line.")
    harvest_at = (text or "").find("The harvest list")
    if text is None or long_at < 0 or harvest_at < 0 or long_at > harvest_at:
        fails.append(f"{allp} does not hold the notes joined in the order given: {(text or '')[:80]!r}")
    d.key("Escape")
    _wait_js(d, "document.getElementById('thym-modal').classList.contains('hidden')")
    d.js(_WIRE_BODIES_ON)
    d.js_await("(async () => { await thymRunOpen({program: %s}); return true; })()" % json.dumps(THYM_LIST))
    _wait_js(d, "document.querySelectorAll('#thym-inputs input[data-member]').length === 2")
    kept = d.js("Array.from(document.querySelectorAll('#thym-inputs input[data-member]')).map((i) => i.value)") or []
    if kept != [THYM_LONG, THYM_HARVEST]:
        fails.append(f"opened again, the list was not remembered in its order: {kept}")
    if d.js("document.querySelectorAll('#thym-inputs [data-tin-remove]').length") != 2:
        fails.append("each of two members does not have its remove")
    d.focus("[data-tin-remove='notes'][data-member='0']")
    d.key("Enter")
    if not _wait_js(d, "document.querySelectorAll('#thym-inputs input[data-member]').length === 1"
                       " && document.activeElement && document.activeElement.dataset.member === '0'", 4000):
        fails.append("remove did not leave one member with focus in it")
    if not _wait_js(d, "(window.__u1dWire || []).some((r) => /\\/api\\/thym\\/plan$/.test(r.url) && r.body && r.body.inputs"
                       " && JSON.stringify(r.body.inputs.notes) === %s)" % json.dumps(json.dumps([THYM_HARVEST])), 20000):
        fails.append("after remove the plan was not asked on the one member left: "
                     + str([r.get("body") for r in _wire(d, r"/api/thym/plan$")]))
    _reset(d)
    return fails


def scenario_thym_moves_route(d: Driver) -> list[str]:
    """The moves come from the server (0.6, U1d; S4's GET /api/thym/moves), no stand-in: Thym at hand lists every
    move the route lists for thym 1, grouped in its owners' order; a move another format extends (`project`, which
    Ascribe extends with `as isograph`) says what that format adds; switched to thym 0, the count is the route's
    for thym 0 and the extension is gone."""
    fails: list[str] = []
    _reset(d)
    d.js(_WIRE_BODIES_ON)
    route = d.js_await("(async () => { const o = {}; for (const v of [0, 1]) { const r = await fetch('/api/thym/moves?version=' + v);"
                       " if (!r.ok) return {error: r.status}; o[v] = (await r.json()).moves; } return o; })()") or {}
    if "error" in route or not route.get("1"):
        fails.append(f"GET /api/thym/moves does not answer: {route}")
        return fails
    d.js("(() => { THYM_REF.moves.clear(); thymRefOpen('moves'); return true; })()")
    if not _wait_js(d, "document.querySelectorAll('#thym-ref-list article.tref-move').length > 0"):
        fails.append("the moves tab listed nothing: " + str(d.js("(document.getElementById('thym-ref-body') || {}).innerText")))
        _reset(d)
        return fails
    if not _wire(d, r"/api/thym/moves\?version=1$"):
        fails.append("the page did not ask the server for the moves")
    if d.js("!!window.__thymMovesStub"):
        fails.append("a stand-in answered for the moves")
    names = d.js("Array.from(document.querySelectorAll('#thym-ref-list article.tref-move')).map((a) => a.dataset.move)") or []
    if names != [m["name"] for m in route["1"]]:
        fails.append(f"the page does not list the route's thym 1 moves in its order ({len(names)} of {len(route['1'])})")
    ext = d.js("(() => { const a = document.querySelector('#thym-ref-list article.tref-move[data-move=\"project\"]');"
               " const p = a && a.querySelector('p.tref-ext'); return p ? p.textContent : null; })()")
    if not ext or "isograph" not in ext or "project" not in ext:
        fails.append(f"project in thym 1 does not say what Ascribe adds to it: {ext!r}")
    d.click("input[name='thym-ref-v'][value='0']")
    if not _wait_js(d, "document.querySelectorAll('#thym-ref-list article.tref-move').length === %d" % len(route.get("0") or [])):
        fails.append(f"thym 0 does not list the route's {len(route.get('0') or [])} moves")
    if d.js("!!document.querySelector('#thym-ref-list article.tref-move[data-move=\"project\"] p.tref-ext')"):
        fails.append("project in thym 0 still says an extension the thym 0 view does not have")
    _reset(d)
    return fails


def scenario_thym_same_name(d: Driver) -> list[str]:
    """A shipped program and a project file of one name (0.6, U1d; S4's `where`): run with… lists both, each
    saying where it is from → choosing the shipped one reads, asks for and plans the shipped one's input (a
    volume), `where: shipped` on the wire → choosing the project's reads its own input (a short), `where:
    project` → the program page of each shows its own why: and its own acts (copy for the shipped, edit for the
    project's) → copy into this project copies the shipped source byte for byte to programs/."""
    fails: list[str] = []
    _reset(d)
    d.js(_WIRE_BODIES_ON)
    d.js_await("(async () => { localStorage.removeItem('enough.thym.inputs'); await thymRunOpen({input: %s});"
               " return true; })()" % json.dumps(THYM_LONG))
    sel = "#thym-list input[name='thym-opt'][value=%s]" % json.dumps(THYM_SAME)
    if not _wait_js(d, "document.querySelectorAll(%s).length === 2" % json.dumps(sel)):
        fails.append("run with… does not list both programs named " + THYM_SAME + ": "
                     + str(d.js("Array.from(document.querySelectorAll('#thym-list input')).map((i) => i.value + '@' + (i.dataset.where || ''))")))
        _reset(d)
        return fails
    wheres = d.js("Array.from(document.querySelectorAll(%s)).map((i) => [i.dataset.where,"
                  " i.closest('label').querySelector('.thym-where').textContent])" % json.dumps(sel)) or []
    if sorted(w[0] for w in wheres) != ["project", "shipped"] or wheres[0][1] == wheres[1][1]:
        fails.append(f"the two are not each said to be from their place: {wheres}")
    d.click(sel + "[data-where='shipped']")
    if not _wait_js(d, "THYM_PICK.where === 'shipped' && !!document.querySelector('#thym-inputs input[data-take=\"h\"]')", 12000):
        fails.append("choosing the shipped one did not ask for its input h: "
                     + str(d.js("(document.getElementById('thym-inputs') || {}).innerText")))
    if not _wire(d, r"/api/thym/program\?path=open-house\.thym&where=shipped$"):
        fails.append("the shipped one's source was not read with where=shipped: " + str([r["url"] for r in _wire(d, r"/api/thym/")]))
    d.focus("#thym-inputs input[data-take='h']")
    d.type_text(HOLOTYPE)
    d.key("Enter")
    if not _wait_js(d, "(window.__u1dWire || []).some((r) => /\\/api\\/thym\\/plan$/.test(r.url) && r.body"
                       " && r.body.where === 'shipped' && r.body.inputs && r.body.inputs.h === %s)" % json.dumps(HOLOTYPE), 20000):
        fails.append("the shipped one was not planned with where: shipped: " + str([r.get("body") for r in _wire(d, r"/api/thym/plan$")]))
    if d.js("document.querySelectorAll(%s).length" % json.dumps(sel + ":checked")) != 1:
        fails.append("both radios of one name show as chosen")
    d.click(sel + "[data-where='project']")
    if not _wait_js(d, "THYM_PICK.where === 'project' && (document.querySelector('#thym-inputs input[data-take=\"s\"]') || {}).value === %s"
                       % json.dumps(THYM_LONG), 12000):
        fails.append("choosing the project's did not ask for its own input s, given the text: "
                     + str(d.js("(document.getElementById('thym-inputs') || {}).innerText")))
    if not _wait_js(d, "(window.__u1dWire || []).some((r) => /\\/api\\/thym\\/plan$/.test(r.url) && r.body"
                       " && r.body.where === 'project' && r.body.inputs && r.body.inputs.s === %s)" % json.dumps(THYM_LONG), 20000):
        fails.append("the project's was not planned with where: project")
    d.key("Escape")
    _wait_js(d, "document.getElementById('thym-modal').classList.contains('hidden')")
    for where, why, act in (("project", "project's own", "edit-program"), ("shipped", "what the house sells", "copy-program")):
        d.js_await("(async () => { await enterProgramDoc(%s, {where: %s, density: 'atem'}); return true; })()"
                   % (json.dumps(THYM_SAME), json.dumps(where)))
        if not _wait_js(d, "!!document.querySelector('#docs-body .thym-doc-acts')", 12000):
            fails.append(f"the {where} program's page did not open")
            continue
        body = d.js("document.getElementById('docs-body').innerText") or ""
        if why not in body:
            fails.append(f"the {where} program's page is not the {where} one: {body[:120]!r}")
        if not d.js("!!document.querySelector('#docs-body .thym-doc-acts [data-tact=%s]')" % json.dumps(act)):
            fails.append(f"the {where} program's page does not offer {act}")
        if d.js("(document.querySelector('#docs-body .thym-doc-acts [data-tact=\"run-program\"]') || {dataset: {}}).dataset.where") != where:
            fails.append(f"the {where} program's run with… does not name its place")
    before = d.js_await("(async () => (await (await fetch('/api/thym/program?path=open-house.thym&where=shipped')).json()).source)()")
    # The shipped one's page is open: its "copy into this project to change it".
    if d.js("!!document.querySelector('#docs-body .thym-doc-acts [data-tact=\"copy-program\"]')"):
        d.click("#docs-body .thym-doc-acts [data-tact='copy-program']")
    if not _wait_js(d, "typeof RE_PATH === 'string' && /^programs\\/open-house(-\\d+)?\\.thym$/.test(RE_PATH) && RE_FACE === 'edit'", 12000):
        fails.append("the copy did not open in the editor: " + str(d.js("({path: RE_PATH, face: RE_FACE})")))
    else:
        copy = d.js("RE_PATH")
        if _raw(d, copy) != before:
            fails.append(f"{copy} is not the shipped open-house byte for byte")
    _reset(d)
    return fails


def scenario_thym_run_here(d: Driver) -> list[str]:
    """0.7 (P3): Thym's runtime in the page. run with… on a text, count-words: "run here" is offered beside run →
    it runs in the page: the readings panel shows one step, the output's value, and says nothing was written
    (the project's files are the same before and after) → "show the trace" opens the page run's trace in the cosm
    viewer, one record card → a plan that asks a model (publish-story) offers no "run here" and says why in the
    runtime's words (agent-free's, word for word with the server's)."""
    fails: list[str] = []
    _reset(d)
    files = "(async () => (await (await fetch('/api/files')).text()).length)()"
    d.js_await("(async () => { localStorage.removeItem('enough.thym.inputs'); await thymRunOpen({input: %s});"
               " return true; })()" % json.dumps(HARVEST))
    radio = '#thym-list input[value="%s"]' % THYM_RULES_PROGRAM
    if not _wait_js(d, "!!document.querySelector(%s)" % json.dumps(radio)):
        _reset(d)
        return [f"the run card did not list {THYM_RULES_PROGRAM}"]
    d.click(radio)
    if not _wait_js(d, "!document.getElementById('thym-here').hidden && !document.getElementById('thym-here').disabled", 15000):
        fails.append("run here is not offered for a program that asks no model: "
                     + str(d.js("({plan: (document.getElementById('thym-plan') || {}).innerText, here: THYM_PICK.here})")))
        _reset(d)
        return fails
    before = d.js_await(files)
    d.click("#thym-here")
    if not _wait_js(d, "!!document.querySelector('#thym-status ol.thym-readings li') && !!document.querySelector('#thym-status [data-there=\"trace\"]')", 20000):
        fails.append("the page run showed no readings: " + str(d.js("(document.getElementById('thym-status') || {}).innerText")))
        _reset(d)
        return fails
    got = d.js("(() => ({rows: document.querySelectorAll('#thym-status ol.thym-readings > li').length,"
               " fails: document.querySelectorAll('#thym-status ol.thym-readings > li.fail').length,"
               " val: (document.querySelector('#thym-status pre.thym-here-val') || {}).textContent || '',"
               " ok: THYM_PICK.hererun && THYM_PICK.hererun.out && THYM_PICK.hererun.out.outcome,"
               " words: THYM_PICK.hererun && THYM_PICK.hererun.out && THYM_PICK.hererun.out.outputs.n.text}))()") or {}
    if got.get("rows") != 1 or got.get("fails") or got.get("ok") != "landed":
        fails.append(f"a one-step program should read one green step that landed: {got}")
    if not str(got.get("val") or "").strip().isdigit() or got.get("val") != got.get("words"):
        fails.append(f"the output's value is not shown as the runtime made it: {got}")
    if d.js_await(files) != before:
        fails.append("the page run changed the project's files: nothing should be written")
    d.click("#thym-status [data-there='trace']")
    if not _wait_js(d, "document.getElementById('cosm-mode').classList.contains('open') && /^inline:thym-page\\//.test(String(COSM.path))"
                       " && document.querySelectorAll('#cosm-body [data-kind=\"R/record\"] .cosm-card').length === 1", 15000):
        fails.append("the page run's trace did not open in the cosm viewer with its one record: "
                     + str(d.js("({path: COSM.path, body: (document.getElementById('cosm-body') || {}).innerText})")))
    _reset(d)
    d.js_await("(async () => { await thymRunOpen({input: %s}); return true; })()" % json.dumps(EMF_TEXT))
    asks = '#thym-list input[value="%s"]' % THYM_PROGRAM
    if not _wait_js(d, "!!document.querySelector(%s)" % json.dumps(asks)):
        fails.append(f"the run card did not list {THYM_PROGRAM}")
    else:
        d.click(asks)
        if not _wait_js(d, "!!document.getElementById('thym-here-note')", 15000):
            fails.append("a plan that asks a model does not say why it cannot run in the page: "
                         + str(d.js("(document.getElementById('thym-plan') || {}).innerText")))
        else:
            note = d.js("document.getElementById('thym-here-note').textContent") or ""
            if "ask a model" not in note or "agent-free is on" not in note:
                fails.append(f"the refusal is not the runtime's agent-free words: {note!r}")
            if not d.js("document.getElementById('thym-here').hidden"):
                fails.append("run here is offered for a plan that asks a model")
    _reset(d)
    return fails


def scenario_allograph_panel(d: Driver) -> list[str]:
    """0.7 (P4): the allograph and its listing, against the stand-in Connect (scripts/uicheck/connect.py). The cosm
    viewer on a holograph offers the allograph… beside the isograph… → make it by the holder's program: nothing
    sent, the file written, the rows previewed as stated by you → sign in to Connect (a code shown large, approved
    by the stand-in at its second poll) → list it under a user name and a dangler: the listing shows name, dangler
    and #tag → an attestation the stand-in sends waits for the holder's word, and is accepted → withdraw, after a
    confirm → sign out. The tree marks the holograph's folder and the allograph file."""
    fails: list[str] = []
    _reset(d)
    d.js_await("(async () => { await enterCosmMode(%s); return true; })()" % json.dumps(ALLO_HOLO))
    if not _wait_js(d, "!document.getElementById('cosm-allo-btn').hidden"
                       " && document.querySelector('#cosm-mode .cosm-mode-icon').dataset.icon === 'holograph'", 15000):
        fails.append("the cosm viewer on a holograph does not offer the allograph… with the holograph's mark")
        _reset(d)
        return fails
    d.click("#cosm-allo-btn")
    prog = 'input[name="allo-prog"][value="%s"]' % ALLO_PROGRAM
    if not _wait_js(d, "!!document.querySelector(%s) && document.getElementById('dlg-mast-icon').dataset.icon === 'allograph'"
                       % json.dumps(prog), 15000):
        fails.append("the allograph card did not list the holder's program: "
                     + str(d.js("(document.getElementById('dlg-main') || {}).innerText")))
        _reset(d)
        return fails
    d.click(prog)
    d.click("[data-dlg='allo-make']")
    if not _wait_js(d, "!!document.querySelector('#allo-make table.allo-table tbody tr') && !!(DLG.allo.made && DLG.allo.made.allograph)", 30000):
        fails.append("making the allograph showed no preview: " + str(d.js("(document.getElementById('allo-make') || {}).innerText")))
        _reset(d)
        return fails
    made = d.js("DLG.allo.made.allograph") or ""
    if not re.match(r"^talks/work-self\.allograph-\d{4}-\d{2}-\d{2}-\d{4}-[0-9a-z]{4}\.json$", made):
        fails.append(f"the allograph is not written beside the holograph, named for its run: {made!r}")
    if not _wait_js(d, "!!document.querySelector('#tree li.file[data-path=' + JSON.stringify(%s) + '] img.tree-kind-icon[data-icon=\"allograph\"]')"
                       " && !!document.querySelector('#tree li.dir[data-path=%s] > .dir-row > img.tree-kind-icon[data-icon=\"holograph\"]')"
                       % (json.dumps(made), json.dumps(ALLO_HOLO)), 15000):
        fails.append("the tree does not mark the allograph file and the holograph's folder")
    if not d.js("DLG.allo.connect && DLG.allo.connect.signed_in"):
        d.click("[data-dlg='allo-signin']")
        if not _wait_js(d, "/^[A-Z]{4}-[A-Z]{4}$/.test((document.getElementById('allo-code') || {}).textContent || '')", 15000):
            fails.append("sign in did not show the code: " + str(d.js("(document.getElementById('allo-connect') || {}).innerText")))
        if not _wait_js(d, "DLG.allo.connect && DLG.allo.connect.signed_in && !!document.querySelector(\"[data-dlg='allo-signout']\")", 30000):
            fails.append("the sign-in never completed: " + str(d.js("(document.getElementById('allo-connect') || {}).innerText")))
            _reset(d)
            return fails
    d.focus("#allo-name")
    d.type_text("harbour-baker")
    d.focus("#allo-dangler")
    d.type_text("crumb and crust")
    d.click("[data-dlg='allo-list']")
    if not _wait_js(d, "!!(DLG.allo.listing && DLG.allo.listing.listed && DLG.allo.listing.tag)", 20000):
        fails.append("listing it did not list it: " + str(d.js("(document.getElementById('allo-listing') || {}).innerText")))
        _reset(d)
        return fails
    shown = d.js("document.querySelector('#allo-listing .allo-listed').textContent") or ""
    tag = d.js("DLG.allo.listing.tag") or ""
    if "harbour-baker" not in shown or "crumb and crust" not in shown or "#" + tag not in shown:
        fails.append(f"the listing is not shown as its name, dangler and #tag: {shown!r}")
    # The stand-in's own listing attests the first claim; it waits for the holder's word.
    d.js_await("(async () => { const s = await (await fetch('/api/connect/status')).json();"
               " await fetch(s.url + '/__attest', {method: 'POST', mode: 'no-cors', body: JSON.stringify({of: %s})});"
               " return true; })()" % json.dumps(tag))
    d.click("[data-dlg='allo-waiting']")
    if not _wait_js(d, "document.querySelectorAll('#allo-waiting [data-dlg=\"allo-accept\"]').length === 1", 15000):
        fails.append("the waiting attestation is not shown: " + str(d.js("(document.getElementById('allo-waiting') || {}).innerText")))
    else:
        d.click("#allo-waiting [data-dlg='allo-accept']")
        if not _wait_js(d, "Array.isArray(DLG.allo.waiting) && !DLG.allo.waiting.length && !!DLG.allo.done.waiting", 15000):
            fails.append("accepting it did not leave nothing waiting: " + str(d.js("(document.getElementById('allo-waiting') || {}).innerText")))
    # Accepting sets `done.waiting` before it reloads the entry and repaints, so a click right after can land on
    # the panel as it is being replaced: wait until nothing is busy and the button is there, and give the click a
    # second chance if the repaint swallowed it (0.8, fix-w5: seen late in a full sweep).
    _wait_js(d, "!DLG.allo.busy && !!document.querySelector(\"[data-dlg='allo-withdraw']:not([disabled])\")", 15000)
    asked = False
    for _try in range(3):
        d.click("[data-dlg='allo-withdraw']")
        if _wait_js(d, "!!document.querySelector('#allo-listing [role=\"alertdialog\"]')", 5000):
            asked = True
            break
    if not asked:
        fails.append("withdraw… did not ask first")
    else:
        d.click("[data-dlg='allo-withdraw-yes']")
        if not _wait_js(d, "DLG.allo.listing && DLG.allo.listing.listed === false", 15000):
            fails.append("the listing was not withdrawn: " + str(d.js("(document.getElementById('allo-listing') || {}).innerText")))
    d.click("[data-dlg='allo-signout']")
    if not _wait_js(d, "DLG.allo.connect && DLG.allo.connect.signed_in === false", 15000):
        fails.append("sign out did not sign out")
    _reset(d)
    return fails


def scenario_allograph_proofs(d: Driver) -> list[str]:
    """0.8 (W4-RP): the holder's every proof, and the look-up by name, against the stand-in Connect. Listed and signed
    in (`ALLO_LISTED_JS`: four proofs on the stand-in, two live, one missed, one lapsed), the card lists each with its
    faceplace, handle, address, state and the day checked, and says Allograph+ → remove… on the lapsed one asks first
    (nothing is sent: the stand-in still holds four), keep it → remove… again, yes → three left, the lapsed one gone
    → tied to another account, read them again says so plainly → look up harbour-baker (return in the field): two
    listings, this one opened with its live faceplaces → a #tag finds the one → signed out, the list asks for the
    sign-in. Every wait reads the state it needs; none waits on time."""
    fails: list[str] = []
    _reset(d)
    connect = d.js_await("(async () => (await (await fetch('/api/connect/status')).json()).url)()") or ""

    def stand_in(path: str, body: dict) -> None:
        d.js_await("(async () => { await fetch(%s, {method: 'POST', mode: 'no-cors', body: %s}); return true; })()"
                   % (json.dumps(connect + path), json.dumps(json.dumps(body))))

    def text(sel: str) -> str:
        return str(d.js("(document.querySelector(%s) || {}).innerText || ''" % json.dumps(sel)) or "")

    def held_n() -> int:
        return int(d.js_await("(async () => { const r = await fetch('/api/allograph/proofs?path=' + encodeURIComponent(%s));"
                              " return r.ok ? (await r.json()).proofs.length : -1; })()" % json.dumps(ALLO_HOLO)) or -1)

    try:
        d.js_await(ALLO_LISTED_JS, timeout=40.0)
    except RuntimeError as e:
        fails.append(f"the holograph could not be made, signed in and listed against the stand-in: {e}")
        _reset(d)
        return fails
    try:
        d.js_await("(async () => { await dlgAlloOpen(%s); return true; })()" % json.dumps(ALLO_HOLO))
        if not _wait_js(d, "DLG.allo && DLG.allo.held && Array.isArray(DLG.allo.held.proofs)"
                           " && document.querySelectorAll('#allo-held li[data-allo-proof]').length === 4", 15000):
            fails.append("the card did not list the listing's four proofs: " + text("#allo-held"))
            return fails
        rows = d.js("Array.from(document.querySelectorAll('#allo-held li[data-allo-proof]')).map((li) => li.innerText)") or []
        want = [("github", "harbour-baker", "https://github.com/harbour-baker", "allo-state-live"),
                ("mastodon", "harbour-baker@bakers.example", "https://bakers.example/@harbour-baker", "allo-state-missed"),
                ("website", "harbour-baker.example", "https://harbour-baker.example/", "allo-state-lapsed")]
        for fp, handle, addr, cls in want:
            li = "#allo-held li[data-allo-proof=%s]" % json.dumps(fp + " " + handle)
            row = text(li)
            if not (fp in row and handle in row and addr in row and d.js("!!document.querySelector(%s)" % json.dumps(li + " ." + cls))):
                fails.append(f"the {fp} proof is not shown with its handle, address and state ({cls}): {row!r}")
        if not any("2026-11-17" in r for r in rows) or not any("2026-11-18" in r for r in rows):
            fails.append(f"the days checked and since are not shown: {rows!r}")
        if not d.js("DLG.allo.held.plus === true"):
            fails.append("two live faceplaces did not make the listing an Allograph+ in the list")
        lapsed = "#allo-held li[data-allo-proof=%s]" % json.dumps("website harbour-baker.example")
        # Remove… asks first, on its row; keep it sends nothing.
        d.click(lapsed + " [data-dlg='allo-held-rm']")
        if not _wait_js(d, "!!document.querySelector(%s)" % json.dumps(lapsed + " [role='alertdialog']"), 5000):
            fails.append("remove… did not ask first on its row: " + text(lapsed))
            return fails
        if "harbour-baker.example" not in text(lapsed + " [role='alertdialog']"):
            fails.append("the question does not name the proof it removes: " + text(lapsed + " [role='alertdialog']"))
        if held_n() != 4:
            fails.append("asking sent something: the stand-in no longer holds four proofs")
        d.click(lapsed + " [data-dlg='allo-held-no']")
        if not _wait_js(d, "DLG.allo.heldAsk === null && !document.querySelector('#allo-held [role=\"alertdialog\"]')", 5000):
            fails.append("keep it did not close the question")
        d.click(lapsed + " [data-dlg='allo-held-rm']")
        if not _wait_js(d, "!!document.querySelector(%s)" % json.dumps(lapsed + " [data-dlg='allo-held-yes']"), 5000):
            fails.append("remove… did not ask the second time")
            return fails
        d.click(lapsed + " [data-dlg='allo-held-yes']")
        if not _wait_js(d, "!DLG.allo.busy && DLG.allo.held && Array.isArray(DLG.allo.held.proofs) && DLG.allo.held.proofs.length === 3"
                           " && !!DLG.allo.done.held", 15000):
            fails.append("yes, remove it did not leave three proofs: " + text("#allo-held"))
        elif d.js("!!document.querySelector(%s)" % json.dumps(lapsed)):
            fails.append("the removed proof is still listed")
        if held_n() != 3:
            fails.append("the stand-in does not hold three proofs after the removal")
        # Tied to another account: said plainly, with nothing else lost.
        tag = d.js("DLG.allo.listing.tag") or ""
        stand_in("/__elsewhere", {"tag": tag, "on": True})
        d.click("#allo-held [data-dlg='allo-held']")
        if not _wait_js(d, "!DLG.allo.busy && DLG.allo.held && !!DLG.allo.held.error"
                           " && !!document.querySelector('#allo-held .thym-refusal')", 10000):
            fails.append("another account's tag was not said plainly: " + text("#allo-held"))
        elif d.js("!!document.querySelector('#allo-held li[data-allo-proof]')"):
            fails.append("the not-the-holder answer still shows proofs")
        stand_in("/__elsewhere", {"tag": tag, "on": False})
        # Look up by name: return in the field asks the registry.
        d.focus("#allo-look")
        d.type_text("harbour-baker")
        d.key("Enter")
        if not _wait_js(d, "!DLG.allo.busy && Array.isArray(DLG.allo.look.result) && DLG.allo.look.result.length === 2"
                           " && document.querySelectorAll('#allo-look-box [data-dlg=\"allo-look-open\"]').length === 2", 10000):
            fails.append("looking up harbour-baker did not answer with the two listings: " + text("#allo-look-box"))
        else:
            i = d.js("DLG.allo.look.result.findIndex((e) => e.tag === %s)" % json.dumps(tag))
            d.click("#allo-look-box [data-dlg='allo-look-open'][data-allo-i='%s']" % i)
            if not _wait_js(d, "DLG.allo.look.open === %s && !!document.querySelector('#allo-look-box .allo-entry')" % i, 5000):
                fails.append("open it did not open the entry")
            else:
                entry = text("#allo-look-box .allo-entry")
                if "#" + tag not in entry or "github" not in entry or "harbourboard" not in entry or "mastodon" in entry:
                    fails.append(f"the opened entry does not name its live faceplaces (and only those): {entry!r}")
                if not d.js("document.querySelectorAll('#allo-look-box .allo-entry .allo-state-live').length === 2"):
                    fails.append("the opened entry's faceplaces do not say live")
        d.js("(() => { const q = document.getElementById('allo-look'); q.value = '#ts7de32a5bnz';"
             " q.dispatchEvent(new Event('input', {bubbles: true})); return true; })()")
        d.click("[data-dlg='allo-look']")
        if not _wait_js(d, "!DLG.allo.busy && Array.isArray(DLG.allo.look.result) && DLG.allo.look.result.length === 1"
                           " && DLG.allo.look.result[0].tag === 'ts7de32a5bnz' && DLG.allo.look.open === 0", 10000):
            fails.append("a #tag did not find its one listing, opened: " + text("#allo-look-box"))
        # Signed out: the list asks for the sign-in, plainly.
        d.click("[data-dlg='allo-signout']")
        if not _wait_js(d, "DLG.allo.connect && DLG.allo.connect.signed_in === false && DLG.allo.held === null"
                           " && !!document.querySelector('#allo-held .thym-note')", 10000):
            fails.append("signed out, the proofs list does not ask for the sign-in: " + text("#allo-held"))
    finally:
        d.js_await("(async () => { const post = (u, b) => fetch(u, {method: 'POST', headers: {'Content-Type':"
                   " 'application/json'}, body: JSON.stringify(b)}); try { dlgClose(); } catch (e) {}"
                   " await post('/api/allograph/withdraw', {path: %s}); await post('/api/connect/sign-out', {});"
                   " return true; })()" % json.dumps(ALLO_HOLO))
        _reset(d)
    return fails


# ---------------------------------------------------------------------------
# 0.8 (W4-FP): the card of an authored fabulac — begin, entail, test
# ---------------------------------------------------------------------------

_FAP_OK = ("FAB.open && (FAB.face === 'begin' ? FA.starters !== null"
           " : (FAB.face === 'authored' && FA.status !== null))")
# Every POST the page makes, with its headers, and (while `__fapStub` names a route) a recorded answer in
# place of the server's: the way the other scenarios stand in for a model that is not running here.
_FAP_WIRE = ("(() => { window.__fapPosts = []; window.__fapStub = null; if (!window.__fapFetch) {"
             " window.__fapFetch = window.fetch;"
             " window.fetch = (u, o) => { const url = String(u);"
             "  if (o && o.method === 'POST') { try { window.__fapPosts.push({url, headers: o.headers || {},"
             "   body: typeof o.body === 'string' ? o.body : ''}); } catch (e) {} }"
             "  if (window.__fapStub && url === window.__fapStub.url) {"
             "   return Promise.resolve(new Response(JSON.stringify(window.__fapStub.answer),"
             "    {status: 200, headers: {'Content-Type': 'application/json'}})); }"
             "  return window.__fapFetch(u, o); }; } return true; })()")
_FAP_UNWIRE = ("(() => { if (window.__fapFetch) { window.fetch = window.__fapFetch; window.__fapFetch = null; }"
               " window.__fapStub = null; return true; })()")


def _fap_menu(d: Driver, path: str) -> list[str]:
    """The tree's option-click menu on `path`, built from its row as the tree's own handler builds it."""
    acts = d.js("(() => { const li = document.querySelector('#tree li[data-path=' + JSON.stringify(%s) + ']');"
                " if (!li) return null; showTreeContextMenu(40, 40, {kind: li.dataset.kind, path: li.dataset.path,"
                " name: li.dataset.name, holotype: li.dataset.holotype === '1', emf: li.dataset.emfState || '',"
                " fabAuthored: li.dataset.fabAuthored === '1', fabTwin: li.dataset.fabTwin || ''});"
                " return Array.from(document.querySelectorAll('#tree-context-menu .ctx-item')).map((b) => b.dataset.act); })()"
                % json.dumps(path))
    return acts or []


def scenario_fabulac_first(d: Driver) -> list[str]:
    """Fabulac-first in the page, once per language. A folder's option-click menu offers "begin a fabulac
    here…" → the begin face, begin off until a name is typed → a tool from the starter: at once, the card turns
    to the authored face, the fabulac is on disk, the POST carried the promise header → entail, with a
    RECORDED model's answer standing in for the route (no model runs in the browser check: the stub answers
    POST /api/fabulac/entail with a finished job, and the card shows its words) → the seeded entailed copy's
    tests run in the sandbox for real (macOS sandbox-exec): passed, three ran, the box held them, the header
    sent → its folder's menu keeps the twin guard: entail again, test and run, what moved, and no "build its
    fabulac…"."""
    fails: list[str] = []
    _reset(d)
    lang = _dlg_lang(d)
    first, ran = FAP_FIRST.format(lang=lang), FAP_RAN.format(lang=lang)
    d.js(_FAP_WIRE)
    try:
        d.js("htmx.ajax('GET', '/api/files', {target: '#tree', swap: 'innerHTML'})")
        _wait_js(d, "!!document.querySelector('#tree li[data-path=' + JSON.stringify(%s) + ']')" % json.dumps(first), 10000)
        acts = _fap_menu(d, first)
        if "fap-begin" not in acts:
            fails.append(f"a folder's menu has no \"begin a fabulac here…\": {acts}")
            d.js("hideTreeContextMenu()")
            d.js(f"fapBeginOpen({json.dumps(first)})")
        else:
            d.click('#tree-context-menu [data-act="fap-begin"]')
        if not _ready(d, _FAP_OK) or d.js("FAB.face") != "begin":
            fails.append(f"the begin face did not open: {d.js('FAB.face')}")
            return fails
        if not d.js("document.getElementById('fab-go').disabled"):
            fails.append("begin is offered before the program has a name")
        if d.js("(document.querySelector('#fab-main input[name=\"fap-way\"]:checked') || {}).value") != "starter":
            fails.append("the begin face should start from a starter")
        d.focus("#fap-name")
        d.type_text("tally")
        if d.js("document.getElementById('fab-go').disabled"):
            fails.append("begin stays off with a name typed")
        _click_when_ready(d, "#fab-go")
        fab = f"{first}/tally.fabulac.cosm"
        if not _wait_js(d, "FAB.face === 'authored' && FA.status !== null && FA.path === %s" % json.dumps(fab), 20000):
            fails.append(f"beginning from the starter did not turn the card to {fab}: {d.js('[FAB.face, FA.path, FA.aerror]')}")
            return fails
        text = _raw(d, fab) or ""
        if "kind: authored" not in text or "name: tally" not in text:
            fails.append(f"{fab} is not an authored fabulac on disk: {text[:160]!r}")
        st = d.js("(() => ({kind: (FA.status.program || {}).kind, said: (document.querySelector('#fab-main .thym-fits') || {}).textContent || '',"
                  " entailed: !!(FA.status.entailment && FA.status.entailment.entailed)}))()") or {}
        if st.get("kind") != "tool" or not st.get("said") or st.get("entailed"):
            fails.append(f"the authored face should say a tool begun from the starter, not entailed yet: {st}")
        posts = d.js("window.__fapPosts") or []
        begin = [x for x in posts if x.get("url") == "/api/fabulac/begin"]
        if not begin or (begin[-1].get("headers") or {}).get("X-Enough-Api") != "1" or '"starter":"tool"' not in begin[-1].get("body", ""):
            fails.append(f"begin did not POST the starter with the promise header: {begin}")

        # Entail, the route's answer recorded (a scripted model's run of the seeded tally: 7 files).
        answer = {"job": {"id": f"uicheck-entail-{lang}", "kind": "fabulac-entail", "state": "done", "path": fab,
                          "mode": "model", "message": "done",
                          "result": {"fabulac": fab, "entailed": f"{first}/tally/", "files": 7, "mode": "model",
                                     "route": "local", "model": "scripted-1",
                                     "message": "wrote tally/ (7 files) — a recorded model's answer"}}}
        d.js("window.__fapStub = %s" % json.dumps({"url": "/api/fabulac/entail", "answer": answer}))
        d.click('#fab-compile button[data-fap="entail"]')
        if not _wait_js(d, "!!(FA.eresult && FA.eresult.message)", 10000):
            fails.append(f"the card did not take the entailment's answer: {d.js('[FA.ejob, FA.eerror]')}")
        d.js("window.__fapStub = null")
        said = d.js("(document.getElementById('fab-compile') || {}).textContent || ''") or ""
        if "a recorded model's answer" not in said:
            fails.append("the card does not show the entailment's words")
        posts = d.js("window.__fapPosts") or []
        ent = [x for x in posts if x.get("url") == "/api/fabulac/entail"]
        if not ent or (ent[-1].get("headers") or {}).get("X-Enough-Api") != "1" or '"route":"local"' not in ent[-1].get("body", ""):
            fails.append(f"entail did not POST with the promise header and route local: {ent}")

        # Its tests in the sandbox, for real, on the seeded copy entailed by the scripted model.
        d.js("fabCardClose()")
        d.js(f"fapOpen({json.dumps(ran + '.fabulac.cosm')}, 'run')")
        if not _ready(d, _FAP_OK):
            fails.append("the authored card did not open on the entailed copy")
            return fails
        d.click('#fab-run button[data-fap="test"]')
        if not _wait_js(d, "!!(FA.rresult || FA.rerror)", 90000):
            fails.append("the tests did not finish in the sandbox")
            return fails
        r = d.js("(() => { const r = FA.rresult || {}; return {err: FA.rerror, ok: r.ok, ran: r.ran, enforced: r.enforced,"
                 " out: (document.querySelector('#fab-run .fap-out') || {}).textContent || '',"
                 " held: (document.querySelector('#fab-run .fap-held') || {}).className || '',"
                 " promised: !!document.querySelector('#fab-run details.fap-guar dl dd')}; })()") or {}
        if r.get("err") or not r.get("ok") or r.get("ran") != 3:
            fails.append(f"the seeded tally's three tests should pass in the sandbox: {r}")
        if not r.get("enforced") or "thym-refusal" in r.get("held", ""):
            fails.append(f"the box should have held the run (macOS sandbox-exec): {r}")
        if "Ran 3 tests" not in r.get("out", "") or not r.get("promised"):
            fails.append(f"the card should show the output and what the box promised: {r}")
        posts = d.js("window.__fapPosts") or []
        test = [x for x in posts if x.get("url") == "/api/fabulac/test"]
        if not test or (test[-1].get("headers") or {}).get("X-Enough-Api") != "1":
            fails.append(f"test did not POST with the promise header: {test}")

        # The twin guard: the folder it entailed is entailed again and run, never built.
        d.js("fabCardClose()")
        acts = _fap_menu(d, ran)
        if not {"fap-entail", "fap-run", "fap-moved"} <= set(acts) or "fab-build" in acts:
            fails.append(f"an authored fabulac's folder should offer entail, run and what moved, never build: {acts}")
        d.js("hideTreeContextMenu()")
    finally:
        d.js(_FAP_UNWIRE)
        d.js("(() => { try { hideTreeContextMenu(); fabCardClose(); } catch (e) {} return true; })()")
        _reset(d)
    return fails



# ---------------------------------------------------------------------------
# 0.9.2 (lane FC): a fabulam's hinge, its counts and its Lean lines in the viewer; an entry on checking cleared
# ---------------------------------------------------------------------------

FM_BALANCE = "proofs/balance/balance.fabulam.cosm"
FM_GONE = "proofs/balance-gone/balance.fabulam.cosm"
FM_MOVED = "proofs/balance-moved/balance.fabulam.cosm"
FM_ENTRY = "proofs/entry-{lang}/Balance.lean"
FM_LEMMA = "C:lemma/Balance.saving_le"
# The English line, which an English page gives as `t`'s default (the catalogs' en is the source).
FM_READ_EN = json.loads((Path(__file__).resolve().parents[2] / "enough" / "static" / "i18n" / "en" / "ui.json")
                        .read_text(encoding="utf-8"))["strings"]["fm.top.read"]

_FM_TOP = r"""(() => { const top = document.querySelector('#cosm-body .fm-top');
  if (!top) return null;
  const at = (sel) => top.querySelector(sel);
  const before = (a, b) => !!(a && b && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING));
  const c = (COSM.data.catalog || {}).counts || null;
  const want = c ? t('fm.top.read', FM_READ_EN).replace(/\{(\w+)\}/g, (_m, k) => String(c[k])) : null;
  return {
    hinge: !!at('.fm-hinge a[data-go="P:hinge/how-many-rounds"]'),
    order: before(at('.fm-atem-line'), at('.fm-hinge')) && before(at('.fm-hinge'), at('.fm-checking')),
    quantity: ((at('.fm-hinge .fm-quantity') || {}).textContent || '').trim().length > 0,
    plain: ((at('.fm-hinge .fm-plain') || {}).textContent || '').trim().length > 0,
    wants: Array.from(top.querySelectorAll('.fm-hinge .fm-sides li')).map((li) => li.dataset.fmWants),
    counts: (at('.fm-counts') || {}).textContent || '', want,
    numbers: top.querySelectorAll('.fm-teaching .fm-number').length, stages: (COSM.data.catalog.teaching || []).length,
    jobs: top.querySelectorAll('.fm-teaching .fm-job').length,
    tick: /[✓✔]/.test(top.textContent),
  }; })()"""


def _fm_lines(d: Driver, path: str) -> dict:
    """Open `path` in the cosm viewer at the lemma's card, show its Lean lines, and say what was shown."""
    card = '#cosm-body .cosm-card[data-key="%s"]' % FM_LEMMA
    btn = card + " button[data-fm-lines]"
    d.js(f"enterCosmMode({json.dumps(path)}, {{focus: {json.dumps(FM_LEMMA)}}})")
    _ready(d, _COSM_OK)
    _click_when_ready(d, btn)
    _wait_js(d, "(() => { const b = document.querySelector(%s); const box = b && b.nextElementSibling;"
             " return !!(box && box.dataset.done); })()" % json.dumps(btn), 15000)
    return d.js("(() => { const card = document.querySelector(%s);"
                " const b = card.querySelector('button[data-fm-lines]'); const box = b.nextElementSibling;"
                " return {file: b.dataset.fmLines, span: b.dataset.fmSpan, open: b.getAttribute('aria-expanded'),"
                " lines: Array.from(box.querySelectorAll('pre.fm-lean .fm-ln')).map((x) => +x.textContent),"
                " code: box.querySelector('pre.fm-lean') ? box.querySelector('pre.fm-lean').textContent : null,"
                " note: (box.querySelector('.thym-note') || {}).textContent || '',"
                " followed: !!card.querySelector('.fm-followed'), tick: /[\u2713\u2714]/.test(card.textContent)}; })()"
                % json.dumps(card)) or {}


def scenario_fabulam_hinge(d: Driver) -> list[str]:
    """The own file's fabulam (a hinge, made from hand-recorded answers): its top shows the hinge after the atem
    line with its quantity, its plain words and two sides that pull opposite ways; what was read is the catalog's
    `counts`, word for word; every stage says its place in the logic, and one its job → a lemma's card shows its
    `followed` with no tick, and its Lean lines, numbered, as the file has them → the same fabulam with its file gone
    or changed says so in a sentence and shows no lines → the card of a Lean file: an entry on checking saved, then
    cleared by its one button; the sentence is the default again."""
    fails: list[str] = []
    _reset(d)
    try:
        d.js(f"enterCosmMode({json.dumps(FM_BALANCE)})")
        _ready(d, _COSM_OK)
        _wait_js(d, "!!document.querySelector('#cosm-body .fm-top')", 10000)
        top = d.js(_FM_TOP.replace("FM_READ_EN", json.dumps(FM_READ_EN))) or {}
        if not top.get("hinge") or not top.get("order") or not top.get("quantity") or not top.get("plain"):
            fails.append(f"the hinge should stand after the atem line with its quantity and plain words: {top}")
        if sorted(top.get("wants") or []) != ["less", "more"]:
            fails.append(f"the hinge's two sides should pull opposite ways: {top.get('wants')}")
        if not top.get("want") or top.get("counts") != top.get("want"):
            fails.append(f"what was read should be the catalog's counts: {top.get('counts')!r} != {top.get('want')!r}")
        if not top.get("stages") or top.get("numbers") != top.get("stages") or not top.get("jobs"):
            fails.append(f"each stage should say its place in the logic, and a tool stage its job: {top}")
        if top.get("tick"):
            fails.append("the fabulam's top shows a tick")
        got = _fm_lines(d, FM_BALANCE)
        lean = (_raw(d, got.get("file") or "") or "").split("\n")
        a, _, b = str(got.get("span") or "").partition("-")
        want = list(range(int(a), int(b or a) + 1)) if a.isdigit() else []
        if got.get("file") != "proofs/balance/Balance.lean" or got.get("open") != "true" or got.get("lines") != want:
            fails.append(f"the lemma's Lean lines should show, numbered as its span: {got}")
        elif (got.get("code") or "").split("\n") != [str(n).rjust(len(str(want[-1]))) + lean[n - 1] for n in want]:
            fails.append(f"the Lean lines shown are not the file's: {got.get('code')!r}")
        if not got.get("followed") or got.get("tick"):
            fails.append(f"the lemma's card should say followed as the reader's word, with no tick: {got}")
        for path, key in ((FM_GONE, "fm.lines.missing"), (FM_MOVED, "fm.lines.moved")):
            got = _fm_lines(d, path)
            if got.get("code") is not None or not got.get("note"):
                fails.append(f"{path}: a {key.split('.')[-1]} file should say so and show no lines: {got}")
        # The card: an entry saved and then cleared (by rules: no model here, the survey runs again each time).
        _reset(d)
        src = FM_ENTRY.format(lang=_dlg_lang(d))
        d.js(f"fmOpen({json.dumps(src)})")
        # the fields are painted after the state and the gate are both read (fmOpen): wait on the field itself
        if not _wait_js(d, "FAB.open && FAB.face === 'lean' && FM.st !== null && !!document.getElementById('fm-said')",
                        20000):
            fails.append(f"the card of {src} did not open with its entry's fields")
            return fails
        _settle(d, "the card's paint after its read")
        d.js("(() => { for (const [id, v] of [['fm-said', 'It builds at this commit.'], ['fm-said-by', 'A maintainer']]) {"
             " const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event('input', {bubbles: true})); }"
             " return true; })()")
        _click_when_ready(d, '#fab-main button[data-fm="said"]')
        if not _wait_js(d, "FM.job === null && !!FM.st && FM.st.said === 'It builds at this commit.'", 60000):
            fails.append(f"the entry did not land: {d.js('FM.st && [FM.st.said, FM.jerror]')}")
        _click_when_ready(d, '#fab-main button[data-fm="unsaid"]')
        if not _wait_js(d, "FM.job === null && !!FM.st && FM.st.said == null && FM.st.said_by == null", 60000):
            fails.append(f"clearing the entry did not land: {d.js('FM.st && [FM.st.said, FM.jerror]')}")
        after = d.js("(() => ({clear: !!document.querySelector('#fab-main button[data-fm=\"unsaid\"]'),"
                     " said: document.getElementById('fm-said').value, by: document.getElementById('fm-said-by').value,"
                     " checking: (document.querySelector('#fm-checking p') || {}).textContent || ''}))()") or {}
        if after.get("clear") or after.get("said") or after.get("by") or "says:" in (after.get("checking") or ""):
            fails.append(f"after clearing, the fields and the sentence should hold no entry: {after}")
    finally:
        d.js("(() => { try { fabCardClose(); } catch (e) {} return true; })()")
        _reset(d)
    return fails


SCENARIOS: dict[str, Scenario] = {
    "stack-order": scenario_stack_order,
    "raise-preserves-state": scenario_raise_preserves_state,
    "esc-closes-only-top": scenario_esc_closes_only_top,
    "esc-inert-under-modal-and-composer": scenario_esc_inert_under_modal_and_composer,
    "buried-ribbon-closes-that-entry": scenario_buried_ribbon_closes_that_entry,
    "mini-full-toggle": scenario_mini_full_toggle,
    "dirty-guard": scenario_dirty_guard,
    "sidebar-toggle-is-layout-only": scenario_sidebar_toggle_is_layout_only,
    "language-roundtrip": scenario_language_roundtrip,
    # --- the readvisor panel (P3) ---
    "rv-docked-pushes": scenario_rv_docked_pushes,
    "rv-full-indicator-restores": scenario_rv_full_indicator_restores,
    "rv-esc-ladder": scenario_rv_esc_ladder,
    "rv-minis-inside-main": scenario_rv_minis_inside_main,
    # --- the composure canvas ---
    "composure-input-rules": scenario_composure_input_rules,
    "composure-ink": scenario_composure_ink,
    "composure-search": scenario_composure_search,
    "composure-journal": scenario_composure_journal,
    "composure-scaffolder": scenario_composure_scaffolder,
    "composure-scaffold-undo-edges": scenario_composure_scaffold_undo_edges,
    "composure-comments": scenario_composure_comments,
    "composure-selection-shape": scenario_composure_selection_shape,
    "composure-council-pins-panel": scenario_composure_council_pins_panel,
    "composure-council-setup": scenario_composure_council_setup,
    "composure-council-controls": scenario_composure_council_controls,
    "composure-council-pal": scenario_composure_council_pal,
    "composure-council-reconvene": scenario_composure_council_reconvene,
    # --- `/pal` (P8) ---
    "pal-hint-row": scenario_pal_hint_row,
    "pal-gate-closed": scenario_pal_gate_closed,
    "pal-bubbles": scenario_pal_bubbles,
    "composure-inspector-is-clickable":
        scenario_composure_inspector_is_clickable,
    # --- 0.4.1 polish (U1) ---
    "chat-sides": scenario_chat_sides,
    "chat-tool-chip": scenario_chat_tool_chip,
    "topbar-no-collisions": scenario_topbar_no_collisions,
    "composure-autofit": scenario_composure_autofit,
    # --- 0.4.1 modal a11y + help find/contents + intro (U2) ---
    "modal-prefs-a11y": scenario_modal_prefs_a11y,
    "modal-broker-a11y": scenario_modal_broker_a11y,
    "modal-return-after-open": scenario_modal_return_after_open,
    "modal-confirm-stack": scenario_modal_confirm_stack,
    "docs-find-contents": scenario_docs_find_contents,
    "chat-intro": scenario_chat_intro,
    # --- 0.4.1 FEED: dictionary mode, the WDL, the context menu (U3) ---
    "dict-open-flip": scenario_dict_open_flip,
    "dict-sorts-rail": scenario_dict_sorts_rail,
    "dict-paging": scenario_dict_paging,
    "dict-search-jump": scenario_dict_search_jump,
    "dict-wdl-a11y": scenario_dict_wdl_a11y,
    "dict-wdl-walk": scenario_dict_wdl_walk,
    "dict-context-menu": scenario_dict_context_menu,
    # --- 0.4.3 Canon round: catalogs, the cosm viewer, lenses, the spec ---
    "canon-open-catalog": scenario_canon_open_catalog,
    "cosm-lens": scenario_cosm_lens,
    "docs-contents": scenario_docs_contents,
    # --- 0.5.0 (lane X2): the three specifications in the docs viewer ---
    "docs-specs": scenario_docs_specs,
    # --- 0.4.4 (U2): the docs viewer's fabula density ---
    "docs-term-roundtrip": scenario_docs_term_roundtrip,
    "docs-example-live": scenario_docs_example_live,
    "docs-graph-roundtrip": scenario_docs_graph_roundtrip,
    # --- 0.4.3 checkpoint B: EMF twins and atems in the reader ---
    "twin-flip": scenario_twin_flip,
    "atem-selection": scenario_atem_selection,
    "atem-pin": scenario_atem_pin,
    # --- 0.4.3 SHORT: an entailment compiled from the twin ---
    "compile-short": scenario_compile_short,
    # --- 0.4.4: agent-free mode ---
    "agentfree-toggle": scenario_agentfree_toggle,
    # --- 0.5.0: Thym (U1) ---
    "thym-run-roundtrip": scenario_thym_run_roundtrip,
    "thym-read-labelled": scenario_thym_read_labelled,
    "thym-package-roundtrip": scenario_thym_package_roundtrip,
    # --- 0.6: the fabula round (U1a) ---
    "fabula-decompile-card": scenario_fabula_decompile_card,
    "fabulac-build-outline": scenario_fabulac_build_outline,
    "cshort-read": scenario_cshort_read,
    # --- 0.7: the fabulap card, a poem decompiled in steps (V2c) ---
    "fabulap-steps": scenario_fabulap_steps,
    # --- 0.6: the fabula round (U1b): the dialectic card ---
    "dialectic-answer-kinds": scenario_dialectic_answer_kinds,
    "dialectic-holograph-no-cloud": scenario_dialectic_holograph_no_cloud,
    # --- 0.6: writing and running Thym (U1c) ---
    "thym-editor-checks": scenario_thym_editor_checks,
    "thym-moves-put": scenario_thym_moves_put,
    "thym-moves-route": scenario_thym_moves_route,
    "thym-run-list": scenario_thym_run_list,
    "thym-same-name": scenario_thym_same_name,
    "thym-run-folder-outputs": scenario_thym_run_folder_outputs,
    "thym-shipped-copy": scenario_thym_shipped_copy,
    "thym-settle-from-dialectic": scenario_thym_settle_from_dialectic,
    # --- 0.7: Thym's runtime in the page (P3), the allograph and its registry (P4) ---
    "thym-run-here": scenario_thym_run_here,
    "allograph-panel": scenario_allograph_panel,
    "allograph-proofs": scenario_allograph_proofs,
    # --- 0.8: the card of an authored fabulac (W4-FP) ---
    "fabulac-first": scenario_fabulac_first,
    # --- 0.9.2: the fabulam's hinge, counts and Lean lines; an entry cleared (FC) ---
    "fabulam-hinge": scenario_fabulam_hinge,
}
