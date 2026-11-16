"""The questions a student may be given: verified bank items, and (only while allowed) clearly labelled samples.

A real item is servable only when a person has verified its key (``serving.py``). A sample item is a plain test question
written for trying the flow; it is marked ``sample`` on every response, so it is never mistaken for the real bank.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from . import config, serving
from .patterns import Pattern


def _read(path: Path) -> list[dict]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []


def quarantined(data: Path | None = None) -> frozenset[str]:
    """Item ids pulled pending review (EC-10.8). A plain list of ids in ``quarantine.json``."""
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
