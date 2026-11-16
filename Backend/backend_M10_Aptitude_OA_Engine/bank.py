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


def pool(*, allow_sample: bool | None = None, data: Path | None = None) -> dict[str, dict]:
    """id -> {id, stem, options, topic, key, sample}. Keys stay server side."""
    data = data or config.DATA
    allow = config.ALLOW_SAMPLE if allow_sample is None else allow_sample
    out: dict[str, dict] = {}
    banned = quarantined(data)
    for it in serving.servable_items(_read(data / "items.json"), banned):
        out[it["id"]] = {"id": it["id"], "stem": it["stem"], "options": it["options"], "topic": it["topic"],
                         "key": it["key"]["label"], "sample": False}
    if allow:
        for it in _read(data / "sample_items.json"):
            if it["id"] not in banned:
                out[it["id"]] = {**it, "sample": True}
    return out


def everything(*, data: Path | None = None) -> dict[str, dict]:
    """Every item that has a key, servable or not, so a review can still show a question that was pulled afterwards."""
    data = data or config.DATA
    out = {it["id"]: {"id": it["id"], "stem": it["stem"], "options": it["options"], "topic": it["topic"],
                      "key": it["key"]["label"], "sample": False}
           for it in _read(data / "items.json") if it.get("key")}
    out.update({it["id"]: {**it, "sample": True} for it in _read(data / "sample_items.json")})
    return out


def select(items: dict[str, dict], pattern: Pattern, seed: str) -> tuple[list[str], int | None]:
    """The section's question ids in a fixed order for this attempt, and what it was shortened from (EC-10.9).

    Real questions come first; samples only fill what real ones cannot, so a growing bank pushes samples out."""
    want = pattern.sections[0].question_count
    real = sorted(i for i, it in items.items() if not it["sample"])
    sample = sorted(i for i, it in items.items() if it["sample"])
    rng = random.Random(seed)
    rng.shuffle(real)
    rng.shuffle(sample)
    chosen = (real + sample)[:want]
    return chosen, (want if len(chosen) < want else None)
