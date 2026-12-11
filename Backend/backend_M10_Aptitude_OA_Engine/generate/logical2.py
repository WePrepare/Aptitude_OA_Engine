"""More logical reasoning: arrangement puzzles solved by search (FR-10.8), and coding, series, relation and spatial
templates whose answers are checked by decoding or counting."""

from __future__ import annotations

import datetime as dt
import itertools
import string

from .core import Draft, number, ordinal, template
from .logical import HEADINGS, NAMES

LETTERS = string.ascii_uppercase


def one(stem, answer, wrong, explain, is_correct, show=str):
    return [Draft(stem, answer, wrong, explain, is_correct, show)]


# ---- arrangement puzzles ----------------------------------------------------------------------------------------
def _puzzle(rng, space, candidates):
    """Clues kept only while they narrow `space`, until one arrangement is left; implied clues are then dropped."""
    rng.shuffle(candidates)
    clues, left = [], space
    for rule, text in candidates:
        now = [a for a in left if rule(a)]
        if 0 < len(now) < len(left):
            clues.append((rule, text))
            left = now
        if len(left) == 1:
            break
    if len(left) != 1:
        return None
    for clue in list(clues):
        rest = [c for c in clues if c is not clue]
        if sum(all(r(a) for r, _ in rest) for a in space) == 1:
            clues = rest
    return clues if 2 <= len(clues) <= 6 else None


def _asked(rng, clues, space, people, truth_value, wanted, stem, how):
    answer = truth_value
    others = [p for p in people if p != answer]
    rng.shuffle(others)

    def solved(v):
        return all(wanted(a) == v for a in space if all(r(a) for r, _ in clues))

    return one(
        f"{stem} {' '.join(t for _, t in clues)} {how}",
        answer,
        [(p, "did not use every clue") for p in others],
        "Only one arrangement fits every clue.",
        solved,
    )


@template("logical.seating.circle.v1", "Seating arrangement")
def circle(rng):
    people = sorted(rng.sample(NAMES, 5))
    first = people[0]
    # Seats 0..4 go clockwise; the first person is fixed in seat 0, so rotations are not counted twice.
    space = [{first: 0, **{p: i + 1 for i, p in enumerate(order)}} for order in itertools.permutations(people[1:])]
    truth = rng.choice(space)
    candidates = []
    for a, b in itertools.permutations(people, 2):
        for rule, text in (
            (lambda p, a=a, b=b: (p[a] - p[b]) % 5 == 1, f"{a} sits immediately to the left of {b}."),
            (lambda p, a=a, b=b: (p[a] - p[b]) % 5 in (1, 4), f"{a} sits next to {b}."),
            (lambda p, a=a, b=b: (p[a] - p[b]) % 5 not in (1, 4), f"{a} does not sit next to {b}."),
        ):
            if rule(truth):
                candidates.append((rule, text))
    clues = _puzzle(rng, space, candidates)
    if clues is None:
        return None
    who = rng.choice(people)
    answer = next(p for p in people if (truth[p] - truth[who]) % 5 == 1)
    # Facing the centre, a person's left is the next seat clockwise.
    return _asked(
        rng,
        clues,
        space,
        [p for p in people if p != who],
        answer,
        lambda a: next(p for p in people if (a[p] - a[who]) % 5 == 1),
        f"Five friends {', '.join(people)} sit around a circular table facing the centre.",
        f"Who sits immediately to the left of {who}?",
    )


@template("logical.puzzle.floors.v1", "Floor puzzles")
def floors(rng):
    people = sorted(rng.sample(NAMES, 5))
    space = [{p: i + 1 for i, p in enumerate(order)} for order in itertools.permutations(people)]
    truth = rng.choice(space)
    candidates = []
    for a, b in itertools.permutations(people, 2):
        for rule, text in (
            (lambda p, a=a, b=b: p[a] == p[b] + 1, f"{a} lives immediately above {b}."),
            (lambda p, a=a, b=b: p[a] > p[b], f"{a} lives on a higher floor than {b}."),
            (lambda p, a=a, b=b: abs(p[a] - p[b]) == 2, f"Exactly one floor lies between {a} and {b}."),
        ):
            if rule(truth):
                candidates.append((rule, text))
    for a in people:
        if truth[a] % 2:
            candidates.append((lambda p, a=a: p[a] % 2 == 1, f"{a} lives on an odd-numbered floor."))
        else:
            candidates.append((lambda p, a=a: p[a] % 2 == 0, f"{a} lives on an even-numbered floor."))
    clues = _puzzle(rng, space, candidates)
    if clues is None:
        return None
    floor = rng.randrange(1, 6)
    return _asked(
        rng,
        clues,
        space,
        people,
        next(p for p in people if truth[p] == floor),
        lambda a: next(p for p in people if a[p] == floor),
        f"{', '.join(people)} live on five floors, numbered 1 (lowest) to 5, one on each.",
        f"Who lives on floor {floor}?",
    )


WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")


@template("logical.puzzle.schedule.v1", "Scheduling puzzles")
def schedule(rng):
    people = sorted(rng.sample(NAMES, 5))
    space = [{p: i for i, p in enumerate(order)} for order in itertools.permutations(people)]
    truth = rng.choice(space)
    candidates = []
    for a, b in itertools.permutations(people, 2):
        for rule, text in (
            (lambda p, a=a, b=b: p[a] < p[b], f"{a} speaks before {b}."),
            (lambda p, a=a, b=b: p[a] == p[b] - 1, f"{a} speaks the day before {b}."),
            (lambda p, a=a, b=b: abs(p[a] - p[b]) > 1, f"{a} and {b} do not speak on neighbouring days."),
        ):
            if rule(truth):
                candidates.append((rule, text))
    for a in people:
        for i, day in enumerate(WEEK):
            if truth[a] != i and rng.random() < 0.2:
                candidates.append((lambda p, a=a, i=i: p[a] != i, f"{a} does not speak on {day}."))
    clues = _puzzle(rng, space, candidates)
    if clues is None:
        return None
    day = rng.randrange(5)
    return _asked(
        rng,
        clues,
        space,
        people,
        next(p for p in people if truth[p] == day),
        lambda a: next(p for p in people if a[p] == day),
        f"{', '.join(people)} each give one talk, one a day from Monday to Friday.",
        f"Who speaks on {WEEK[day]}?",
    )


COLOURS = ("red", "blue", "green", "yellow")


@template("logical.puzzle.matching.v1", "Matching puzzles")
def matching(rng):
    people = sorted(rng.sample(NAMES, 4))
    space = [dict(zip(people, order, strict=True)) for order in itertools.permutations(COLOURS)]
    truth = rng.choice(space)
    candidates = []
    for p in people:
        for c in COLOURS:
            if truth[p] != c:
                candidates.append((lambda a, p=p, c=c: a[p] != c, f"{p} does not like {c}."))
    for p, q in itertools.combinations(people, 2):
        pair = sorted(rng.sample(COLOURS, 2))
        if {truth[p], truth[q]} == set(pair):
            candidates.append(
                (
                    lambda a, p=p, q=q, pair=pair: {a[p], a[q]} == set(pair),
                    f"{p} and {q} like {pair[0]} and {pair[1]}, in some order.",
                )
            )
    clues = _puzzle(rng, space, candidates)
    if clues is None:
        return None
    colour = rng.choice(COLOURS)
    return _asked(
        rng,
        clues,
        space,
        people,
        next(p for p in people if truth[p] == colour),
        lambda a: next(p for p in people if a[p] == colour),
        f"{', '.join(people)} each like a different one of red, blue, green and yellow.",
        f"Who likes {colour}?",
    )


# ---- letters and coding -----------------------------------------------------------------------------------------
PLAIN = (
    "PLANET",
    "MARKET",
    "SILVER",
    "BRIDGE",
    "CANDLE",
    "FOREST",
    "GARDEN",
    "ORANGE",
    "PENCIL",
    "ROCKET",
    "STREAM",
    "WINDOW",
    "BASKET",
    "CASTLE",
    "DOCTOR",
    "ENGINE",
    "FLOWER",
    "HAMMER",
    "ISLAND",
    "JUNGLE",
)


def _shift(word, by):
    return "".join(LETTERS[(LETTERS.index(c) + by) % 26] for c in word)


