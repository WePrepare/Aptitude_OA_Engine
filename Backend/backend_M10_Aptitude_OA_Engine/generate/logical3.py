"""Logical reasoning, third set: codes, series, truth puzzles, spatial and counting questions. Every `is_correct`
decodes, searches or counts rather than repeating how the answer was made."""

from __future__ import annotations

import datetime as dt
import itertools

from .core import Draft, number, ordinal, template
from .logical import HEADINGS, NAMES
from .logical2 import LETTERS, PLAIN, _shift


def one(stem, answer, wrong, explain, is_correct, show=str):
    return [Draft(stem, answer, wrong, explain, is_correct, show)]


def picks(rng, answer, pool, why):
    others = [p for p in pool if p != answer]
    rng.shuffle(others)
    return [(p, why) for p in others]


def series(rng, shown, answer, wrong, explain, holds):
    return one(f"What comes next in the series {', '.join(map(str, shown))}?", answer, wrong, explain, holds, number)


# ---- codes ------------------------------------------------------------------------------------------------------
def _zigzag(word, step):
    return "".join(_shift(c, step if i % 2 == 0 else -step) for i, c in enumerate(word))


@template("logical.coding.zigzag.v1", "Coding and decoding")
def zigzag(rng):
    step = rng.choice((1, 2, 3, 4))
    shown, asked = rng.sample(PLAIN, 2)
    answer = _zigzag(asked, step)
    return one(
        f"In a certain code, {shown} is written as {_zigzag(shown, step)}. How is {asked} written in that code?",
        answer,
        [
            (_shift(asked, step), "moved every letter the same way"),
            (_zigzag(asked, -step), "started the wrong way"),
            (_shift(asked, -step), "moved every letter back"),
            (_zigzag(asked, step + 1), "moved one place too far"),
        ],
        f"The letters move {step} forward and {step} back in turn.",
        lambda v: _zigzag(v, -step) == asked,
    )


@template("logical.coding.reverse_shift.v1", "Coding and decoding")
def reverse_shift(rng):
    step = rng.choice((1, 2, 3, -1, -2))
    shown, asked = rng.sample(PLAIN, 2)

    def code(word):
        return _shift(word[::-1], step)

    return one(
        f"In a certain code, {shown} is written as {code(shown)}. How is {asked} written in that code?",
        code(asked),
        [
            (_shift(asked, step), "did not reverse the word"),
            (asked[::-1], "reversed without shifting"),
            (_shift(asked[::-1], -step), "shifted the wrong way"),
            (_shift(asked[::-1], step + 1), "shifted too far"),
        ],
        f"The word is reversed and each letter moved {abs(step)} {'forward' if step > 0 else 'back'}.",
        lambda v: _shift(v, -step)[::-1] == asked,
    )


WORDS = ("sky", "is", "blue", "water", "very", "cold", "birds", "fly", "high", "old", "trees", "fall")
CODES = ("ka", "la", "ma", "pa", "ti", "so", "ru", "ne", "vo", "zi", "du", "he")


@template("logical.coding.sentences.v1", "Coding and decoding")
def sentences(rng):
    words = rng.sample(WORDS, 6)
    code = dict(zip(words, rng.sample(CODES, 6), strict=True))
    target, a, b, c, d = words[:5]
    lines = [[target, a, b], [target, c, d], [a, c, words[5]]]

    def say(line):
        shuffled = rng.sample([code[w] for w in line], len(line))
        return f"'{' '.join(rng.sample(line, len(line)))}' is written as '{' '.join(shuffled)}'"

    answer = code[target]

    def only(v):
        return {v} == {code[w] for w in lines[0]} & {code[w] for w in lines[1]}

    return one(
        f"In a code language, {say(lines[0])}, {say(lines[1])} and {say(lines[2])}. What is the code for '{target}'?",
        answer,
        picks(rng, answer, [code[w] for w in words], "matched the word to the wrong code"),
        "It is the only code the first two sentences share.",
        only,
    )


@template("logical.coding.digits.v1", "Coding and decoding")
def digits(rng):
    letters = rng.sample("BCDFGHKLMNPRST", 7)
    code = dict(zip(letters, rng.sample("123456789", 7), strict=True))
    first, second = letters[:4], letters[3:]
    asked = rng.sample(letters, 4)

    def write(group):
        return "".join(code[c] for c in group)

    answer = write(asked)
    swapped = [answer[i] + answer[:i] + answer[i + 1 :] for i in (1, 2, 3)]
    return one(
        f"If {''.join(first)} is coded as {write(first)} and {''.join(second)} is coded as {write(second)}, "
        f"how is {''.join(asked)} coded?",
        answer,
        [(s, "put the digits in the wrong order") for s in (answer[::-1], *swapped)],
        "Each letter always takes the same digit.",
        lambda v: len(v) == 4 and all(code[c] == d for c, d in zip(asked, v, strict=True)),
    )


