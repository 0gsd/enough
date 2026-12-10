"""The prompts of a web app's model-backed steps (0.9.3): reading one page, script or style sheet against the outline,
and writing one back from the fabulac alone.

`enough/fabulac_prompts.py` builds every fabulac request; where the file a request is about is in one of the web's
three languages (its suffix, by `enough/languages.py`), the system prompt and the answer's example come from here.
A request about a Python file never reaches this module, so its messages stay what they were, byte for byte.

Each system prompt stays under 2,000 characters, as the fabulac's own do. What they ask for is the same detail
(MacroCOSM OES 18.4.7): everything a person at the page, or a caller, can observe, exactly; nothing that is a choice
inside a function. Each says that the reader which made the outline runs nothing and lists what it could not read, and
that a model that cannot read it either writes the question.
"""
from __future__ import annotations

from enough import languages as _languages

_READ = (
    "You read one {what} of a web app and write, as YAML, what it does, for a specification from which another "
    "programmer will write the app again without seeing this text. The outline lists the file's interfaces (ids, exact "
    "signatures) and components. A reader that runs nothing found them; the list of what it found ends with what it "
    "could NOT read.\n"
    "Write:\n"
    "- behaviours: {behaviours} when: the trigger. does: in plain words and in order, what is read, decided, changed "
    "on the page, kept, sent; the exact words a person sees. edges: [{{given, then}}]. errors: [{{when, message}}]. "
    "of: [outline ids].\n"
    "- enrich: an outline item's id and only what the text shows that the outline lacks. An interface takes takes "
    "[{{name, means}}], gives {{means}}; a structure fields [{{name, means}}], invariants; a component does; a "
    "setting means.\n"
    "- structures the outline lacks ({structures}): shape, fields, invariants.\n"
    "- cases: {cases}: of [ids], given {{calls | arguments | input}}, expect {{value | output}}.\n"
    "- terms (word, pos, sense), concepts, claims (what comments assert), events (the steps of one use, in order: "
    "agent an interface or component id).\n"
    "Cover every id under cover: an interface by a behaviour whose of names it; a component by its does (enrich) or "
    "a behaviour. Cite only ids of the outline or under elsewhere. Each new entry has slug, name, summary (one "
    "sentence) and lines (\"12-40\"). {exact} Where the text does not say, or the reader could not read a part and "
    "you cannot either, write the question; never guess a value. Return only the YAML mapping.")

_READ_WORDS = {
    "html": {"what": "page (HTML, with its inline script and style)",
             "behaviours": "what a person can do on the page and what answers: each control, each form, each inline "
                           "handler.",
             "structures": "a form's fields, the rows a list is filled with",
             "cases": "what the page shows before anything is done, as written",
             "exact": "Give ids, names, labels and visible words exactly; no tag-by-tag paraphrase."},
    "javascript": {"what": "script (JavaScript)",
                   "behaviours": "what happens for which call or event: each event wired, each request made, each "
                                 "key kept in the browser.",
                   "structures": "a record kept in storage, a message sent or received",
                   "cases": "from comments' examples and plain return values, exactly as written",
                   "exact": "Give element ids, selectors, addresses, keys and visible words exactly; no function "
                            "bodies, no line-by-line paraphrase."},
    "css": {"what": "style sheet (CSS)",
            "behaviours": "what the page looks like, by selector: the layout, each state (hover, focus, a class a "
                          "script sets), and what changes under each @media.",
            "structures": "seldom any",
            "cases": "seldom any",
            "exact": "Give exactly the selectors, class names, custom properties and values a page or a script "
                     "depends on; no rule-by-rule paraphrase."},
}

READ_SYSTEMS = {lang: _READ.format(**words) for lang, words in _READ_WORDS.items()}

