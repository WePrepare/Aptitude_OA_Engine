"""A small, exact syllogism checker, so the keys for syllogism items are computed, not guessed. Pure.

Statements and conclusions are the four classic forms: ``All X are Y`` (A), ``No X is Y`` (E), ``Some X are Y`` (I) and
``Some X are not Y`` (O). A conclusion *follows* when it is true in every situation where all the statements are true.
Following the convention the workbook's own answers use (its option "Only (1), (3) and (4)" for ``All goats are
tigers, all tigers are lions``), "All X are Y" and "Some X are Y" both say that some X exists; "No X is Y" does not.
Anything else (possibility wording, "is a", a term that is not a plain noun) is refused, never guessed.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


class Unparseable(ValueError):
    """The sentence is not one of the four forms; the item is set aside rather than keyed on a guess."""


@dataclass(frozen=True)
class Statement:
    form: str          # "A" | "E" | "I" | "O"
    x: str
    y: str


_ART = re.compile(r"^(?:the|a|an)\s+", re.I)
_PATTERNS = [
    ("O", re.compile(r"^some\s+(.+?)\s+(?:are|is)\s+not\s+(.+)$", re.I)),
    ("A", re.compile(r"^all\s+(.+?)\s+(?:are|is)\s+(.+)$", re.I)),
    ("E", re.compile(r"^no\s+(.+?)\s+(?:are|is)\s+(.+)$", re.I)),
    ("I", re.compile(r"^some\s+(.+?)\s+(?:are|is)\s+(.+)$", re.I)),
]
_POSSIBILITY = re.compile(r"possib|definitely|probab|may be|might|can be|never", re.I)


def _singular(t: str) -> str:
    """"books" and "book" are the same term. Crude on purpose: it only has to agree with itself within one item."""
    if len(t) > 3 and t.endswith("ies"):
        return t[:-3] + "y"
    if len(t) > 4 and t.endswith(("oes", "ses", "xes", "ches", "shes")):
        return t[:-2]
    if len(t) > 3 and t.endswith("s") and not t.endswith(("ss", "us", "is")):
        return t[:-1]
    return t


def _term(t: str) -> str:
    t = t.strip().rstrip(".").strip().lower()
    for _ in range(2):
        t = _ART.sub("", t)
    if not t or len(t.split()) > 3:
        raise Unparseable(t)
    return _singular(t)


def parse_statement(text: str) -> Statement:
    s = re.sub(r"\s+", " ", text.strip().rstrip("."))
    if _POSSIBILITY.search(s):
        raise Unparseable(s)
    for form, pat in _PATTERNS:
        m = pat.match(s)
        if m:
            x, y = _term(m.group(1)), _term(m.group(2))
            if x == y:
                raise Unparseable(s)
            return Statement(form, x, y)
    raise Unparseable(s)


def _holds(form: str, x: bool, y: bool) -> bool:
    """Does a region (x in it?, y in it?) satisfy the universal form?"""
    return (not x or y) if form == "A" else not (x and y)


def follows(premises: list[Statement], conclusion: Statement) -> bool:
    """True when `conclusion` holds in every situation that satisfies all `premises`."""
    terms = sorted({t for s in premises + [conclusion] for t in (s.x, s.y)})
    idx = {t: i for i, t in enumerate(terms)}
    regions = range(1, 1 << len(terms))                 # a region = which terms an object belongs to

    def has(r: int, t: str) -> bool:
        return bool(r >> idx[t] & 1)

    allowed = [r for r in regions
               if all(_holds(p.form, has(r, p.x), has(r, p.y)) for p in premises if p.form in "AE")]
    some = [[r for r in allowed if (has(r, p.x) and has(r, p.y) if p.form == "I" else has(r, p.x) and not has(r, p.y))]
            for p in premises if p.form in "IO"]
    some += [[r for r in allowed if has(r, p.x)] for p in premises if p.form == "A"]      # "All X" says some X exists
    if any(not c for c in some):
        raise Unparseable("the statements cannot all be true together")
    c = conclusion
    if c.form == "E":
        # It fails if some allowed region breaks it, since that region can simply be made non-empty.
        return not any(not _holds(c.form, has(r, c.x), has(r, c.y)) for r in allowed)
    if c.form == "A":
        # Holds in every region, and (as a premise would) says some X exists, which must be guaranteed.
        return (not any(not _holds("A", has(r, c.x), has(r, c.y)) for r in allowed)
                and any(all(has(r, c.x) for r in cands) for cands in some))
    target = {r for r in regions if (has(r, c.x) and has(r, c.y) if c.form == "I" else has(r, c.x) and not has(r, c.y))}
    # It fails only if every "some" statement can be witnessed outside the target.
    return any(all(r in target for r in cands) for cands in some)


def contradictory(a: Statement, b: Statement) -> bool:
    """A/O and E/I pairs about the same two terms: exactly one of them is always true."""
    same = {a.x, a.y} == {b.x, b.y}
    if not same:
        return False
    if {a.form, b.form} == {"E", "I"}:
        return True
    return {a.form, b.form} == {"A", "O"} and (a.x, a.y) == (b.x, b.y)


def verdict(premises: list[Statement], conclusions: list[Statement]) -> tuple[frozenset[int], bool]:
    """(which conclusions follow, whether the two are an either-or pair). Numbering starts at 1."""
    got = frozenset(i + 1 for i, c in enumerate(conclusions) if follows(premises, c))
    either = (len(conclusions) == 2 and not got and contradictory(*conclusions))
    return got, either


_NUM = {"1": 1, "2": 2, "3": 3, "4": 4, "i": 1, "ii": 2, "iii": 3, "iv": 4}


def option_meaning(text: str, n: int) -> frozenset[int] | str | None:
    """What an answer option claims: a set of conclusion numbers, ``"either"``, or None if it cannot be read."""
    t = re.sub(r"\s+", " ", text.strip().lower().rstrip("."))
    if re.search(r"\beither\b", t):
        return "either"
    if re.search(r"\bnone of (?:the )?(?:four|these)\b|\bneither\b", t):
        return frozenset()
    if re.search(r"\ball (?:the )?(?:four|follow)|\ball of (?:the )?(?:above|these)|\bboth\b", t):
        return frozenset(range(1, n + 1))
    nums = [m.group(0) for m in re.finditer(r"(?<![a-z])(?:iv|iii|ii|i|[1-4])(?![a-z])", re.sub(r"[()]", " ", t))]
    if "only" in t and nums:
        return frozenset(_NUM[x] for x in nums)
    return None


def key_for(premises: list[str], conclusions: list[str], options: dict[str, str]) -> tuple[str | None, str]:
    """(option label, the reason). Label is None when the item cannot be keyed soundly."""
    try:
        ps = [parse_statement(p) for p in premises]
        cs = [parse_statement(c) for c in conclusions]
        got, either = verdict(ps, cs)
    except Unparseable as e:
        return None, f"not keyed: {e}"
    meanings = {k: option_meaning(v, len(cs)) for k, v in options.items()}
    want: frozenset[int] | str = "either" if either else got
    hits = [k for k, m in meanings.items() if m == want]
    if len(hits) == 1:
        pair = " (either-or pair)" if either else ""
        return hits[0], f"computed: conclusions {sorted(got) or 'none'} follow{pair}"
    return None, f"not keyed: computed {sorted(got) or 'none'} but {len(hits)} options match"