@template("logical.alphabet.position.v1", "Alphabet tests")
def alphabet_position(rng):
    nth, offset = rng.randrange(5, 22), rng.randrange(2, 9)
    end, side = rng.choice(("left", "right")), rng.choice(("left", "right"))
    base = nth - 1 if end == "left" else 26 - nth
    at = base + (offset if side == "right" else -offset)
    if not 0 <= at < 26:
        return None
    answer = LETTERS[at]
    wrong = [(LETTERS[i % 26], "counted from the wrong place") for i in (at + 1, at - 1, 25 - at, base)]

    def walk(v):
        alphabet = LETTERS if end == "left" else LETTERS[::-1]
        start = LETTERS.index(alphabet[nth - 1])
        for _ in range(offset):
            start += 1 if side == "right" else -1
        return LETTERS[start] == v

    return one(
        f"In the English alphabet, which letter is {ordinal(offset)} to the {side} of the {ordinal(nth)} letter "
        f"from the {end}?",
        answer,
        wrong,
        "Find the starting letter, then count from it.",
        walk,
    )


@template("logical.alphabet.order.v1", "Alphabet tests")
def dictionary_order(rng):
    stem = rng.choice(("pr", "st", "co", "ma", "de", "in", "tr", "pa"))
    pool = {
        "pr": "ain iest ince int ism ize obe oof",
        "st": "ack age air amp and ar ate eam",
        "co": "al at de in ld py rd st",
        "ma": "in jor ke le ny rch rk tch",
        "de": "al ar bt ck ed ep mand sk",
        "in": "ch dex ert k let ner put to",
        "tr": "ace ack ade ail ain ap ay ee",
        "pa": "ce ck ge in ir lm per rt",
    }[stem]
    chosen = rng.sample([stem + tail for tail in pool.split()], 5)
    k = rng.randrange(5)
    answer = sorted(chosen)[k]
    return one(
        f"If the words {', '.join(chosen)} are arranged as in a dictionary, which comes {ordinal(k + 1)}?",
        answer,
        picks(rng, answer, chosen, "compared the letters in the wrong order"),
        f"In order: {', '.join(sorted(chosen))}.",
        lambda v: sum(w < v for w in chosen) == k,
    )


@template("logical.alphabet.rank.v1", "Alphabet tests")
def word_rank(rng):
    letters = sorted(rng.sample("ABCDEGHKLMNORSTU", 4))
    word = "".join(rng.sample(letters, 4))
    ordered = sorted("".join(p) for p in itertools.permutations(letters))
    rank = ordered.index(word) + 1
    return one(
        f"All the arrangements of the letters {', '.join(letters)} are listed in dictionary order. "
        f"At what position does {word} appear?",
        rank,
        [(r, "miscounted the arrangements before it") for r in (rank + 6, rank - 6, rank + 1, rank - 1, 25 - rank)],
        f"Six arrangements start with each letter; count those before {word}.",
        lambda v: sum("".join(p) < word for p in itertools.permutations(letters)) == v - 1,
        number,
    )


# ---- series and patterns ----------------------------------------------------------------------------------------
@template("logical.series.fibonacci.v1", "Number series")
def fibonacci(rng):
    terms = [rng.randrange(1, 15), rng.randrange(1, 25)]
    extra = rng.choice((0, 0, 1, -1, 2))
    for _ in range(5):
        terms.append(terms[-1] + terms[-2] + extra)
    if min(terms) <= 0:
        return None
    shown, answer = terms[:6], terms[6]
    return series(
        rng,
        shown,
        answer,
        [
            (shown[-1] * 2, "doubled the last term"),
            (shown[-1] + (shown[-1] - shown[-2]), "repeated the last gap"),
            (shown[-1] + shown[-2] - extra, "applied the adjustment the wrong way"),
        ],
        "Each term is the sum of the two before"
        + (f", {'plus' if extra > 0 else 'minus'} {abs(extra)}." if extra else "."),
        lambda v: len({c - a - b for a, b, c in zip([*shown, v], [*shown, v][1:], [*shown, v][2:], strict=False)}) == 1,
    )


