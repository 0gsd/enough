"""The prompts of the fabulaw's staged derive (0.9.4, lane LWb; `enough/thym/moves/law.py`): one system prompt for each
stage a model is asked in (cast, laws, rank, closure, collide, supply) and one user message built from the request's
inputs. A request names its stage in the input `fabulaw`; a request that names none is another builder's (None).

Every prompt holds the derive to the design's one rule: a derive never invents law. A model cites the lines of the
part it is shown for everything it gives, leaves out what the part does not say, and writes no default unless it is
the supply stage, which runs only when the person asked for `supply: defaults`. No model has yet been run on these
prompts: the tests stand a hand-made trial in for one, and a real run is owed (docs/v094-landed-LWb.md).
"""
from __future__ import annotations

from typing import Any

COMMON = ("Answer in YAML only, with no prose before or after it. Quote any value that holds a colon, a hash, a brace, "
          "a bracket or a quote mark. Use the canon's own words where they serve, in plain English.")

NEVER_INVENT = ("Give only what the lines you are shown say, or what follows from them; cite the lines for every "
                "entry (lines: 12 or 12-14), and only lines you are shown. Where the canon does not say something, "
                "leave the field out: the build marks it pending and asks the continuity's owner. Write stance: "
                "observed when a line says it, deduced when it follows and no one line says it; never anything else.")

SYSTEMS = {
    "cast": (
        "You read one part of a canon: the text that says what holds in a bounded world (a fictional setting, a "
        "game, a ruleset, an institution). From this part, list the continuity's cast: the words it uses in its own "
        "sense (terms), who can act or be bound (parties: kind is person, machine, body or role; is names the "
        "parties it also is), where or when a law applies (reaches: kind is place, time, phase, state or company; "
        "within names a larger reach), the things it is made of (things), and the numbers it keeps (quantities: "
        "what they measure, their unit, range, where they start, a floor or ceiling, fixed when nothing inside "
        "the continuity changes them). Skip what the cast so far already holds. " + NEVER_INVENT),
    "laws": (
        "You read one part of a canon, with its cast. List what a party can do (acts: by names the parties), the "
        "ordered runs of steps (procedures, each step with its agent), and the laws. A law has a force: must or "
        "must-not (a duty), should or should-not (manners: nothing follows a breach but its natural cost), may (a "
        "liberty), can (a power to change something), cannot (the absence of a power), counts-as (a definition), "
        "holds (how the world is; every equation). Give what it binds, where it reaches, what it is of, what it "
        "reads and writes, its formula when the canon gives one, its exceptions (unless: when, then), what "
        "follows a breach of a duty, who enforces it, and what it leaves to someone (left-to: who, how). Name "
        "parties, reaches, things and quantities by the slugs of the cast. Give no rank: a later stage ranks the "
        "laws. " + NEVER_INVENT),
    "rank": (
        "You set the laws of a canon in ranks: levels of authority, a lower number prevailing, no two sharing a "
        "number. A rank is breakable when a party can act against its laws. Give every law shown exactly one rank. "
        "Where one law is an exception to another, name it: unless {law, when, then, by}, by the law that makes "
        "the exception; an exception is never of a lower rank than the law it bends. Cite the lines each rank "
        "rests on. " + NEVER_INVENT),
    "closure": (
        "A canon's laws must close: every party that acts names its residual law, the law that holds for it when "
        "no other law speaks. For each party listed, give the residual law the canon states or implies, citing its "
        "lines; or name a law already read that says it (law: its id), or one you give here for another party; or "
        "answer none: true when the canon gives nothing, and the build records a gap. Then, for each finding "
        "listed (a field the canon leaves unsaid, or an act no law names), give a short name and one sentence "
        "saying what the canon leaves unsaid. Do not fill the gap: say only what is missing. " + NEVER_INVENT),
    "collide": (
        "You judge pairs of laws that share what they are about, read or write. For each pair, say whether they "
        "collide: whether some situation inside the continuity makes one demand what the other forbids, or makes "
        "both claim one thing. When they collide, say how it is settled: rank (the lower-numbered rank prevails), "
        "exception (one names the other as its exception), later (the later text), narrower (the narrower law), "
        "or nothing when the canon does not settle it; then wins names the law that prevails, or the reading in "
        "words. Never answer ruling: only the continuity's owner rules, and nothing makes the build ask them. "
        + NEVER_INVENT),
    "supply": (
        "The person asked for a world that can run, so the canon's silences get defaults. For the one gap shown, "
        "write one law that closes it, as plainly and as narrowly as the gap needs, naming only items the "
        "fabulaw holds and one of its ranks. It is written as supplied, marked, and sourced to the gap; the owner "
        "may rule on it later. Answer none: true when no default fits without changing what the canon says."),
}

