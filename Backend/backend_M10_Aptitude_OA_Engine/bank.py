"""The questions a student may be given: verified bank items, questions made in code (``generate/``), and (only while
allowed) clearly labelled samples.

A real item is servable only when a person has verified its key (``serving.py``). A sample item is a plain test question
written for trying the flow; it is marked ``sample`` on every response, so it is never mistaken for the real bank.
"""
from __future__ import annotations

import json
import random
from functools import lru_cache
from pathlib import Path

from . import config, serving
from .generate import core
from .patterns import Pattern

#: An id always builds the same question, and nothing here changes an item, so building it once is enough.
_made = lru_cache(maxsize=20_000)(core.make)


@lru_cache(maxsize=16)
def _parsed(path: Path, _changed: int, _size: int) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def _read(path: Path) -> list[dict]:
    """The file as it is now. It is parsed again only when it has changed: one page of results asks for the bank
    hundreds of times once there are other students to compare with. Nothing here changes an item it was given."""
    try:
        now = path.stat()
        return _parsed(path, now.st_mtime_ns, now.st_size)
    except FileNotFoundError:
        return []


def keys_version(data: Path | None = None) -> tuple[int, int]:
    """Changes when the bank's file does, so anything worked out from its keys knows to work it out again."""
    try:
        now = ((data or config.DATA) / "items.json").stat()
        return now.st_mtime_ns, now.st_size
    except FileNotFoundError:
        return 0, 0


def quarantined(data: Path | None = None) -> frozenset[str]:
    """Item ids and generator template ids pulled pending review (EC-10.8): a plain list in ``quarantine.json``."""
    return frozenset(_read((data or config.DATA) / "quarantine.json"))


#: Which aptitude area a bank topic belongs to. Anything not listed here is verbal.
LOGICAL_TOPICS = frozenset({"Syllogisms", "Critical reasoning", "Logical ordering of sentences"})


def area_of(topic: str) -> str:
    return "logical" if topic in LOGICAL_TOPICS else "verbal"


def _bank_item(it: dict) -> dict:
    tier = serving.key_tier(it)
    return {"id": it["id"], "stem": it["stem"], "options": it["options"], "topic": it["topic"],
            "key": it["key"]["label"], "sample": False, "area": area_of(it["topic"]),
            "tier": tier, "draft": tier == "draft"}


def pool(*, allow_sample: bool | None = None, data: Path | None = None) -> dict[str, dict]:
    """id -> {id, stem, options, topic, key, sample, area, tier, draft}. Keys stay server side."""
    data = data or config.DATA
    allow = config.ALLOW_SAMPLE if allow_sample is None else allow_sample
    out: dict[str, dict] = {}
    banned = quarantined(data)
    for it in serving.servable_items(_read(data / "items.json"), banned):
        if serving.key_tier(it) == "draft" and not config.SERVE_DRAFTS:
            continue
        out[it["id"]] = _bank_item(it)
    if allow:
        for it in _read(data / "sample_items.json"):
            if it["id"] not in banned:
                out[it["id"]] = {**it, "sample": True, "area": "sample", "tier": "sample", "draft": False}
    return out


def pool_for(pattern: Pattern, *, data: Path | None = None) -> dict[str, dict]:
    """The questions THIS pattern may serve: a bank pattern serves its own area's servable questions, a sample pattern
    only samples. The two never mix, so a student always knows which kind of question they are looking at."""
    data = data or config.DATA
    if pattern.source == "sample":
        return {i: it for i, it in pool(allow_sample=config.ALLOW_SAMPLE, data=data).items() if it["sample"]}
    return {i: it for i, it in pool(allow_sample=False, data=data).items() if it["area"] == pattern.area}