@template("logical.series.primes.v1", "Number series")
def prime_series(rng):
    primes = [n for n in range(2, 400) if all(n % d for d in range(2, int(n**0.5) + 1))]
    start, add = rng.randrange(0, 60), rng.choice((0, 1, 2, 3, -1, 10))
    terms = [p + add for p in primes[start : start + 6]]
    if terms[0] <= 0:
        return None
    shown, answer = terms[:5], terms[5]
    return series(
        rng,
        shown,
        answer,
        [
            (shown[-1] + (shown[-1] - shown[-2]), "repeated the last gap"),
            (answer + 2, "skipped a prime"),
            (primes[start + 5], "forgot the amount added"),
        ],
        "The terms are consecutive primes" + (f" with {add} added." if add else "."),
        lambda v: [t - add for t in [*shown, v]] == [p for p in primes if p >= shown[0] - add][:6],
    )


@template("logical.series.oblong.v1", "Number series")
def oblong(rng):
    start, gap = rng.randrange(1, 60), rng.choice((1, 2, 3))
    terms = [n * (n + gap) for n in range(start, start + 6)]
    shown, answer = terms[:5], terms[5]
    return series(
        rng,
        shown,
        answer,
        [
            (shown[-1] + (shown[-1] - shown[-2]), "repeated the last gap"),
            ((start + 5) ** 2, "squared the next number"),
            ((start + 6) * (start + 6 + gap), "skipped a term"),
        ],
        f"Each term is a number times the number {gap} above it.",
        lambda v: len({b - a for a, b in itertools.pairwise([d - c for c, d in itertools.pairwise([*shown, v])])}) == 1,
    )


@template("logical.series.wrong_term.v1", "Number series")
def wrong_term(rng):
    first, step = rng.randrange(2, 60), rng.randrange(3, 15)
    ratio = rng.choice((None, 2, 3))
    terms = [first]
    for _ in range(5):
        terms.append(terms[-1] * ratio if ratio else terms[-1] + step)
    at = rng.randrange(1, 5)
    broken = terms[:]
    broken[at] += rng.choice((-2, -1, 1, 2))

    def follows(seq):
        if ratio:
            return all(b == a * ratio for a, b in itertools.pairwise(seq))
        return len({b - a for a, b in itertools.pairwise(seq)}) == 1

    def fixes(v):
        i = broken.index(int(v))
        trial = broken[:]
        trial[i] = terms[i]
        return follows(trial) and not follows(broken) and trial != broken

    return one(
        f"One number is wrong in the series {', '.join(map(str, broken))}. Which is it?",
        broken[at],
        [(t, "broke the pattern at the wrong place") for i, t in enumerate(broken) if i != at],
        f"The series should be {', '.join(map(str, terms))}.",
        fixes,
        number,
    )