@template("logical.coding.shift.v1", "Coding and decoding")
def coding_shift(rng):
    by = rng.choice((1, 2, 3, 4, 5, -1, -2, -3))
    shown, asked = rng.sample(PLAIN, 2)
    answer = _shift(asked, by)
    return one(
        f"In a certain code, {shown} is written as {_shift(shown, by)}. How is {asked} written in that code?",
        answer,
        [
            (_shift(asked, -by), "shifted the wrong way"),
            (_shift(asked, by + 1), "shifted one place too far"),
            (_shift(asked, by)[::-1], "reversed the word as well"),
            (_shift(asked, by - 1), "shifted one place short"),
        ],
        f"Each letter moves {abs(by)} places {'forward' if by > 0 else 'back'} in the alphabet.",
        lambda v: _shift(v, -by) == asked,
    )


def _mirror(word):
    return "".join(LETTERS[25 - LETTERS.index(c)] for c in word)


@template("logical.coding.mirror.v1", "Coding and decoding")
def coding_mirror(rng):
    shown, asked = rng.sample(PLAIN, 2)
    answer = _mirror(asked)
    return one(
        f"In a certain code, {shown} is written as {_mirror(shown)}. How is {asked} written in that code?",
        answer,
        [
            (_mirror(asked)[::-1], "reversed the word as well"),
            (_shift(asked, 13), "shifted by half the alphabet"),
            (_shift(answer, 1), "counted from the wrong end by one"),
            (asked[::-1], "only reversed the word"),
        ],
        "Each letter is swapped with the one as far from the other end: A with Z, B with Y.",
        lambda v: _mirror(v) == asked,
    )


@template("logical.coding.position_sum.v1", "Coding and decoding")
def position_sum(rng):
    shown, asked = rng.sample(PLAIN, 2)
    extra = rng.choice((0, 1, 2, 3, 5, 10))

    def value(word):
        return sum(LETTERS.index(c) + 1 for c in word) + extra

    return one(
        f"If {shown} is coded as {value(shown)}, how is {asked} coded?",
        value(asked),
        [
            (value(asked) - len(asked), "counted A as 0"),
            (
                value(asked) - extra if extra else value(asked) + 6,
                "missed the amount added" if extra else "counted A as 2",
            ),
            (value(asked) + 26, "counted a letter twice"),
        ],
        "Add the places of the letters in the alphabet" + (f", then {extra}." if extra else "."),
        lambda v: v - extra == sum(string.ascii_uppercase.find(c) + 1 for c in asked),
        number,
    )


@template("logical.series.letters.v1", "Letter series")
def letter_series(rng):
    start, step, grow = rng.randrange(26), rng.randrange(1, 8), rng.choice((0, 1, 2))
    places = [start]
    for i in range(5):
        places.append(places[-1] + step + grow * i)
    shown, answer = [LETTERS[p % 26] for p in places[:5]], LETTERS[places[5] % 26]

    def holds(v):
        seq = [*shown, v]
        gaps = [(LETTERS.index(b) - LETTERS.index(a)) % 26 for a, b in itertools.pairwise(seq)]
        return all((b - a) % 26 == grow for a, b in itertools.pairwise(gaps))

    wrong = [(LETTERS[(places[5] + d) % 26], "miscounted the gap") for d in (1, -1, -grow or 2, step, -2)]
    return one(
        f"What letter comes next: {', '.join(shown)}?",
        answer,
        wrong,
        f"The gaps start at {step}" + (f" and grow by {grow} each time." if grow else " and stay the same."),
        holds,
    )


@template("logical.series.letter_pairs.v1", "Letter series")
def letter_pairs(rng):
    a, b = rng.randrange(26), rng.randrange(26)
    up, down = rng.randrange(1, 6), rng.randrange(1, 6)
    pairs = [LETTERS[(a + up * i) % 26] + LETTERS[(b - down * i) % 26] for i in range(5)]
    shown, answer = pairs[:4], pairs[4]

    def holds(v):
        seq = [*shown, v]
        return all(
            len({(LETTERS.index(y[i]) - LETTERS.index(x[i])) % 26 for x, y in itertools.pairwise(seq)}) == 1
            for i in (0, 1)
        )

    return one(
        f"What comes next: {', '.join(shown)}?",
        answer,
        [
            (answer[::-1], "swapped the two letters"),
            (_shift(answer, 1), "moved both letters on one more"),
            (answer[0] + shown[-1][1], "moved only the first letter"),
            (shown[-1][0] + answer[1], "moved only the second"),
        ],
        f"The first letter moves forward {up} and the second back {down}.",
        holds,
    )