SHAPES = {
    "cast": """terms:
  - {word: patch, sense: 'A pile of cards with a place of its own beside the board.', lines: 21-25}
parties:
  - {slug: player, name: a player, summary: Anyone playing the match., kind: person, lines: '5'}
reaches:
  - {slug: match, name: A match, summary: From configuration until the winner is decided., kind: time, lines: '33'}
things:
  - {slug: deck, name: a deck, summary: 54 letter cards., lines: '9'}
quantities:
  - {slug: players, name: players, summary: How many play., measure: count, range: {min: 1}, fixed: true, lines: '5'}""",
    "laws": """acts:
  - {slug: recycle, name: recycle a card, summary: Put a card under the draw patch and take the top one., by: [player],
     on: [draw-patch], does: the card goes to the bottom of the draw patch, lines: '35'}
procedures:
  - slug: configuration
    name: Configuration
    summary: The steps that set a match up.
    by: [table]
    starts: the players have a space and a deck
    lines: 13-29
    steps:
      - {name: Determine the playing space, summary: The space and its decorum are settled., lines: '15'}
laws:
  - {slug: deck-is-54, name: A deck is 54 letter cards, says: One deck holds 54 letter cards., force: holds,
     of: [deck], fixed: true, lines: '9', stance: observed}""",
    "rank": """ranks:
  - {slug: materials, name: The materials, summary: What the cards and the board are., number: 1, breakable: false,
     lines: 5-11}
laws:
  C:law/deck-is-54: materials
unless: []""",
    "closure": """residual:
  - {party: C:party/acting-player, slug: only-two-decisions, name: A decision is to recycle or to play,
     says: 'A decision is one of two things: recycle a card or play a card.', force: must, rank: C:rank/rules,
     breach: none, lines: '33', stance: observed}
  - {party: C:party/table, none: true}
gaps:
  - {id: P:gap/configuration-1-space-agent, name: Who settles the playing space,
     summary: The rules do not say who determines the playing space and its decorum.}""",
    "collide": """pairs:
  - {of: [C:law/must-form-a-word, C:law/one-card-per-stack], collide: yes, slug: stackword-of-one-card,
     name: A stackword and the one-card rule, summary: 'A stack must spell a word, yet one card of a stack scores.',
     says: The two cannot both hold of a stack of three., when: a stack of two or three cards is scored,
     settled-by: nothing}
  - {of: [C:law/recycle, C:law/play], collide: no}""",
    "supply": """law: {name: The table decides the deal patch, says: 'After the deal, the rest of the deal patch is set
  aside.', force: holds, rank: C:rank/agreement, of: [C:structure/deal-patch]}""",
}

ORDER = ("name", "path", "part", "heading", "lines", "batch", "bounds", "cast", "acts", "ranks", "laws", "residual",
         "gaps", "pairs", "gap", "near", "parts", "text")


def _text(inputs: dict, name: str) -> str:
    v = (inputs or {}).get(name)
    v = v[0] if isinstance(v, tuple) else v
    if v is None:
        return ""
    return v.text() if hasattr(v, "text") else str(v)


def step(inputs: dict) -> str | None:
    s = _text(inputs, "fabulaw")
    return s if s in SYSTEMS else None


def messages(contract: dict, inputs: dict) -> list[dict] | None:
    """The messages of one request of the derive, or None when the request names no stage of it."""
    s = step(inputs)
    if s is None:
        return None
    parts = []
    for k in ORDER:
        v = _text(inputs, k)
        if not v:
            continue
        fence = k in ("text", "cast", "acts", "ranks", "laws", "residual", "gaps", "pairs", "gap", "near", "parts")
        parts.append(f"{k}:\n```\n{v}\n```" if fence else f"{k}: {v}")
    says = ((contract or {}).get("schema") or {}).get("says") or ""
    user = "\n\n".join(parts) + (f"\n\nAnswer: {says}." if says else "") + \
        f"\n\nIn this shape (the values are examples):\n```yaml\n{SHAPES[s]}\n```"
    failed = _text(inputs, "failed")
    if failed:
        user += f"\n\nThe last answer could not be taken: {failed}. Answer again, whole."
    return [{"role": "system", "content": SYSTEMS[s] + " " + COMMON}, {"role": "user", "content": user}]


#: The host's table (enough/thym_host.py, `PROMPT_MODULES`): move -> builder, None for a request that is not a stage
#: of the fabulaw's derive, so that the host asks the next builder.
PROMPTS: dict[str, Any] = {"derive": messages, "construe": messages}

__all__ = ["COMMON", "NEVER_INVENT", "PROMPTS", "SHAPES", "SYSTEMS", "messages", "step"]
