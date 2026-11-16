"""Which bank items may be served, and how much their key can be trusted (EC-10.8: a wrong key teaches a wrong method).

An item is served only if its key is in one of three tiers, and the tier is always shown to the student:

  verified   a person reviewed the key and confirmed or corrected it.
  computed   a program worked the answer out exactly (the syllogism checker), not a guess.
  draft      a model drafted it, marked high or medium confidence, and no person has reviewed it yet.

A low-confidence draft, an unkeyed item and anything in quarantine are never served. A draft is served only with a
visible "answer key not reviewed yet" label, and its results never go to the skill profile.
"""
from __future__ import annotations

DRAFT_CONFIDENCE = ("high", "medium")


def key_tier(item: dict) -> str | None:
    """verified | computed | draft, or None when the key cannot be served."""
    key = item.get("key")
    if not key or not key.get("label"):
        return None
    if key.get("status") == "verified":
        return "verified"
    if key.get("basis") == "computed":
        return "computed"
    if key.get("basis") == "model_draft" and key.get("confidence") in DRAFT_CONFIDENCE:
        return "draft"
    return None


def servable(item: dict, quarantined: frozenset[str] | set[str] = frozenset()) -> bool:
    return key_tier(item) is not None and item["id"] not in quarantined


def servable_items(bank: list[dict], quarantined: frozenset[str] | set[str] = frozenset(),
                   topic: str | None = None) -> list[dict]:
    return [i for i in bank if servable(i, quarantined) and (topic is None or i["topic"] == topic)]


def scoring_keys(bank: list[dict], quarantined: frozenset[str] | set[str] = frozenset()) -> dict[str, str]:
    """The keys scoring may use: the servable tiers only. A low-confidence draft never decides a student's marks."""
    return {i["id"]: i["key"]["label"] for i in bank if servable(i, quarantined)}


def shortfall(bank: list[dict], topic: str, needed: int, quarantined: frozenset[str] | set[str] = frozenset()) -> int:
    """How many more servable items a section needs (EC-10.9). Zero when there are enough."""
    return max(needed - len(servable_items(bank, quarantined, topic)), 0)
