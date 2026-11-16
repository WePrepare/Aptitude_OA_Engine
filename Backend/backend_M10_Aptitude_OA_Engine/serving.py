"""Which bank items may be served as scored. The rule: only an item whose key a person has verified (EC-10.8)."""
from __future__ import annotations


def servable(item: dict, quarantined: frozenset[str] | set[str] = frozenset()) -> bool:
    key = item.get("key")
    return bool(item.get("servable") and key and key.get("status") == "verified" and item["id"] not in quarantined)


def servable_items(bank: list[dict], quarantined: frozenset[str] | set[str] = frozenset(),
                   topic: str | None = None) -> list[dict]:
    return [i for i in bank if servable(i, quarantined) and (topic is None or i["topic"] == topic)]


def scoring_keys(bank: list[dict], quarantined: frozenset[str] | set[str] = frozenset()) -> dict[str, str]:
    """The keys scoring may use: verified ones only. An unverified draft never decides a student's marks."""
    return {i["id"]: i["key"]["label"] for i in bank if servable(i, quarantined)}


def shortfall(bank: list[dict], topic: str, needed: int, quarantined: frozenset[str] | set[str] = frozenset()) -> int:
    """How many more verified items a section needs (EC-10.9). Zero when there are enough."""
    return max(needed - len(servable_items(bank, quarantined, topic)), 0)
