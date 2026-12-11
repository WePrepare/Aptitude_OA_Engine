"""The questions a student may be given: verified bank items, questions made in code (``generate/``), and (only while
allowed) clearly labelled samples.

A real item is servable only when a person has verified its key (``serving.py``). A sample item is a plain test question
written for trying the flow; it is marked ``sample`` on every response, so it is never mistaken for the real bank.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import logging
import os
import random
import tempfile
from functools import lru_cache
from pathlib import Path

from . import config, serving
from .generate import core
from .patterns import Pattern


@lru_cache(maxsize=1)
def _reserve() -> dict[str, dict]:
    with gzip.open(config.ROOT / "data/generated-reserve.json.gz", "rt", encoding="utf-8") as stream:
        return json.load(stream)


#: An id always builds the same question, and nothing here changes an item, so building it once is enough.
@lru_cache(maxsize=20_000)
def _made(item_id: str) -> dict | None:
    try:
        return core.make(item_id)
    except (RuntimeError, ArithmeticError, ValueError):
        logging.getLogger(__name__).warning("Generator failed for %s", item_id, exc_info=True)
        return _reserve().get(item_id)


def _verified_groups(ids: list[str], pulled: frozenset[str], seed: str) -> list[str]:
    """Replace an unusable group as a whole, so five DI questions still refer to one chart."""
    out = []
    rng = random.Random(seed)
    offset = 0
    while offset < len(ids):
        name = core.template_of(ids[offset])
        size = core.TEMPLATES[name].parts
        group = ids[offset:offset + size]
        offset += len(group)
        if all(_made(i) is not None for i in group):
            out.extend(group)
            continue
        reserve = _reserve()
        starts = [i for i in reserve if core.template_of(i) == name and (size == 1 or i.endswith(":0"))]
        rng.shuffle(starts)
        for first in starts:
            candidates = [first] if size == 1 else [f"{first[:-1]}{n}" for n in range(len(group))]
            if all(i not in pulled and i not in ids and i not in out for i in candidates):
                out.extend(candidates)
                break
    return out


def _read(path: Path) -> list[dict]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []


def reports() -> list[str]:
    """What students have reported and nobody has released yet."""
    return sorted(path.read_text(encoding="utf-8") for path in (config.DATA / "reported").glob("*.txt"))


def release(target: str) -> bool:
    """A person checked the key and it stands: serve and score it again."""
    path = config.DATA / "reported" / (hashlib.sha256(target.encode()).hexdigest() + ".txt")
    if not path.exists():
        return False
    path.unlink()
    return True


def quarantined(data: Path | None = None) -> frozenset[str]:
    """Item ids and generator template ids pulled pending review (EC-10.8): a plain list in ``quarantine.json``."""
    directory = data or config.DATA
    reports = directory / "reported"
    return frozenset(_read(directory / "quarantine.json")) | frozenset(
        path.read_text(encoding="utf-8") for path in reports.glob("*.txt")
    )


def report_key(item_id: str) -> None:
    """Publish a separate atomic record per template or bank item so concurrent reports cannot overwrite each other."""
    target = core.template_of(item_id) or item_id
    reports = config.DATA / "reported"
    reports.mkdir(exist_ok=True)
    path = reports / (hashlib.sha256(target.encode()).hexdigest() + ".txt")
    if path.exists():
        return
    with tempfile.NamedTemporaryFile(dir=reports, delete=False) as tmp:
        tmp.write(target.encode())
    os.replace(tmp.name, path)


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
    if pattern.section_patterns:
        locks = [lock_state(pattern.for_section(i), data=data) for i in range(len(pattern.sections))]
        return {"locked": any(x["locked"] for x in locks),
                "reason": next((x["reason"] for x in locks if x["locked"]), None),
                "ready": sum(min(x["ready"], x["needed"]) for x in locks), "needed": sum(x["needed"] for x in locks),
                "draft_keys": any(x["draft_keys"] for x in locks)}
    needed = pattern.sections[0].question_count if pattern.source == "sample" else (
        config.UNLOCK_AT or pattern.sections[0].question_count)
    ready = len(pool_for(pattern, data=data))
    if pattern.source in ("generated", "mixed"):
        ready += len(core.ids_for(pattern.area, needed, "lock", skip=quarantined(data), topic=pattern.topic))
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
    pulled = quarantined(data)
    made = _verified_groups(core.ids_for(pattern.area, want - keep, seed, skip=pulled, topic=pattern.topic), pulled,
                            seed)
    typed = 0
    for n, item_id in enumerate(made):
        if typed < pattern.numeric and (as_typed := core.as_typed(item_id)):
            made[n], typed = as_typed, typed + 1
    chosen = from_bank[:want - len(made)] + made
    if pattern.source == "mixed":                     # a data set's questions stay together, so only a mix is shuffled
        random.Random(seed).shuffle(chosen)
    return chosen, (want if len(chosen) < want else None)