#: The answer's example for a web file (the values are examples; the keys are the fabulac's own).
READ_SHAPE = """behaviours:
  - slug: add-a-thing
    name: Adding a thing
    summary: 'Sending the form adds what was typed to the list.'
    of: [C:interface/app.js.onSubmit]
    when: 'the form #new is sent'
    does: 'Stops the browser sending the form. Trims the text of #title; adds it to the list as not done; empties #title; saves; draws the list again.'
    edges: [{given: 'only spaces typed', then: 'nothing is added'}]
    lines: "40-47"
enrich:
  - id: C:interface/app.js.addItem
    takes: [{name: list, means: 'the things so far'}, {name: title, means: 'the text typed'}]
    gives: {means: 'a new list with the thing at its end, or the same list'}
    lines: "15-19"
  - {id: C:structure/store.js.localstorage.tiny-list, invariants: ['a JSON array of things']}
  - {id: C:component/app.js, does: 'Draws the list and answers the page''s controls.'}
structures:
  - {slug: thing, name: 'A thing', summary: 'One row of the list.', shape: 'an object',
     fields: [{name: title, type: text}, {name: done, type: 'true or false'}], lines: "18"}
cases:
  - slug: count-of-one
    name: One thing left
    summary: 'countLine says "1 thing to do." for one open thing.'
    of: [C:interface/app.js.countLine]
    given: {calls: ['countLine([{title: "a", done: false}])']}
    expect: {value: '"1 thing to do."'}
    lines: "8-12"
terms: [{slug: thing, name: thing, word: thing, pos: noun, summary: 'What the list holds.', sense: 'One line to do.', lines: "15"}]
concepts: []
claims: []
events:
  - {slug: page-drawn, name: 'The list is drawn', summary: 'The script draws the saved list.', agent: C:component/app.js, lines: "58"}"""

_CODE = (
    "You write one {what} of a web app from its specification alone; you have never seen its text. The "
    "specification lists the file, its components, its interfaces (exact signatures), the structures defined in it, "
    "the behaviours and cases about them, the settings and dependencies it touches, the program's words, what it "
    "reaches in the other files (the page's controls, the other scripts' functions, the sheets' custom properties, "
    "each with the file it lives in), and the questions still open (where one is open, do what the items say).\n"
    "Write the whole file:\n"
    "{points}\n"
    "- every behaviour, edge and error as specified: the exact words a person sees, the exact addresses, keys and "
    "values;\n"
    "- nothing from another address, and no library, unless a dependency lists it.\n"
    "Where the specification is silent, choose the plainest {title} a competent programmer would write, and add "
    "nothing it does not ask for. No build step, no framework, no tests. Return only the file, in one fenced code "
    "block.")

_CODE_WORDS = {
    "html": {"what": "page (HTML)", "title": "HTML",
             "points": "- every control and form the page's interface lists, with exactly its id, name, type and "
                       "label, in the forms it names; a doctype, a title and the language;\n"
                       "- the scripts and sheets it loads, by the paths their files give (a module as "
                       "type=\"module\"); an inline script or style only where the specification says the page has "
                       "one;"},
    "javascript": {"what": "script (JavaScript)", "title": "JavaScript",
                   "points": "- every interface listed, with exactly its name, its kind (function, class or method) "
                             "and its parameters in the same order with their defaults, exported where the "
                             "specification says it is;\n"
                             "- every event wired to the element and handler the behaviours name; imports of the "
                             "other files by the paths their files give;"},
    "css": {"what": "style sheet (CSS)", "title": "CSS",
            "points": "- a rule for every selector the behaviours name, written with the ids and classes the page "
                      "and the scripts use, exactly;\n"
                      "- every custom property the settings list, with its value, where the setting says it is set; "
                      "every @media the behaviours name;"},
}

CODE_SYSTEMS = {lang: _CODE.format(**words) for lang, words in _CODE_WORDS.items()}

#: What a web app's README says it needs, in place of "the Python and packages it needs".
README_NEEDS = "the browser and the outside addresses it needs"
README_USES = "every use as what a person does on the page and what they then see (use the cases' exact words)"


def language(path: str) -> str | None:
    """The web language a file is in, by its suffix, or None for any other file."""
    lang = _languages.of_path(path)
    return lang.name if lang is not None and lang.name in READ_SYSTEMS else None


def read_system(path: str) -> str | None:
    return READ_SYSTEMS.get(language(path) or "")


def code_system(path: str) -> str | None:
    return CODE_SYSTEMS.get(language(path) or "")


def is_web(name: str) -> bool:
    """Whether a fabulac's source language (the request's `language` input) is one of the web's three."""
    return name in READ_SYSTEMS


__all__ = ["CODE_SYSTEMS", "READ_SHAPE", "READ_SYSTEMS", "README_NEEDS", "README_USES", "code_system", "is_web",
           "language", "read_system"]
