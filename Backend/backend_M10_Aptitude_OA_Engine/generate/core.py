"""Questions made in code (spec §6.2). An item is `(template, seed)` and nothing else, so it is rebuilt exactly whenever
it is needed and never stored.

A template builds a `Draft`: the stem, the answer, wrong answers that each stand for a real mistake, an explanation, and
`is_correct`, which decides whether a value is right WITHOUT the formula that produced the answer (by working forward,
or by counting every case). A wrong answer that `is_correct` accepts is never offered.

A released template is never edited in place: old attempts are reviewed by rebuilding their questions. Make a new
version (`...v2`) instead; `tests/test_generate.py` pins what each version makes.
"""
from __future__ import annotations

import random
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

LABELS = "ABCD"
SLIP = "a slip in the arithmetic"
_ID = re.compile(r"gen:([a-z0-9_.]+\.v\d+):(0|[1-9][0-9]{0,11})(?::([0-9]))?(#n)?")


@dataclass
class Draft:
    stem: str
    answer: Any
    wrong: list[tuple[Any, str]]                     # (value, the mistake it comes from), best first
    explain: str
    is_correct: Callable[[Any], bool]
    show: Callable[[Any], str | None]                # None: this value cannot be written, so it cannot be an option
    data: dict | None = None
    values_by_label: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Template:
    id: str                                          # area.topic.name.vN
    topic: str
    build: Callable[[random.Random], list[Draft] | None]     # None: these parameters make no good question
    parts: int = 1                                   # a data-interpretation set asks several questions of one dataset

    @property
    def area(self) -> str:
        return self.id.split(".", 1)[0]


TEMPLATES: dict[str, Template] = {}


def template(template_id: str, topic: str, parts: int = 1):
    def register(build):
        TEMPLATES[template_id] = Template(template_id, topic, build, parts)
        return build
    return register


# ---- writing values ---------------------------------------------------------------------------------------------
def number(value: Any) -> str | None:
    """A positive number a student can be shown exactly: a whole number, or at most two decimal places."""
    v = Fraction(value)
    if v <= 0:
        return None
    if v.denominator == 1:
        return str(v.numerator)
    if 100 % v.denominator == 0:
        return f"{float(v):.2f}".rstrip("0")
    return None


def with_unit(unit: str, before: str = "") -> Callable[[Any], str | None]:
    def show(value):
        text = number(value)
        return None if text is None else f"{before}{text}{unit}"
    return show


def counted(unit: str) -> Callable[[Any], str | None]:
    """"1 day", "2 days": the unit given in the plural."""
    def show(value):
        text = number(value)
        return None if text is None else f"{text} {unit[:-1] if text == '1' else unit}"
    return show


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def fraction(value: Any) -> str | None:
    v = Fraction(value)
    return f"{v.numerator}/{v.denominator}" if 0 < v < 1 else None


# ---- ids --------------------------------------------------------------------------------------------------------
def item_ids(template_id: str, seed: int) -> list[str]:
    parts = TEMPLATES[template_id].parts
    base = f"gen:{template_id}:{seed}"
    return [base] if parts == 1 else [f"{base}:{n}" for n in range(parts)]


def template_of(item_id: str) -> str | None:
    match = _ID.fullmatch(item_id)
    return match.group(1) if match else None


def _parse(item_id: str) -> tuple[Template, int, int] | None:
    match = _ID.fullmatch(item_id)
    t = TEMPLATES.get(match.group(1)) if match else None
    if t is None:
        return None
    part = match.group(3)
    if (part is None) != (t.parts == 1) or int(part or 0) >= t.parts:
        return None
    return t, int(match.group(2)), int(part or 0)


