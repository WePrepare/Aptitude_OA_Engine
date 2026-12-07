"""Logical reasoning. Arrangement puzzles are built clue by clue until a search over every arrangement finds exactly
one (FR-10.8); a clue that did not narrow the search is not printed."""
from __future__ import annotations

import itertools
import math

from .core import Draft, number, template

NAMES = "ABCDEFGHKLMNPRSTV"


def _solve(people, clues):
    """Every order of `people` (as name -> place) that satisfies all the clues."""
    places = ({name: i for i, name in enumerate(order)} for order in itertools.permutations(people))
    return [p for p in places if all(rule(p) for rule, _ in clues)]


def _narrow(rng, people, candidates):
    """Clues, taken at random and kept only when they narrow the search, until one arrangement is left. Then any clue
    the others already imply is dropped."""
    rng.shuffle(candidates)
    clues, left = [], math.factorial(len(people))
    for clue in candidates:
        now = len(_solve(people, [*clues, clue]))
        if 0 < now < left:
            clues.append(clue)
            left = now
        if left == 1:
            break
    if left != 1:
        return None
    for clue in list(clues):
        rest = [c for c in clues if c is not clue]
        if len(_solve(people, rest)) == 1:
            clues = rest
    return clues


SEAT_ASKED = ("at the left end", "second from the left", "in the middle", "second from the right", "at the right end")


@template("logical.seating.row.v1", "Seating arrangement")
def seating(rng):
    people = sorted(rng.sample(NAMES, 5))
    truth = people[:]
    rng.shuffle(truth)
    at = {name: i for i, name in enumerate(truth)}
    candidates = []
    for a, b in itertools.permutations(people, 2):
        if at[a] == at[b] - 1:
            candidates.append((lambda p, a=a, b=b: p[a] == p[b] - 1, f"{a} sits immediately to the left of {b}."))
        if at[a] < at[b]:
            candidates.append((lambda p, a=a, b=b: p[a] < p[b], f"{a} sits somewhere to the left of {b}."))
        if abs(at[a] - at[b]) == 1:
            candidates.append((lambda p, a=a, b=b: abs(p[a] - p[b]) == 1, f"{a} sits next to {b}."))
        else:
            candidates.append((lambda p, a=a, b=b: abs(p[a] - p[b]) != 1, f"{a} does not sit next to {b}."))
    for a in people:
        if at[a] in (0, 4):
            candidates.append((lambda p, a=a: p[a] in (0, 4), f"{a} sits at one of the two ends."))
        if at[a] == 2:
            candidates.append((lambda p, a=a: p[a] == 2, f"{a} sits exactly in the middle."))
    clues = _narrow(rng, people, candidates)
    if clues is None or not 3 <= len(clues) <= 5:
        return None
    asked = rng.randrange(5)
    answer = truth[asked]
    others = [p for p in people if p != answer]
    rng.shuffle(others)
    return [Draft(
        f"Five friends {', '.join(people[:4])} and {people[4]} sit in a row, all facing the same way. "
        f"{' '.join(text for _, text in clues)} Who sits {SEAT_ASKED[asked]}?",
        answer,
        [(name, "did not use every clue") for name in others],
        f"Only one order fits every clue, from left to right: {', '.join(truth)}.",
        lambda v: all(p[v] == asked for p in _solve(people, clues)), str)]


HEIGHT_ASKED = ("the tallest", "the second tallest", "third in height", "the second shortest", "the shortest")


@template("logical.ranking.height.v1", "Ranking")
def ranking(rng):
    people = sorted(rng.sample(NAMES, 5))
    truth = people[:]
    rng.shuffle(truth)                                   # tallest first
    candidates = [(lambda p, a=a, b=b: p[a] < p[b], f"{a} is taller than {b}.")
                  for a, b in itertools.combinations(truth, 2)]
    clues = _narrow(rng, people, candidates)
    if clues is None:
        return None
    asked = rng.randrange(5)
    answer = truth[asked]
    others = [p for p in people if p != answer]
    rng.shuffle(others)
    return [Draft(
        f"Five students {', '.join(people[:4])} and {people[4]} are all of different heights. "
        f"{' '.join(text for _, text in clues)} Who is {HEIGHT_ASKED[asked]}?",
        answer,
        [(name, "did not chain all the comparisons") for name in others],
        f"From tallest to shortest: {', '.join(truth)}.",
        lambda v: all(p[v] == asked for p in _solve(people, clues)), str)]


#: (P is the .. of Q, Q is the .. of R) -> what P is to R.
FAMILY = {
    ("father", "father"): "grandfather", ("father", "mother"): "grandfather",
    ("mother", "father"): "grandmother", ("mother", "mother"): "grandmother",
    ("brother", "father"): "uncle", ("brother", "mother"): "uncle",
    ("sister", "father"): "aunt", ("sister", "mother"): "aunt",
    ("son", "brother"): "nephew", ("son", "sister"): "nephew",
    ("daughter", "brother"): "niece", ("daughter", "sister"): "niece",
    ("son", "son"): "grandson", ("son", "daughter"): "grandson",
    ("daughter", "son"): "granddaughter", ("daughter", "daughter"): "granddaughter",
}
RELATIONS = ("grandfather", "grandmother", "uncle", "aunt", "nephew", "niece", "grandson", "granddaughter")
MEN = ("grandfather", "uncle", "nephew", "grandson")