@template("logical.series.squares.v1", "Number series")
def squares(rng):
    start, add, power = rng.randrange(1, 25), rng.randrange(-5, 12), rng.choice((2, 3))
    terms = [(start + i) ** power + add for i in range(6)]
    if terms[0] <= 0:
        return None
    shown, answer = terms[:5], terms[5]

    def holds(v):
        diffs = [*shown, v]
        for _ in range(power):
            diffs = [b - a for a, b in itertools.pairwise(diffs)]
        return len(set(diffs)) == 1

    return one(
        f"What comes next in the series {', '.join(map(str, shown))}?",
        answer,
        [
            (shown[-1] + (shown[-1] - shown[-2]), "repeated the last gap"),
            ((start + 6) ** power + add, "skipped a term"),
            ((start + 5) ** power, "forgot the amount added"),
        ],
        f"Each term is a {'square' if power == 2 else 'cube'} {'plus' if add >= 0 else 'minus'} {abs(add)}.",
        holds,
        number,
    )


@template("logical.series.alternating.v1", "Number series")
def alternating(rng):
    first, times, less = rng.randrange(3, 30), rng.choice((2, 3)), rng.randrange(1, 9)
    terms = [first]
    for i in range(6):
        terms.append(terms[-1] * times if i % 2 == 0 else terms[-1] - less)
    if min(terms) <= 0:
        return None
    shown, answer = terms[:6], terms[6]

    def holds(v):
        seq = [*shown, v]
        return all(b == a * times if i % 2 == 0 else b == a - less for i, (a, b) in enumerate(itertools.pairwise(seq)))

    return one(
        f"What comes next in the series {', '.join(map(str, shown))}?",
        answer,
        [
            (shown[-1] * times, "multiplied when it was time to subtract"),
            (shown[-1] - 2 * less, "subtracted twice"),
            (shown[-1] + (shown[-1] - shown[-2]), "repeated the last gap"),
        ],
        f"The steps alternate: times {times}, then minus {less}.",
        holds,
        number,
    )


@template("logical.analogy.number.v1", "Analogies")
def number_analogy(rng):
    a, b = rng.sample(range(3, 40), 2)
    extra = rng.choice((-1, 1, -3, 3, 5))

    def rule(n):
        return n * n + extra

    return one(
        f"{a} is to {rule(a)} as {b} is to what?",
        rule(b),
        [
            (b * b, "forgot the adjustment"),
            (b * b - extra, "adjusted the wrong way"),
            (b * a + extra, "multiplied by the first number"),
        ],
        f"The number is squared, then {abs(extra)} is {'added' if extra > 0 else 'taken away'}.",
        lambda v: v - b * b == rule(a) - a * a,
        number,
    )


@template("logical.odd.primes.v1", "Odd one out")
def odd_prime(rng):
    primes = [n for n in range(11, 200) if all(n % d for d in range(2, int(n**0.5) + 1))]
    odd = rng.choice([n for n in range(21, 200, 2) if any(n % d == 0 for d in range(3, int(n**0.5) + 1, 2))])
    others = rng.sample(primes, 3)

    def prime(n):
        return sum(n % d == 0 for d in range(1, n + 1)) == 2

    shown = sorted([odd, *others])
    return one(
        f"Which one does not belong with the others: {', '.join(map(str, shown))}?",
        str(odd),
        [(str(n), "missed a factor") for n in others],
        f"{odd} is the only one that is not prime.",
        lambda v: not prime(int(v)) and all(prime(n) for n in shown if n != int(v)),
    )


# ---- relations, ranking, direction ------------------------------------------------------------------------------
@template("logical.ranking.both_ends.v1", "Ranking")
def both_ends(rng):
    total = rng.randrange(20, 90)
    left = rng.randrange(3, total - 3)
    right = total - left + 1
    name = rng.choice(("Meena", "Kiran", "Farah", "Joseph", "Divya", "Arjun"))
    return one(
        f"In a row, {name} is {ordinal(left)} from the left end and {ordinal(right)} from the right end. "
        "How many people are in the row?",
        total,
        [
            (left + right, f"counted {name} twice"),
            (left + right - 2, f"left {name} out"),
            (left + right + 1, "added one instead of taking one away"),
        ],
        f"{left} + {right} counts {name} twice.",
        lambda v: len(range(1, left + 1)) + len(range(left + 1, int(v) + 1)) == int(v) and int(v) - left + 1 == right,
        number,
    )