@template("logical.series.missing.v1", "Number series")
def missing(rng):
    first, step, grow = rng.randrange(2, 60), rng.randrange(2, 12), rng.randrange(1, 8)
    terms = [first]
    for i in range(5):
        terms.append(terms[-1] + step + grow * i)
    at = rng.randrange(1, 5)
    shown = [("?" if i == at else str(t)) for i, t in enumerate(terms)]

    def holds(v):
        seq = [v if i == at else t for i, t in enumerate(terms)]
        gaps = [b - a for a, b in itertools.pairwise(seq)]
        return len({b - a for a, b in itertools.pairwise(gaps)}) == 1

    return one(
        f"Which number should replace the question mark: {', '.join(shown)}?",
        terms[at],
        [
            ((terms[at - 1] + terms[at + 1]) // 2 if grow else terms[at] + 1, "took the middle of its neighbours"),
            (terms[at] + grow, "grew the gap twice"),
            (terms[at - 1] + step, "kept the first gap"),
        ],
        f"The gaps grow by {grow} each time.",
        holds,
        number,
    )


@template("logical.matrix.rows.v1", "Pattern completion")
def matrix(rng):
    rule = rng.choice(("sum", "product", "difference"))
    op = {"sum": lambda a, b: a + b, "product": lambda a, b: a * b, "difference": lambda a, b: a * 2 - b}[rule]
    rows = [(rng.randrange(3, 20), rng.randrange(2, 12)) for _ in range(3)]
    table = [(a, b, op(a, b)) for a, b in rows]
    if min(r[2] for r in table) <= 0:
        return None
    a, b, answer = table[2]
    shown = "; ".join(f"row {i + 1}: {', '.join(map(str, r if i < 2 else (a, b, '?')))}" for i, r in enumerate(table))
    fits = [
        f
        for f in (lambda x, y: x + y, lambda x, y: x * y, lambda x, y: 2 * x - y)
        if all(f(x, y) == z for x, y, z in table[:2])
    ]
    if len(fits) != 1:
        return None
    return one(
        f"The same rule works along every row. What replaces the question mark? {shown}.",
        answer,
        [
            (a + b if rule != "sum" else a * b, "used a different rule"),
            (a * b if rule == "difference" else abs(a - b), "used a different rule"),
            (answer + b, "applied the second number twice"),
        ],
        {
            "sum": "The third number is the sum of the first two.",
            "product": "The third number is the product of the first two.",
            "difference": "The third number is twice the first, less the second.",
        }[rule],
        lambda v: v == fits[0](a, b),
        number,
    )


@template("logical.odd.squares.v1", "Odd one out")
def odd_square(rng):
    kind = rng.choice(("square", "cube"))
    power = 2 if kind == "square" else 3
    top = 30 if power == 2 else 12
    good = [n**power for n in rng.sample(range(3, top), 3)]
    odd = rng.choice(good) + rng.choice((-2, -1, 1, 2))

    def is_power(n):
        return any(k**power == n for k in range(1, n + 1) if k**power <= n)

    shown = sorted([odd, *good])
    if len(set(shown)) < 4 or is_power(odd):
        return None
    return one(
        f"Which one does not belong with the others: {', '.join(map(str, shown))}?",
        str(odd),
        [(str(n), "missed that it is a " + kind) for n in good],
        f"{odd} is the only one that is not a {kind}.",
        lambda v: not is_power(int(v)) and all(is_power(n) for n in shown if n != int(v)),
    )


@template("logical.analogy.letters.v1", "Analogies")
def letter_analogy(rng):
    a, b = rng.sample(range(26), 2)
    s1, s2 = rng.choice((1, 2, 3, 4, 5)), rng.choice((-3, -2, -1, 1, 2, 3))

    def turn(i):
        pair = LETTERS[i % 26] + LETTERS[(i + 3) % 26]
        return pair, _shift(pair[0], s1) + _shift(pair[1], s2)

    given, made = turn(a)
    asked, answer = turn(b)
    return one(
        f"{given} is to {made} as {asked} is to what?",
        answer,
        [
            (answer[::-1], "swapped the letters"),
            (_shift(asked, s1), "moved both letters the same way"),
            (_shift(asked[0], s2) + _shift(asked[1], s1), "swapped the two moves"),
            (_shift(answer, 1), "moved too far"),
        ],
        f"The first letter moves {s1} and the second {s2}.",
        lambda v: _shift(v[0], -s1) + _shift(v[1], -s2) == asked,
    )


# ---- truth and deduction ----------------------------------------------------------------------------------------
def _same(j, k):
    return lambda world: world[j] == world[k]


def _is(j, truthful):
    return lambda world: world[j] == truthful


@template("logical.truth.liars.v1", "Truth and lies")
def liars(rng):
    people = sorted(rng.sample(NAMES, 3))
    worlds = list(itertools.product((True, False), repeat=3))
    claims = []
    for i, name in enumerate(people):
        j = rng.choice([x for x in range(3) if x != i])
        kind = rng.choice(("liar", "truthful", "same"))
        if kind == "same":
            k = 3 - i - j
            text = f"{name} says: '{people[j]} and {people[k]} are of the same kind.'"
            claim = _same(j, k)
        else:
            text = f"{name} says: '{people[j]} {'always lies' if kind == 'liar' else 'always tells the truth'}.'"
            claim = _is(j, kind == "truthful")
        claims.append((i, claim, text))

    def possible(w):
        return all(c(w) == w[i] for i, c, _ in claims)

    solutions = [w for w in worlds if possible(w)]
    if len(solutions) != 1:
        return None

    def label(w):
        told = [people[i] for i in range(3) if w[i]]
        if not told:
            return "none of them"
        return "all three" if len(told) == 3 else " and ".join(told) + " only"

    answer = label(solutions[0])
    return one(
        f"Each of three people either always tells the truth or always lies. {' '.join(t for _, _, t in claims)} "
        "Who tells the truth?",
        answer,
        picks(rng, answer, [label(w) for w in worlds], "left a statement unchecked"),
        "Only one set of truth-tellers makes every statement consistent.",
        lambda v: [label(w) for w in worlds if possible(w)] == [v],
    )


@template("logical.truth.one_true.v1", "Truth and lies")
def one_true(rng):
    people = sorted(rng.sample(NAMES, 4))
    claims = []
    for name in people:
        other = rng.choice([p for p in people if p != name])
        kind = rng.choice(("did", "didnt", "me_not"))
        if kind == "did":
            claims.append((lambda c, o=other: c == o, f"{name}: '{other} did it.'"))
        elif kind == "didnt":
            claims.append((lambda c, o=other: c != o, f"{name}: '{other} did not do it.'"))
        else:
            claims.append((lambda c, n=name: c != n, f"{name}: 'I did not do it.'"))
    wanted = rng.choice((1, 3))
    culprits = [c for c in people if sum(f(c) for f, _ in claims) == wanted]
    if len(culprits) != 1:
        return None
    answer = culprits[0]
    count = "one" if wanted == 1 else "three"
    return one(
        f"One of four friends broke a window. {' '.join(t for _, t in claims)} Exactly {count} of these "
        f"statements {'is' if wanted == 1 else 'are'} true. Who broke it?",
        answer,
        picks(rng, answer, people, "did not count the true statements for each suspect"),
        "Test each suspect and count how many statements would then be true.",
        lambda v: [c for c in people if [f(c) for f, _ in claims].count(True) == wanted] == [v],
    )


@template("logical.deduction.overlap.v1", "Set reasoning")
def overlap(rng):
    total = rng.randrange(8, 40) * 5
    a, b = rng.randrange(total // 2 + 1, total - 2), rng.randrange(total // 2 + 1, total - 2)
    kind = rng.choice(("smallest", "largest"))
    answer = a + b - total if kind == "smallest" else min(a, b)
    first, second = rng.choice((("a bicycle", "a laptop"), ("English", "Hindi"), ("a library card", "a bus pass")))

    def check(v):
        possible = [len(set(range(a)) & {(start + i) % total for i in range(b)}) for start in range(total)]
        return v == (min(possible) if kind == "smallest" else max(possible))

    return one(
        f"In a group of {total} people, {a} have {first} and {b} have {second}. "
        f"What is the {kind} possible number who have both?",
        answer,
        [
            (min(a, b) if kind == "smallest" else a + b - total, "gave the other extreme"),
            (abs(a - b), "subtracted the two"),
            (total - max(a, b), "counted those without one of them"),
        ],
        "Overlap them as little, or as much, as the group allows.",
        check,
        number,
    )


@template("logical.deduction.coded_inequality.v1", "Inequalities")
def coded_inequality(rng):
    names = rng.sample("PQRSTUV", 3)
    symbols = dict(zip(rng.sample("@#$%&", 3), (">", "<", "="), strict=True))
    signs = [rng.choice(list(symbols)) for _ in range(2)]
    ops = {">": lambda x, y: x > y, "<": lambda x, y: x < y, "=": lambda x, y: x == y}
    worlds = [dict(zip(names, v, strict=True)) for v in itertools.product(range(3), repeat=3)]
    worlds = [
        w for w in worlds if all(ops[symbols[s]](w[a], w[b]) for s, a, b in zip(signs, names, names[1:], strict=False))
    ]
    x, z = names[0], names[2]
    truths = [o for o in ops if all(ops[o](w[x], w[z]) for w in worlds)]
    words = {">": f"{x} is greater than {z}", "<": f"{x} is smaller than {z}", "=": f"{x} equals {z}"}
    answer = words[truths[0]] if truths else "the relation cannot be decided"
    legend = ", ".join(
        f"'A {s} B' means A is {({'>': 'greater than', '<': 'smaller than', '=': 'equal to'})[o]} B"
        for s, o in symbols.items()
    )
    facts = " and ".join(f"{a} {s} {b}" for s, a, b in zip(signs, names, names[1:], strict=False))

    def check(v):
        held = [words[o] for o in ops if all(ops[o](w[x], w[z]) for w in worlds)]
        return v == (held[0] if held else "the relation cannot be decided")

    return one(
        f"Here {legend}. Given {facts}, what follows about {x} and {z}?",
        answer,
        [
            (w, "assumed more than the facts say")
            for w in (*words.values(), "the relation cannot be decided")
            if w != answer
        ],
        "Replace each symbol, then follow the chain.",
        check,
    )


# ---- people, direction, time ------------------------------------------------------------------------------------
PHOTO = {
    "the only son of my grandfather": ("father",),
    "the wife of my father's only son": ("wife",),
    "the daughter of my mother's only daughter": ("daughter",),
    "the only brother of my mother": ("maternal uncle",),
    "the father of my sister's only brother": ("father",),
    "the son of my father's only son": ("son",),
    "the mother of my son's only sister": ("wife",),
    "the only daughter of my father's mother": ("paternal aunt",),
}
KIN = ("father", "wife", "daughter", "son", "maternal uncle", "paternal aunt", "sister", "grandfather")


@template("logical.family.pointing.v1", "Blood relations")
def pointing(rng):
    clue = rng.choice(sorted(PHOTO))
    answer = PHOTO[clue][0]
    man = rng.choice(
        (
            "Ramesh",
            "Suresh",
            "Imran",
            "Daniel",
            "Karthik",
            "Vikram",
            "Anil",
            "Joseph",
            "Farhan",
            "Mohan",
            "Nikhil",
            "Rahul",
        )
    )
    return one(
        f"{man} is a married man with children. Pointing to a photograph, he says, 'This person is {clue}.' "
        f"Who is that person to {man}?",
        answer,
        picks(rng, answer, KIN, "traced one link wrongly"),
        f"Work outward from '{clue.split(' of ')[-1]}'.",
        lambda v: v == PHOTO[clue][0],
    )


@template("logical.family.siblings.v1", "Blood relations")
def siblings(rng):
    boys, girls = rng.randrange(2, 9), rng.randrange(2, 9)
    child = rng.choice(("Each daughter", "Each son"))
    if child == "Each daughter":
        first, second = girls - 1, boys
    else:
        first, second = girls, boys - 1
    total = boys + girls

    def check(v):
        fits = [
            (b, g)
            for b in range(1, 20)
            for g in range(1, 20)
            if ((g - 1, b) if child == "Each daughter" else (g, b - 1)) == (first, second)
        ]
        return fits == [(v - fits[0][1], fits[0][1])] if len(fits) == 1 else False

    return one(
        f"{child} in a family has {first} sister{'s' if first != 1 else ''} and {second} "
        f"brother{'s' if second != 1 else ''}. How many children are there in the family?",
        total,
        [
            (total - 1, "left out the child being described"),
            (total + 1, "counted that child twice"),
            (first * 2 + second, "doubled the sisters"),
        ],
        "Add the child described to the brothers and sisters.",
        check,
        number,
    )


@template("logical.direction.shadow.v1", "Direction sense")
def shadow(rng):
    time = rng.choice(("just after sunrise", "just before sunset"))
    side = rng.choice(("straight ahead", "straight behind", "to the left", "to the right"))
    shadow_way = 3 if time == "just after sunrise" else 1  # west in the morning, east in the evening
    offset = {"straight ahead": 0, "to the right": 1, "straight behind": 2, "to the left": 3}[side]
    facing = (shadow_way - offset) % 4
    answer = HEADINGS[facing]
    person = rng.choice(("Asha", "Ravi", "Meera", "John", "Sana", "Kiran", "Dev", "Nina", "Omar", "Priya", "Tara"))
    return one(
        f"One day {time}, {person} notices that the shadow cast by {person} falls {side}. "
        f"Which way is {person} facing?",
        answer,
        picks(rng, answer, HEADINGS, "put the sun on the wrong side"),
        f"The shadow points {HEADINGS[shadow_way]} then.",
        lambda v: HEADINGS[(HEADINGS.index(v) + offset) % 4] == ("west" if time == "just after sunrise" else "east"),
    )


@template("logical.clock.gaining.v1", "Clocks")
def gaining(rng):
    gain, hours_passed = rng.choice((2, 3, 4, 5, 6, 10, 12)), rng.randrange(3, 24)
    start = rng.randrange(1, 12)
    verb = rng.choice(("gains", "loses"))
    shift = gain * hours_passed * (1 if verb == "gains" else -1)

    def clock(total):
        total %= 720
        return f"{total // 60 or 12}:{total % 60:02d}"

    true = start * 60 + hours_passed * 60
    answer = clock(true + shift)
    return one(
        f"A watch {verb} {gain} minutes every hour. It is set right at {start}:00. What does it show when the "
        f"correct time is {hours_passed} hours later?",
        answer,
        [
            (clock(true), "ignored the error"),
            (clock(true - shift), "applied the error the wrong way"),
            (clock(true + shift // 2), "applied half the error"),
            (clock(true + shift + gain), "counted one hour more"),
        ],
        f"The error after {hours_passed} hours is {abs(shift)} minutes.",
        lambda v: v == clock(start * 60 + sum(60 + (gain if verb == "gains" else -gain) for _ in range(hours_passed))),
    )


@template("logical.calendar.same_year.v1", "Calendars")
def same_calendar(rng):
    year = rng.randrange(1950, 2300)

    def calendar(y):
        return (dt.date(y, 1, 1).weekday(), y % 4 == 0 and (y % 100 != 0 or y % 400 == 0))

    answer = next(y for y in range(year + 1, year + 60) if calendar(y) == calendar(year))
    others = [
        y
        for y in (answer + 1, answer - 1, year + 7, year + 11, year + 28, year + 6, year + 5)
        if y != answer and calendar(y) != calendar(year)
    ]
    return one(
        f"Which is the first year after {year} to have the same calendar as {year}?",
        answer,
        [(y, "did not match both the first day and the leap year") for y in dict.fromkeys(others)],
        "The years must start on the same weekday and both be leap years or both not.",
        lambda v: (
            calendar(int(v)) == calendar(year) and all(calendar(y) != calendar(year) for y in range(year + 1, int(v)))
        ),
        number,
    )


# ---- cubes, figures, machines -----------------------------------------------------------------------------------
def _rotations():
    """Every orientation of a die as a tuple (top, bottom, north, south, east, west) of face indices."""
    start = (0, 1, 2, 3, 4, 5)

    def tip(d):
        t, b, n, s, e, w = d
        return (s, n, t, b, e, w)

    def spin(d):
        t, b, n, s, e, w = d
        return (t, b, w, e, n, s)

    seen, todo = {start}, [start]
    while todo:
        d = todo.pop()
        for move in (tip, spin):
            nxt = move(d)
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return sorted(seen)


ROTATIONS = _rotations()


@template("logical.cube.dice.v1", "Cubes")
def dice(rng):
    faces = rng.sample(range(1, 7), 6)  # faces[i]: the number on face i; faces 0-1, 2-3, 4-5 are opposite
    views = []
    for r in rng.sample(ROTATIONS, 2):
        views.append(tuple(faces[r[i]] for i in (0, 3, 4)))  # top, front, right
    asked = rng.choice(views[0])

    def fits(assign):
        shown = {tuple(assign[r[i]] for i in (0, 3, 4)) for r in ROTATIONS}
        return all(v in shown for v in views)

    possible = {a[[1, 0, 3, 2, 5, 4][a.index(asked)]] for a in itertools.permutations(range(1, 7)) if fits(a)}
    if len(possible) != 1:
        return None
    answer = possible.pop()
    seen = "; ".join(f"top {t}, front {f}, right {r}" for t, f, r in views)
    return one(
        f"Two views of the same die, numbered 1 to 6, show: {seen}. Which number is opposite {asked}?",
        answer,
        [(n, "picked a face that can be next to it") for n in range(1, 7) if n not in (answer, asked)],
        "Faces seen together are neighbours, never opposites.",
        lambda v: v == faces[[1, 0, 3, 2, 5, 4][faces.index(asked)]],
        number,
    )


@template("logical.grid.triangles.v1", "Counting figures")
def triangles(rng):
    lines, cuts = rng.randrange(2, 20), rng.randrange(0, 9)

    def count(v):
        # A triangle is the apex, two of the rays, and one of the levels.
        rays = range(lines + 2)
        return v == sum(1 for _ in itertools.combinations(rays, 2) for _ in range(cuts + 1))

    answer = (lines + 2) * (lines + 1) // 2 * (cuts + 1)
    extra = f" and {cuts} line{'s' if cuts != 1 else ''} parallel to the base" if cuts else ""
    return one(
        f"A triangle has {lines} lines drawn from its top corner to its base{extra}. "
        "How many triangles are there in the figure?",
        answer,
        [
            ((lines + 1) * (cuts + 1), "counted only the smallest pieces across"),
            ((lines + 2) * (lines + 1) // 2 if cuts else answer + lines, "ignored the parallel lines"),
            (answer + cuts + 1, "counted one pair of sides twice"),
        ],
        "Pick any two of the slanting sides and any one level.",
        count,
        number,
    )


@template("logical.machine.steps.v1", "Input and output")
def machine(rng):
    values = rng.sample(range(11, 99), 6)
    steps = rng.randrange(2, 4)

    def run(row, n):
        row = row[:]
        for i in range(n):
            smallest = min(row[i:])
            row.remove(smallest)
            row.insert(i, smallest)
        return row

    result = run(values, steps)
    if result == run(values, steps - 1) or result == run(values, steps + 1):
        return None
    answer = " ".join(map(str, result))
    return one(
        f"A machine arranges numbers one step at a time: each step moves the smallest number not yet placed to "
        f"the next place from the left, and the others keep their order. For the input "
        f"{' '.join(map(str, values))}, what is the output after step {steps}?",
        answer,
        [
            (" ".join(map(str, run(values, steps - 1))), "stopped a step early"),
            (" ".join(map(str, run(values, steps + 1))), "did one step too many"),
            (" ".join(map(str, sorted(values))), "sorted the whole row"),
            (" ".join(map(str, result[::-1])), "wrote it from the right"),
        ],
        f"After {steps} steps the {steps} smallest numbers lead, in order.",
        lambda v: (
            [int(x) for x in v.split()]
            == sorted(values)[:steps] + [x for x in values if x not in sorted(values)[:steps]]
        ),
    )


@template("logical.ranking.swap.v1", "Ranking")
def swap(rng):
    a_left, b_right = rng.randrange(3, 25), rng.randrange(3, 25)
    a_new = rng.randrange(a_left + 2, a_left + 25)
    total = a_new + b_right - 1
    b_left = total - b_right + 1
    if b_left == a_left:
        return None
    a, b = rng.sample(("Anu", "Bala", "Chen", "Dia", "Eli", "Fay", "Gopi", "Hari"), 2)

    def check(v):
        # After the swap, A stands where B stood.
        return v - b_right + 1 == a_new

    return one(
        f"In a row, {a} is {ordinal(a_left)} from the left and {b} is {ordinal(b_right)} from the right. When they "
        f"swap places, {a} becomes {ordinal(a_new)} from the left. How many people are in the row?",
        total,
        [
            (a_left + b_right - 1, "used the positions before the swap"),
            (total + 1, f"counted {a} twice"),
            (a_new + b_right, "forgot that one person is counted from both ends"),
        ],
        f"{a}'s new place is {b}'s old one.",
        check,
        number,
    )


@template("logical.sufficiency.number.v1", "Data sufficiency")
def sufficiency(rng):
    n = rng.randrange(11, 40)
    divisor = rng.choice((3, 4, 5, 6, 7))
    bound = rng.randrange(n - 8, n + 1)
    options = {
        "even": (n % 2 == 0, lambda x: x % 2 == (n % 2), f"x is {'even' if n % 2 == 0 else 'odd'}."),
        "divisible": (
            True,
            lambda x: x % divisor == n % divisor,
            f"x leaves remainder {n % divisor} on dividing by {divisor}.",
        ),
        "range": (True, lambda x: bound <= x <= bound + 9, f"x is from {bound} to {bound + 9}."),
        "square": (True, lambda x: (x > n - 4) and (x < n + 4), f"x differs from {n} by less than 4."),
        "digits": (
            True,
            lambda x: sum(map(int, str(x))) == sum(map(int, str(n))),
            f"The digits of x add to {sum(map(int, str(n)))}.",
        ),
    }
    first, second = rng.sample(sorted(options), 2)
    rule1, rule2 = options[first][1], options[second][1]

    def answers(r1, r2):
        pool = range(10, 100)
        one_ = sum(r1(x) for x in pool) == 1
        two_ = sum(r2(x) for x in pool) == 1
        both = sum(r1(x) and r2(x) for x in pool) == 1
        if one_ and two_:
            return "Either statement alone is enough"
        if one_:
            return "Statement 1 alone is enough, statement 2 is not"
        if two_:
            return "Statement 2 alone is enough, statement 1 is not"
        return "Both together are needed" if both else "Even both together are not enough"

    answer = answers(rule1, rule2)
    every = (
        "Either statement alone is enough",
        "Statement 1 alone is enough, statement 2 is not",
        "Statement 2 alone is enough, statement 1 is not",
        "Both together are needed",
        "Even both together are not enough",
    )
    return one(
        f"x is a two-digit number. What is x? Statement 1: {options[first][2]} Statement 2: {options[second][2]}",
        answer,
        picks(rng, answer, every, "did not check how many numbers each statement leaves"),
        "List the two-digit numbers each statement allows.",
        lambda v: v == answers(rule1, rule2),
    )


@template("logical.puzzle.ages.v1", "Matching puzzles")
def age_order(rng):
    people = sorted(rng.sample(NAMES, 4))
    ages = rng.sample(range(18, 41), 4)
    truth = dict(zip(people, ages, strict=True))
    space = [dict(zip(people, order, strict=True)) for order in itertools.permutations(ages)]
    candidates = []
    for a, b in itertools.permutations(people, 2):
        if truth[a] > truth[b]:
            candidates.append((lambda w, a=a, b=b: w[a] > w[b], f"{a} is older than {b}."))
            d = truth[a] - truth[b]
            candidates.append(
                (lambda w, a=a, b=b, d=d: w[a] - w[b] == d, f"{a} is {d} year{'s' if d > 1 else ''} older than {b}.")
            )
    for a in people:
        if truth[a] % 2 == 0:
            candidates.append((lambda w, a=a: w[a] % 2 == 0, f"{a}'s age is an even number."))
    rng.shuffle(candidates)
    clues, left = [], space
    for rule, text in candidates:
        now = [w for w in left if rule(w)]
        if 0 < len(now) < len(left):
            clues.append((rule, text))
            left = now
        if len(left) == 1:
            break
    if len(left) != 1 or len(clues) > 5:
        return None
    who = rng.choice(people)
    answer = truth[who]
    return one(
        f"{', '.join(people)} are aged {', '.join(map(str, sorted(ages)))} in some order. "
        f"{' '.join(t for _, t in clues)} How old is {who}?",
        answer,
        [(a, "gave another person's age") for a in ages if a != answer],
        "Only one way of giving out the ages fits every clue.",
        lambda v: all(w[who] == v for w in space if all(r(w) for r, _ in clues)),
        number,
    )