def lock_state(pattern: Pattern, *, data: Path | None = None) -> dict:
    """Whether a pattern may be started, and why not. Locked until it has a full section of questions to serve."""
    needed = pattern.sections[0].question_count if pattern.source == "sample" else (
        config.UNLOCK_AT or pattern.sections[0].question_count)
    ready = len(pool_for(pattern, data=data))
    if pattern.source in ("generated", "mixed"):
        ready += len(core.ids_for(pattern.area, needed, "lock", skip=quarantined(data)))
    if pattern.source == "sample" and not config.ALLOW_SAMPLE:
        return {"locked": True, "ready": 0, "needed": needed, "reason": "Sample questions are switched off.",
                "draft_keys": False}
    locked = ready < needed
    return {"locked": locked, "ready": ready, "needed": needed,
            "reason": f"Locked until it has enough questions: {ready} of {needed} ready." if locked else None,
            "draft_keys": any(it["draft"] for it in pool_for(pattern, data=data).values())}


def everything(*, data: Path | None = None) -> dict[str, dict]:
    """Every item that has a key, servable or not, so a review can still show a question that was pulled afterwards."""
    data = data or config.DATA
    out = {it["id"]: {"id": it["id"], "stem": it["stem"], "options": it["options"], "topic": it["topic"],
                      "key": it["key"]["label"], "sample": False, "area": area_of(it["topic"]),
                      "tier": serving.key_tier(it), "draft": serving.key_tier(it) == "draft"}
           for it in _read(data / "items.json") if it.get("key")}
    out.update({it["id"]: {**it, "sample": True, "area": "sample", "tier": "sample", "draft": False}
                for it in _read(data / "sample_items.json")})
    return out


def select(items: dict[str, dict], pattern: Pattern, seed: str) -> tuple[list[str], int | None]:
    """The section's question ids in a fixed order for this attempt, and what it was shortened from (EC-10.9).

    The pool is already one kind (``pool_for``), so real and sample questions are never mixed in a section."""
    want = pattern.sections[0].question_count
    real = sorted(i for i, it in items.items() if not it["sample"])
    sample = sorted(i for i, it in items.items() if it["sample"])
    rng = random.Random(seed)
    rng.shuffle(real)
    rng.shuffle(sample)
    chosen = (real + sample)[:want]
    return chosen, (want if len(chosen) < want else None)


def banned_among(ids: list[str], *, data: Path | None = None) -> frozenset[str]:
    """Which of these items are pulled, by their own id or by their template's."""
    pulled = quarantined(data)
    return frozenset(i for i in ids if i in pulled or core.template_of(i) in pulled)


def items_for(ids: list[str], *, data: Path | None = None) -> dict[str, dict]:
    """The servable items among these ids, bank and generated alike. Keys stay server side."""
    served = pool(data=data)
    banned = banned_among(ids, data=data)
    out = {}
    for i in ids:
        item = served.get(i) or (None if i in banned else _made(i))
        if item:
            out[i] = item
    return out


def shown_for(ids: list[str], *, data: Path | None = None) -> dict[str, dict]:
    """Like ``items_for`` but including what was pulled afterwards, so a review can still show the question."""
    known = everything(data=data)
    return {i: item for i in ids if (item := known.get(i) or _made(i))}


def select_for(pattern: Pattern, seed: str, *, data: Path | None = None) -> tuple[list[str], int | None]:
    """The ids of one section. A mixed area takes three in ten from the bank and the rest from the generator, and
    fills from whichever has more if the other runs short."""
    from_bank, short = select(pool_for(pattern, data=data), pattern, seed)
    if pattern.source not in ("generated", "mixed"):
        return from_bank, short
    want = pattern.sections[0].question_count
    keep = min(len(from_bank), want * 3 // 10)
    made = core.ids_for(pattern.area, want - keep, seed, skip=quarantined(data))
    chosen = from_bank[:want - len(made)] + made
    if pattern.source == "mixed":                     # a data set's questions stay together, so only a mix is shuffled
        random.Random(seed).shuffle(chosen)
    return chosen, (want if len(chosen) < want else None)