# ---- building ---------------------------------------------------------------------------------------------------
def _offer(draft: Draft) -> list[tuple[Any, str, str]] | None:
    """Three wrong options as (value, text, mistake), or None when this draft cannot make four different ones."""
    taken = {draft.show(draft.answer)}
    if None in taken or not draft.is_correct(draft.answer):
        return None
    candidates = list(draft.wrong)
    if isinstance(draft.answer, (int, Fraction)) and draft.show is not fraction:
        unit = 10 ** max(len(str(int(abs(draft.answer)))) - 2, 0)     # a filler the size of a believable slip
        candidates += [(draft.answer + step * unit, SLIP) for step in (1, -1, 2, 10, -2, 5)]
    out: list[tuple[Any, str, str]] = []
    for value, mistake in candidates:
        text = draft.show(value)
        if text is None or text in taken or draft.is_correct(value):
            continue
        taken.add(text)
        out.append((value, text, mistake))
        if len(out) == 3:
            return out
    return None


def _build(item_id: str) -> tuple[Template, Draft, list[tuple[Any, str, str | None]]] | None:
    parsed = _parse(item_id)
    if parsed is None:
        return None
    t, seed, part = parsed
    rng = random.Random(f"{t.id}:{seed}")
    for _ in range(500):                              # parameters that make no good question are drawn again
        drafts = t.build(rng)
        if drafts is None:
            continue
        offers = [_offer(d) for d in drafts]
        if any(o is None for o in offers):
            continue
        draft = drafts[part]
        options = [(draft.answer, draft.show(draft.answer), None), *offers[part]]
        random.Random(f"{t.id}:{seed}:{part}:order").shuffle(options)
        draft.values_by_label = {LABELS[i]: value for i, (value, _, _) in enumerate(options)}
        return t, draft, options
    raise RuntimeError(f"{t.id} found no usable parameters for seed {seed}")


def _typed(d: Draft) -> bool:
    """Whether the answer is a number a student can type and see marked exactly."""
    return isinstance(d.answer, (int, Fraction)) and d.show is not fraction and number(d.answer) is not None


def as_typed(item_id: str) -> str | None:
    """The typed-answer form of an item, or None when its answer is not a plain number."""
    built = _build(item_id)
    return f"{item_id}#n" if built and _typed(built[1]) else None


def draft(item_id: str) -> Draft | None:
    built = _build(item_id)
    return built[1] if built else None


def make(item_id: str) -> dict | None:
    """The item for an id, in the bank's shape, or None for an id that names nothing."""
    built = _build(item_id)
    if built is None:
        return None
    t, d, options = built
    typed = item_id.endswith("#n")
    if typed:
        if not _typed(d):
            return None
        shown = d.show(d.answer)
        return {"id": item_id, "stem": f"{d.stem} Type the number only.", "topic": t.topic, "area": t.area,
                "kind": "numeric", "unit": shown.replace(number(d.answer), "").strip(), "options": {},
                "key": number(d.answer), "traps": {number(v): m for v, _, m in options if m is not None},
                "explanation": d.explain, "sample": False, "draft": False, "tier": "computed",
                **({} if d.data is None else {"data": d.data})}
    item = {"id": item_id, "stem": d.stem, "topic": t.topic, "area": t.area,
            "options": {LABELS[i]: text for i, (_, text, _) in enumerate(options)},
            "key": next(LABELS[i] for i, (_, _, mistake) in enumerate(options) if mistake is None),
            "traps": {LABELS[i]: mistake for i, (_, _, mistake) in enumerate(options) if mistake is not None},
            "explanation": d.explain, "sample": False, "draft": False, "tier": "computed"}
    if d.data is not None:
        item["data"] = d.data
    return item


def templates_in(area: str) -> list[str]:
    return sorted(t for t, x in TEMPLATES.items() if x.area in area.split("+"))


def ids_for(area: str, count: int, seed: str, skip: frozenset[str] | set[str] = frozenset(),
            topic: str | None = None) -> list[str]:
    """`count` item ids for one attempt: every template of the area in turn, in an order and with seeds fixed by `seed`.
    `skip` contains pulled templates and individual item ids (EC-10.8)."""
    rng = random.Random(seed)
    names = [t for t in templates_in(area) if t not in skip and topic in (None, TEMPLATES[t].topic)]
    rng.shuffle(names)
    out: list[str] = []
    while names and len(out) < count:
        for name in names:
            group = item_ids(name, rng.randrange(10**9))
            if any(i in skip or i in out for i in group):
                continue
            out.extend(group)
            if len(out) >= count:
                break
    return out[:count]