@template("logical.family.chain.v1", "Blood relations")
def family(rng):
    chain = rng.choice(sorted(FAMILY))
    answer = FAMILY[chain]
    words = list(chain)
    if rng.random() < 0.6:                               # a brother or sister of the last person changes nothing
        words.append(rng.choice(("brother", "sister")))
    people = rng.sample("JKLMNPQRSTVW", len(words) + 1)
    facts = [f"{a} is the {word} of {b}." for a, word, b in zip(people, words, people[1:], strict=False)]
    same_sex = [r for r in RELATIONS if r != answer and (r in MEN) == (answer in MEN)]
    other_sex = [r for r in RELATIONS if (r in MEN) != (answer in MEN)]
    rng.shuffle(same_sex)
    rng.shuffle(other_sex)
    return [Draft(
        f"{' '.join(facts)} How is {people[0]} related to {people[-1]}?",
        answer,
        [(r, "mixed up the generation") for r in same_sex[:2]] + [(r, "mixed up who is male") for r in other_sex[:2]],
        f"Follow the links one at a time: {people[0]} is the {answer} of {people[-1]}.",
        lambda v: v == FAMILY[chain], str)]


HEADINGS = ("north", "east", "south", "west")
STEP = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}
TRIPLES = ((3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15), (12, 16, 20), (7, 24, 25), (20, 21, 29))
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east"}


def _walk(facing, legs):
    """Where a walk ends: legs are (turn or None, metres)."""
    x = y = 0
    for turn, metres in legs:
        if turn:
            facing = HEADINGS[(HEADINGS.index(facing) + (1 if turn == "right" else -1)) % 4]
        x, y = x + STEP[facing][0] * metres, y + STEP[facing][1] * metres
    return x, y


@template("logical.direction.walk.v1", "Direction sense")
def walk(rng):
    a, b, h = rng.choice(TRIPLES)
    scale, extra, turn = rng.choice((1, 2, 3)), rng.randrange(2, 20), rng.choice(("left", "right"))
    if rng.random() < 0.5:
        a, b = b, a
    a, b, h = a * scale, b * scale, h * scale
    facing = rng.choice(HEADINGS)
    legs = [(None, a + extra), (turn, b), (turn, extra)]
    x, y = _walk(facing, legs)
    ns, ew = "north" if y > 0 else "south", "east" if x > 0 else "west"
    answer = f"{h} m {ns}-{ew}"
    walked = sum(metres for _, metres in legs)

    def forward(v):
        end_x, end_y = _walk(facing, legs)
        way = ("north" if end_y > 0 else "south") + "-" + ("east" if end_x > 0 else "west")
        return v.endswith(way) and int(v.split()[0]) ** 2 == end_x ** 2 + end_y ** 2

    return [Draft(
        f"Ravi faces {facing} and walks {a + extra} m. He turns {turn} and walks {b} m. "
        f"He turns {turn} and walks {extra} m. How far is he from where he started, and in which direction?",
        answer,
        [(f"{h} m {OPPOSITE[ns]}-{OPPOSITE[ew]}", "gave the way back to the start"),
         (f"{walked} m {ns}-{ew}", "added up the whole walk"),
         (f"{a + b} m {ns}-{ew}", "added the two sides instead of taking the straight line"),
         (f"{h} m {ns}-{OPPOSITE[ew]}", "turned the wrong way once")],
        f"He ends {a} m {facing} of the start and {b} m to the {turn} of that line, "
        f"so the straight distance is {h} m, {ns}-{ew}.",
        forward, str)]


@template("logical.series.second_difference.v1", "Number series")
def second_difference(rng):
    first, step, more = rng.randrange(1, 40), rng.randrange(2, 12), rng.randrange(1, 9)
    terms = [first]
    for i in range(5):
        terms.append(terms[-1] + step + more * i)
    shown, answer = terms[:5], terms[5]

    def holds(v):
        gaps = [b - a for a, b in itertools.pairwise([*shown, v])]
        return len({b - a for a, b in itertools.pairwise(gaps)}) == 1

    return [Draft(
        f"What comes next in the series {', '.join(map(str, shown))}?",
        answer,
        [(shown[-1] + (shown[-1] - shown[-2]), "repeated the last gap"),
         (answer + more, "grew the gap twice"), (answer - 1, "a slip in the arithmetic")],
        f"The gaps grow by {more} each time, so the next term is {answer}.",
        holds, number)]


@template("logical.series.times_plus.v1", "Number series")
def times_plus(rng):
    first, times, plus = rng.randrange(2, 12), rng.choice((2, 3)), rng.randrange(1, 10)
    terms = [first]
    for _ in range(5):
        terms.append(terms[-1] * times + plus)
    shown, answer = terms[:4], terms[4]

    def holds(v):
        m = (shown[2] - shown[1]) // (shown[1] - shown[0])
        c = shown[1] - m * shown[0]
        return all(b == m * a + c for a, b in itertools.pairwise([*shown, v]))

    return [Draft(
        f"What comes next in the series {', '.join(map(str, shown))}?",
        answer,
        [(shown[-1] * times, "forgot the amount added each time"),
         (shown[-1] + (shown[-1] - shown[-2]), "repeated the last gap"),
         (answer + plus, "added the extra twice")],
        f"Each term is {times} times the one before, plus {plus}: {answer}.",
        holds, number)]


@template("logical.series.interleaved.v1", "Number series")
def interleaved(rng):
    a, b = rng.randrange(2, 40), rng.randrange(41, 90)
    up, down = rng.randrange(2, 10), rng.randrange(2, 9)
    shown = [a, b, a + up, b - down, a + 2 * up, b - 2 * down]
    answer = a + 3 * up

    def holds(v):
        odd = [*shown[0::2], v]
        return len({y - x for x, y in itertools.pairwise(odd)}) == 1

    return [Draft(
        f"What comes next in the series {', '.join(map(str, shown))}?",
        answer,
        [(shown[-1] - down, "continued the other series"), (shown[-1] + up, "treated it as one series"),
         (shown[4] + down, "used the other series' step")],
        f"Two series take turns. The one in the odd places rises by {up}, so the next term is {answer}.",
        holds, number)]
