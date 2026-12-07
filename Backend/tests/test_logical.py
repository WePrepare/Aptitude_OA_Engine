"""FR-10.8: a puzzle has exactly one solution. These tests solve each question from its WORDS, as a student must, with
their own search, and compare with the key."""
import itertools
import re

import pytest

from backend_M10_Aptitude_OA_Engine.generate import core

SEEDS = range(200)


def items(template_id):
    return [core.make(i) for s in SEEDS for i in core.item_ids(template_id, s)]


def sentences(stem):
    return [s.strip() for s in stem.split(".") if s.strip()]


SEAT = {
    r"(\w) sits immediately to the left of (\w)": lambda p, a, b: p[a] == p[b] - 1,
    r"(\w) sits somewhere to the left of (\w)": lambda p, a, b: p[a] < p[b],
    r"(\w) sits next to (\w)": lambda p, a, b: abs(p[a] - p[b]) == 1,
    r"(\w) does not sit next to (\w)": lambda p, a, b: abs(p[a] - p[b]) != 1,
    r"(\w) sits at one of the two ends": lambda p, a: p[a] in (0, 4),
    r"(\w) sits exactly in the middle": lambda p, a: p[a] == 2,
}
SEAT_ASKED = {"at the left end": 0, "second from the left": 1, "in the middle": 2, "second from the right": 3,
              "at the right end": 4}


@pytest.mark.gate
def test_every_seating_puzzle_has_one_arrangement():
    for item in items("logical.seating.row.v1"):
        parts = sentences(item["stem"])
        people = re.findall(r"\b[A-Z]\b", parts[0])
        assert len(people) == 5, parts[0]
        clues = []
        for line in parts[1:-1]:
            rule, found = next((rule, m) for pattern, rule in SEAT.items() if (m := re.fullmatch(pattern, line)))
            clues.append((rule, found.groups()))
        fits = [order for order in itertools.permutations(people)
                if all(rule({name: i for i, name in enumerate(order)}, *names) for rule, names in clues)]
        assert len(fits) == 1, (item["stem"], len(fits))
        asked = re.fullmatch(r"Who sits (.+)\?", parts[-1]).group(1)
        assert item["options"][item["key"]] == fits[0][SEAT_ASKED[asked]], item["stem"]


@pytest.mark.gate
def test_every_ranking_puzzle_has_one_order():
    place = {"the tallest": 0, "the second tallest": 1, "third in height": 2, "the second shortest": 3,
             "the shortest": 4}
    for item in items("logical.ranking.height.v1"):
        parts = sentences(item["stem"])
        people = re.findall(r"\b[A-Z]\b", parts[0])
        taller = [m.groups() for line in parts[1:-1] if (m := re.fullmatch(r"(\w) is taller than (\w)", line))]
        assert len(taller) == len(parts) - 2, item["stem"]
        fits = [o for o in itertools.permutations(people) if all(o.index(a) < o.index(b) for a, b in taller)]
        assert len(fits) == 1, (item["stem"], len(fits))
        asked = re.fullmatch(r"Who is (.+)\?", parts[-1]).group(1)
        assert item["options"][item["key"]] == fits[0][place[asked]], item["stem"]


def relation(facts, who, to):
    """From `X is the <word> of Y` facts alone: siblings share a family, a parent sits one family above."""
    family = {}                                          # person -> the person standing for their set of siblings

    def of(p):
        while family.get(p, p) != p:
            p = family[p]
        return p

    for a, word, b in facts:
        if word in ("brother", "sister"):
            family[of(a)] = of(b)
    up = {}                                              # sibling set -> the sibling sets of its parents
    male = {a for a, word, _ in facts if word in ("father", "brother", "son")}
    for a, word, b in facts:
        if word in ("father", "mother"):
            up.setdefault(of(b), set()).add(of(a))
        elif word in ("son", "daughter"):
            up.setdefault(of(a), set()).add(of(b))
    a, b = of(who), of(to)
    boy = who in male
    if a == b:
        return "brother" if boy else "sister"
    if a in up.get(b, ()):
        # a is in the parents' generation of `to`: the parent named, or that parent's brother or sister
        named = any((x == who and w in ("father", "mother") and of(y) == b) or
                    (y == who and w in ("son", "daughter") and of(x) == b) for x, w, y in facts)
        return ("father" if boy else "mother") if named else ("uncle" if boy else "aunt")
    if b in up.get(a, ()):
        child = any((x == who and w in ("son", "daughter") and y == to) or
                    (x == to and w in ("father", "mother") and y == who) for x, w, y in facts)
        return ("son" if boy else "daughter") if child else ("nephew" if boy else "niece")
    if any(a in up.get(middle, ()) for middle in up.get(b, ())):
        return "grandfather" if boy else "grandmother"
    if any(b in up.get(middle, ()) for middle in up.get(a, ())):
        return "grandson" if boy else "granddaughter"
    raise AssertionError(f"no relation found in {facts}")


@pytest.mark.gate
def test_every_family_puzzle_reads_to_its_key():
    for item in items("logical.family.chain.v1"):
        parts = sentences(item["stem"])
        facts = [re.fullmatch(r"(\w) is the (\w+) of (\w)", line).groups() for line in parts[:-1]]
        who, to = re.fullmatch(r"How is (\w) related to (\w)\?", parts[-1]).groups()
        assert item["options"][item["key"]] == relation(facts, who, to), item["stem"]


@pytest.mark.gate
def test_every_walk_ends_where_its_key_says():
    headings = ["north", "east", "south", "west"]
    step = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}
    for item in items("logical.direction.walk.v1"):
        stem = item["stem"]
        heading, first = re.search(r"walks (\d+) m", stem) and (re.search(r"faces (\w+)", stem).group(1),
                                                                int(re.search(r"walks (\d+) m", stem).group(1)))
        x, y = step[heading][0] * first, step[heading][1] * first
        for turn, distance in re.findall(r"turns (left|right) and walks (\d+) m", stem):
            heading = headings[(headings.index(heading) + (1 if turn == "right" else -1)) % 4]
            x, y = x + step[heading][0] * int(distance), y + step[heading][1] * int(distance)
        way = ("north" if y > 0 else "south") + "-" + ("east" if x > 0 else "west")
        assert item["options"][item["key"]] == f"{int((x * x + y * y) ** 0.5)} m {way}", stem
        assert int((x * x + y * y) ** 0.5) ** 2 == x * x + y * y, stem