@template("logical.family.symbols.v1", "Blood relations")
def family_symbols(rng):
    sym = rng.sample("@#$&*", 3)
    people = rng.sample("JKLMNPQRSTVW", 3)
    a, b, c = people
    first_word, second_word = rng.choice(
        (("father", "brother"), ("mother", "sister"), ("father", "sister"), ("mother", "brother"))
    )
    meaning = {sym[0]: "father", sym[1]: "mother", sym[2]: "brother or sister"}
    first = sym[0] if first_word == "father" else sym[1]
    answer = f"{a} is the {'uncle' if second_word == 'brother' else 'aunt'} of {c}"
    # a (brother/sister) of b, who is parent of c; the clue says whether a is male or female.
    gender = "male" if second_word == "brother" else "female"
    legend = "; ".join(f"X {s} Y means X is the {m} of Y" for s, m in meaning.items())
    return one(
        f"{legend}. If {a} is {gender} and the expression {a} {sym[2]} {b} {first} {c} holds, which is true?",
        answer,
        [
            (f"{a} is the {'aunt' if second_word == 'brother' else 'uncle'} of {c}", "mixed up who is male"),
            (f"{c} is the {'uncle' if second_word == 'brother' else 'aunt'} of {a}", "read the relation backwards"),
            (f"{a} is the grandparent of {c}", "mixed up the generation"),
            (f"{b} is the {'uncle' if second_word == 'brother' else 'aunt'} of {c}", "mixed up the two people"),
        ],
        f"{a} is a {'brother' if gender == 'male' else 'sister'} of {b}, who is a parent of {c}.",
        lambda v: v == answer,
    )


@template("logical.direction.facing.v1", "Direction sense")
def facing(rng):
    start = rng.randrange(4)
    turns = [rng.choice(("right", "left", "right", "left", "back")) for _ in range(rng.randrange(4, 8))]
    quarter = {"right": 1, "left": 3, "back": 2}
    answer = HEADINGS[(start + sum(quarter[t] for t in turns)) % 4]

    def forward(v):
        at = start
        for t in turns:
            for _ in range(quarter[t]):
                at = (at + 1) % 4
        return HEADINGS[at] == v

    words = ", then ".join("about" if t == "back" else t for t in turns)
    return one(
        f"A guard faces {HEADINGS[start]}. The guard turns {words}. Which way is the guard facing now?",
        answer,
        [(h, "lost track of one turn") for h in HEADINGS if h != answer],
        "A right turn is a quarter clockwise, a left turn three quarters, about is a half.",
        forward,
    )


# ---- spatial and counting ---------------------------------------------------------------------------------------
@template("logical.cube.painted.v1", "Cubes")
def painted_cube(rng):
    a, b, c = (rng.randrange(3, 11) for _ in range(3))
    faces = rng.choice((0, 1, 2))

    def count(v):
        hits = 0
        for x, y, z in itertools.product(range(a), range(b), range(c)):
            painted = (x == 0) + (x == a - 1) + (y == 0) + (y == b - 1) + (z == 0) + (z == c - 1)
            hits += painted == faces
        return v == hits

    inner = (a - 2, b - 2, c - 2)
    answer = {
        0: inner[0] * inner[1] * inner[2],
        1: 2 * (inner[0] * inner[1] + inner[1] * inner[2] + inner[0] * inner[2]),
        2: 4 * sum(inner),
    }[faces]
    words = {0: "no face", 1: "exactly one face", 2: "exactly two faces"}[faces]
    return one(
        f"A {a} x {b} x {c} block is painted on all six faces and then cut into unit cubes. "
        f"How many unit cubes have paint on {words}?",
        answer,
        [
            (a * b * c, "counted every cube"),
            ((a - 1) * (b - 1) * (c - 1), "removed one layer, not two"),
            (8, "gave the corner cubes"),
            (a * b * c - answer, "counted the others"),
        ],
        f"The inside of the block, once the outer layer is removed, is {inner[0]} x {inner[1]} x {inner[2]}.",
        count,
        number,
    )


@template("logical.grid.rectangles.v1", "Counting figures")
def rectangles(rng):
    w, h = rng.randrange(2, 12), rng.randrange(2, 12)
    shape = rng.choice(("rectangles", "squares"))

    def count(v):
        boxes = [
            (x2 - x1, y2 - y1)
            for x1, x2 in itertools.combinations(range(w + 1), 2)
            for y1, y2 in itertools.combinations(range(h + 1), 2)
        ]
        return v == (len(boxes) if shape == "rectangles" else sum(a == b for a, b in boxes))

    all_boxes = w * (w + 1) // 2 * (h * (h + 1) // 2)
    squares_only = sum((w - k) * (h - k) for k in range(min(w, h)))
    answer = all_boxes if shape == "rectangles" else squares_only
    return one(
        f"A grid is {w} small squares wide and {h} tall. How many {shape} of all sizes does it contain?",
        answer,
        [
            (w * h, "counted only the smallest ones"),
            (squares_only if shape == "rectangles" else all_boxes, "counted the other shape"),
            ((w + 1) * (h + 1), "counted the corner points"),
        ],
        "Count every size, not just the small squares.",
        count,
        number,
    )


@template("logical.clock.mirror.v1", "Clocks")
def mirror_clock(rng):
    h, m = rng.randrange(1, 13), rng.randrange(1, 60)

    def at(total):
        total %= 720
        return f"{total // 60 or 12}:{total % 60:02d}"

    now = (h % 12) * 60 + m
    answer = at(720 - now)
    return one(
        f"A clock seen in a mirror appears to show {at(now)}. What is the real time?",
        answer,
        [
            (at(780 - now), "added an extra hour"),
            (at(now + 360), "read the clock upside down"),
            (at(720 - now - 60), "an hour out"),
            (at(now), "took the image as the real time"),
        ],
        "A clock and its mirror image add up to 12 hours.",
        lambda v: (int(v.split(":")[0]) % 12 * 60 + int(v.split(":")[1]) + now) % 720 == 0,
    )


@template("logical.calendar.same_day.v1", "Calendars")
def date_gap(rng):
    first = dt.date(2024, 1, 1) + dt.timedelta(days=rng.randrange(1800))
    second = first + dt.timedelta(days=rng.randrange(25, 300))
    days = (second - first).days
    return one(
        f"How many days are there from {first.day} {first:%B %Y} to {second.day} {second:%B %Y}, counting the "
        "second date but not the first?",
        days,
        [
            (days + 1, "counted both dates"),
            (days - 1, "counted neither date"),
            ((second.month - first.month) % 12 * 30 + second.day - first.day, "took every month as 30 days"),
        ],
        f"Count the days left in {first:%B}, each whole month between, and the days into {second:%B}.",
        lambda v: first + dt.timedelta(days=int(v)) == second,
        number,
    )


@template("logical.deduction.order.v1", "Inequalities")
def inequalities(rng):
    names = rng.sample("ABCDEFGH", 4)
    signs = [rng.choice((">", ">=", "=")) for _ in range(3)]
    if signs.count("=") > 1:
        return None
    ops = {">": lambda x, y: x > y, ">=": lambda x, y: x >= y, "=": lambda x, y: x == y}
    worlds = [dict(zip(names, values, strict=True)) for values in itertools.product(range(4), repeat=4)]
    worlds = [w for w in worlds if all(ops[s](w[a], w[b]) for s, a, b in zip(signs, names, names[1:], strict=False))]

    def always(text):
        x, op, y = text.split()
        return all(ops[op](w[x], w[y]) for w in worlds)

    claims = [f"{x} {op} {y}" for x, y in itertools.permutations(names, 2) for op in (">", ">=", "=")]
    true = [c for c in claims if always(c) and abs(names.index(c[0]) - names.index(c[-1])) > 1]
    false = [c for c in claims if not always(c)]
    if not true:
        return None
    answer = rng.choice(true)
    rng.shuffle(false)
    facts = ", ".join(f"{a} {s} {b}" for s, a, b in zip(signs, names, names[1:], strict=False))
    return one(
        f"Given that {facts}, which of these must be true? (>= means greater than or equal to.)",
        answer,
        [(c, "assumed more than the facts say") for c in false],
        "Follow the chain from one letter to the other.",
        always,
    )
