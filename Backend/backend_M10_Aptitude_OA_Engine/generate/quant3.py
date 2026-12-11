"""Quantitative templates, third set. As elsewhere, `is_correct` works forward from the value or counts every case."""

from __future__ import annotations

import itertools
import math
from fractions import Fraction as F

from .core import Draft, counted, fraction, number, template, with_unit

rupees = with_unit("", before="Rs ")
percent = with_unit("%")
metres = with_unit(" m")
kmph = with_unit(" km/h")
days, hours, years = counted("days"), counted("hours"), counted("years")
minutes, seconds, litres = counted("minutes"), counted("seconds"), counted("litres")


def one(stem, answer, wrong, explain, is_correct, show=number):
    value = answer if isinstance(answer, str) else F(answer)
    wrong = [(v if isinstance(v, str) else F(v), why) for v, why in wrong]
    return [Draft(stem, value, wrong, explain, is_correct, show)]


def chances(stem, answer, others, explain, is_correct):
    """A probability question: four different fractions, so the near misses are spelled out."""
    near = [answer + F(d, answer.denominator) for d in (1, -1, 2, -2)]
    wrong = [*others, *[(v, "miscounted the cases") for v in near if 0 < v < 1]]
    return [Draft(stem, answer, wrong, explain, is_correct, fraction)]


# ---- averages ---------------------------------------------------------------------------------------------------
@template("quant.average.multiples.v1", "Averages")
def multiples(rng):
    k, n = rng.randrange(3, 30), rng.randrange(5, 40)
    mean = F(k * (n + 1), 2)
    return one(
        f"What is the average of the first {n} multiples of {k}?",
        mean,
        [
            (F(k * n, 2), "averaged zero with the last multiple"),
            (k * (n + 1), "forgot to halve"),
            (F(n + 1, 2), f"forgot to multiply by {k}"),
        ],
        f"The multiples run evenly from {k} to {k * n}, so the average is midway.",
        lambda v: v * n == sum(range(k, k * n + 1, k)),
    )


@template("quant.average.needed.v1", "Averages")
def needed(rng):
    n, avg, target = rng.randrange(3, 8), rng.randrange(55, 85), rng.randrange(60, 90)
    need = target * (n + 1) - avg * n
    if not 0 < need <= 100 or target == avg:
        return None
    return one(
        f"A student averages {avg} marks in {n} tests. What must the student score in the next test (out of 100) "
        f"to average {target} over all {n + 1}?",
        need,
        [
            (target, "scored only the target"),
            (2 * target - avg, "treated the past as a single test"),
            (target + (target - avg), "added the gap once"),
        ],
        f"The total must be {target * (n + 1)}; so far it is {avg * n}.",
        lambda v: F(avg * n + v, n + 1) == target,
    )


@template("quant.average.newborn.v1", "Averages")
def newborn(rng):
    members, ago, avg = rng.randrange(2, 10), rng.randrange(2, 13), rng.randrange(14, 46)
    child = (members + 1) * avg - members * (avg + ago)
    if child <= 0 or child >= ago:
        return None
    return one(
        f"The average age of a family of {members} was {avg} years, {ago} years ago. A child has been born since, "
        f"and the average age of the {members + 1} members is still {avg}. How old is the child?",
        child,
        [
            (ago, "gave the number of years passed"),
            (avg - members * ago, "forgot to count the child in the average"),
            (ago - child, "gave the years before the birth"),
        ],
        f"The {members} older members now total {members * (avg + ago)}.",
        lambda v: F(members * (avg + ago) + v, members + 1) == avg,
        years,
    )


@template("quant.average.misread.v1", "Averages")
def misread(rng):
    n, avg = rng.choice((10, 20, 25, 40, 50)), rng.randrange(30, 90)
    right, wrong_read = rng.sample(range(10, 100), 2)
    true = F(avg * n - wrong_read + right, n)
    if number(true) is None:
        return None
    return one(
        f"The average of {n} numbers was found to be {avg}. Later it was seen that {right} had been read as "
        f"{wrong_read}. What is the correct average?",
        true,
        [
            (F(avg * n + wrong_read - right, n), "corrected the wrong way"),
            (avg + right - wrong_read, "did not divide the correction by the count"),
            (avg, "ignored the mistake"),
        ],
        f"The total changes by {right - wrong_read}.",
        lambda v: v * n - right + wrong_read == avg * n,
    )


# ---- percentages ------------------------------------------------------------------------------------------------
@template("quant.percent.chain_spend.v1", "Percentages")
def chain_spend(rng):
    a, b = rng.choice((10, 20, 25, 30, 40)), rng.choice((10, 20, 25, 40, 50))
    salary = rng.randrange(10, 200) * 1000
    left = F(salary * (100 - a) * (100 - b), 10_000)
    return one(
        f"Neha spends {a}% of her salary on rent and then {b}% of what remains on food. She has Rs {number(left)} "
        "left. What is her salary?",
        salary,
        [
            (left * 100 / (100 - a - b), "took both percentages of the whole salary"),
            (left * 100 / (100 - b), "undid only the food"),
            (left * (100 + a + b) / 100, "added the percentages back"),
        ],
        f"What is left is {100 - b}% of {100 - a}% of the salary.",
        lambda v: (v - v * a / 100) * (100 - b) / 100 == left,
        rupees,
    )


@template("quant.percent.combined_pass.v1", "Percentages")
def combined_pass(rng):
    boys, girls = rng.randrange(4, 30) * 20, rng.randrange(4, 30) * 20
    pb, pg = rng.randrange(40, 96, 5), rng.randrange(40, 96, 5)
    overall = F(boys * pb + girls * pg, boys + girls)
    if pb == pg or boys == girls or number(overall) is None:
        return None
    return one(
        f"In an exam, {pb}% of {boys} boys and {pg}% of {girls} girls passed. What percentage of all the "
        "students passed?",
        overall,
        [
            (F(pb + pg, 2), "averaged the two percentages"),
            (F(boys * pg + girls * pb, boys + girls), "swapped the group sizes"),
            (100 - overall, "gave the share who failed"),
        ],
        f"{boys * pb // 100} boys and {girls * pg // 100} girls passed.",
        lambda v: v * (boys + girls) / 100 == F(boys * pb, 100) + F(girls * pg, 100),
        percent,
    )


@template("quant.percent.of_third.v1", "Percentages")
def of_third(rng):
    a, b = rng.sample(range(10, 80, 5), 2)
    share = F(a * 100, b)
    c = rng.randrange(2, 90) * 100
    if number(share) is None:
        return None
    return one(
        f"Two numbers are {a}% and {b}% of a third number, which is {c}. The first is what percentage of the second?",
        share,
        [
            (F(b * 100, a), "divided the wrong way round"),
            (abs(a - b), "subtracted the percentages"),
            (F(a * b, 100), "multiplied the percentages"),
        ],
        f"The numbers are {c * a // 100} and {c * b // 100}.",
        lambda v: F(c * b, 100) * v / 100 == F(c * a, 100),
        percent,
    )


@template("quant.percent.fraction_change.v1", "Percentages")
def fraction_change(rng):
    original = F(rng.randrange(1, 12), rng.randrange(13, 29))
    up, down = rng.choice((20, 25, 40, 50, 60, 100)), rng.choice((10, 20, 25, 50))
    new = original * F(100 + up, 100 - down)
    if not 0 < new < 1:
        return None
    return chances(
        f"If the numerator of a fraction is increased by {up}% and its denominator decreased by {down}%, it "
        f"becomes {fraction(new)}. What was the fraction?",
        original,
        [
            (v, why)
            for v, why in (
                (new * F(100 + up, 100 - down), "applied the changes again"),
                (new * F(100 - up, 100 + down), "reversed each percentage by subtracting it"),
            )
            if 0 < v < 1
        ],
        f"Multiply back by {100 - down}/{100 + up}.",
        lambda v: v * (100 + up) / (100 - down) == new,
    )


# ---- profit and loss --------------------------------------------------------------------------------------------
@template("quant.profit.sold_more.v1", "Profit and loss")
def sold_more(rng):
    loss, gain = rng.choice((4, 5, 8, 10, 12, 15)), rng.choice((5, 6, 8, 10, 15, 20))
    cost = rng.randrange(4, 100) * 100
    extra = F(cost * (loss + gain), 100)
    return one(
        f"A watch is sold at a loss of {loss}%. Had it been sold for Rs {number(extra)} more, there would have "
        f"been a profit of {gain}%. What did it cost?",
        cost,
        [
            (extra * 100 / gain, "used only the profit percentage"),
            (extra * 100 / abs(gain - loss or 1), "subtracted the percentages"),
            (extra * 100 / loss, "used only the loss percentage"),
        ],
        f"Rs {number(extra)} is {loss + gain}% of the cost.",
        lambda v: v * (100 - loss) / 100 + extra == v * (100 + gain) / 100,
        rupees,
    )


@template("quant.profit.marked_price.v1", "Profit and loss")
def marked_price(rng):
    cost, gain, off = rng.randrange(3, 90) * 90, rng.choice((8, 12, 17, 26, 35)), rng.choice((10, 20, 25, 40))
    marked = F(cost * (100 + gain), 100 - off)
    if number(marked) is None:
        return None
    return one(
        f"An article costs Rs {cost}. At what price must it be marked so that after a {off}% discount there is "
        f"still a {gain}% profit?",
        marked,
        [
            (F(cost * (100 + gain + off), 100), "added the two percentages to the cost"),
            (F(cost * (100 + gain), 100), "gave the selling price"),
            (F(cost * (100 + off), 100), "marked up by the discount only"),
        ],
        f"The selling price must be Rs {number(F(cost * (100 + gain), 100))}, which is {100 - off}% of the "
        "marked price.",
        lambda v: v - v * off / 100 == cost + F(cost * gain, 100),
        rupees,
    )


@template("quant.profit.resale.v1", "Profit and loss")
def resale(rng):
    cost = rng.randrange(2, 60) * 500
    a, b = rng.choice((10, 20, 25, 30)), rng.choice((-20, -10, 10, 20, 25))
    final = F(cost * (100 + a) * (100 + b), 10_000)
    word = "profit" if b > 0 else "loss"
    return one(
        f"A buys a scooter for Rs {cost} and sells it to B at a {a}% profit. B sells it to C at a {abs(b)}% "
        f"{word}. What does C pay?",
        final,
        [
            (F(cost * (100 + a + b), 100), "added the two percentages"),
            (F(cost * (100 + a), 100), "gave what B paid"),
            (F(cost * (100 + b), 100), "applied B's change to A's cost"),
        ],
        f"B pays Rs {number(F(cost * (100 + a), 100))}.",
        lambda v: v == (cost + F(cost * a, 100)) * (1 + F(b, 100)),
        rupees,
    )


@template("quant.profit.lots.v1", "Profit and loss")
def lots(rng):
    parts = rng.choice((3, 4, 5, 10))
    first = rng.randrange(1, parts)
    gain, loss = rng.choice((10, 20, 25, 30, 40)), rng.choice((5, 10, 15, 20))
    net = F(first * gain - (parts - first) * loss, parts)
    stock = rng.randrange(2, 80) * 1000
    if net <= 0 or number(net) is None:
        return None
    return one(
        f"A trader buys goods worth Rs {stock}. {first}/{parts} of them are sold at a {gain}% profit and the "
        f"rest at a {loss}% loss. What is the overall profit percentage?",
        net,
        [
            (F(gain - loss, 1) if gain != loss else F(gain, 2), "ignored the sizes of the two lots"),
            (F(first * gain, parts), "left out the loss"),
            (F(first * gain + (parts - first) * loss, parts), "added the loss instead of subtracting"),
        ],
        "Weigh each percentage by the share of goods it applies to.",
        lambda v: (
            F(stock * first, parts) * gain / 100 - F(stock * (parts - first), parts) * loss / 100 == stock * v / 100
        ),
        percent,
    )


# ---- interest ---------------------------------------------------------------------------------------------------
@template("quant.interest.two_amounts.v1", "Simple and compound interest")
def two_amounts(rng):
    rate = rng.choice((4, 5, 8, 10, 12, 15, 20, 25))
    p, n = rng.randrange(2, 60) * 10_000, rng.randrange(2, 4)
    first = F(p) * F(100 + rate, 100) ** n
    second = first * F(100 + rate, 100)
    if number(second) is None or number(first) is None:
        return None
    return one(
        f"A sum at compound interest becomes Rs {number(first)} after {n} years and Rs {number(second)} after "
        f"{n + 1} years. What is the yearly rate?",
        rate,
        [
            ((second - first) * 100 / second, "divided by the later amount"),
            (F(rate, n), "spread one year's rate"),
            (rate * 2, "counted two years' growth"),
        ],
        f"The growth in one year is Rs {number(second - first)} on Rs {number(first)}.",
        lambda v: first + first * v / 100 == second,
        percent,
    )


@template("quant.interest.half_yearly.v1", "Simple and compound interest")
def half_yearly(rng):
    p, rate = rng.randrange(2, 80) * 8000, rng.choice((10, 20, 30, 40))
    half = F(rate, 2)
    amount = F(p) * (1 + half / 100) ** 2

    def forward(v):
        total = F(p)
        for _ in range(2):
            total += total * half / 100
        return v == total

    return one(
        f"What does Rs {p} amount to in one year at {rate}% per year, compounded half-yearly?",
        amount,
        [
            (F(p * (100 + rate), 100), "compounded only once"),
            (F(p) * (1 + F(rate, 100)) ** 2, "used the full yearly rate each half"),
            (amount - p, "gave the interest only"),
        ],
        f"Two periods at {number(half)}% each.",
        forward,
        rupees,
    )


@template("quant.interest.split.v1", "Simple and compound interest")
def split_sum(rng):
    low, high = sorted(rng.sample(range(5, 16), 2))
    a, b = rng.randrange(2, 60) * 500, rng.randrange(2, 60) * 500
    interest = F(a * low + b * high, 100)
    return one(
        f"Rs {a + b} is lent in two parts, one at {low}% and the other at {high}% simple interest. The total "
        f"interest for one year is Rs {number(interest)}. How much was lent at {high}%?",
        b,
        [
            (a, f"gave the part lent at {low}%"),
            (F(a + b, 2), "split the sum equally"),
            (interest * 100 / high, "treated all the interest as from one part"),
        ],
        f"If all were at {low}% the interest would be Rs {number(F((a + b) * low, 100))}.",
        lambda v: (a + b - v) * low + v * high == interest * 100,
        rupees,
    )


# ---- ratio, mixtures, partnership -------------------------------------------------------------------------------
@template("quant.ratio.compound.v1", "Ratios")
def compound_ratio(rng):
    a, b, c, d = (rng.randrange(2, 12) for _ in range(4))
    if math.gcd(a, b) != 1 or math.gcd(c, d) != 1:
        return None

    def show(x, y):
        g = math.gcd(x, y)
        return f"{x // g}:{y // g}"

    answer = show(a * c, b * d)
    return one(
        f"If P:Q = {a}:{b} and Q:R = {c}:{d}, what is P:R?",
        answer,
        [
            (show(a, d), "ignored Q's two different values"),
            (show(a * d, b * c), "divided instead of multiplying"),
            (show(b * d, a * c), "wrote it the other way round"),
            (show(a + c, b + d), "added the terms"),
        ],
        "Multiply the two ratios, so that Q cancels.",
        lambda v: F(*map(int, v.split(":"))) == F(a, b) * F(c, d),
        str,
    )


@template("quant.ratio.add_both.v1", "Ratios")
def add_both(rng):
    p, q = rng.sample(range(3, 40), 2)
    add = rng.randrange(1, 25)
    new = F(p + add, q + add)
    if new.denominator > 20:
        return None
    return one(
        f"What number must be added to both {p} and {q} to make their ratio {new.numerator}:{new.denominator}?",
        add,
        [
            (new.numerator, "gave a term of the new ratio"),
            (abs(q - p), "gave the difference"),
            (add + 1, "a slip in the equation"),
        ],
        f"{p + add} to {q + add} is the required ratio.",
        lambda v: F(p + v) / (q + v) == new,
    )


@template("quant.mixture.replace.v1", "Mixtures")
def replace_milk(rng):
    draw, times = rng.randrange(1, 16), rng.choice((2, 3))
    total = draw * rng.choice((2, 4, 5, 8, 10, 20))
    asked = rng.choice(("milk", "water"))
    left = F(total) * F(total - draw, total) ** times
    if number(left) is None or total < 10:
        return None
    answer, other = (left, total - left) if asked == "milk" else (total - left, left)

    def forward(v):
        milk = F(total)
        for _ in range(times):
            milk -= milk * draw / total
        return v == (milk if asked == "milk" else total - milk)

    return one(
        f"A vessel holds {total} litres of pure milk. {draw} litres are taken out and replaced with water, and "
        f"this is done {times} times in all. How much {asked} is in the vessel at the end?",
        answer,
        [
            (total - times * draw if asked == "milk" else times * draw, "took pure milk out every time"),
            (other, "gave the other liquid"),
            (answer * (total - draw) / total, "repeated once too often"),
        ],
        f"Each time, {total - draw}/{total} of the milk stays.",
        forward,
        litres,
    )


@template("quant.mixture.two_vessels.v1", "Mixtures")
def two_vessels(rng):
    a, b, c, d = (rng.randrange(1, 8) for _ in range(4))
    v1, v2 = rng.randrange(1, 6) * (a + b), rng.randrange(1, 6) * (c + d)
    milk = F(v1 * a, a + b) + F(v2 * c, c + d)
    water = v1 + v2 - milk
    if F(a, b) == F(c, d):
        return None
    mixed = milk / water

    def show(x):
        return f"{x.numerator}:{x.denominator}"

    return one(
        f"{v1} litres of milk and water in the ratio {a}:{b} are mixed with {v2} litres in the ratio {c}:{d}. "
        "What is the ratio of milk to water now?",
        show(mixed),
        [
            (show(F(a + c, b + d)), "added the ratio terms"),
            (show(1 / mixed), "gave water to milk"),
            (show(milk / (v1 + v2)), "gave milk to the whole"),
            (show(mixed + 1), "a slip in the arithmetic"),
        ],
        f"There are {number(milk) or milk} litres of milk in {v1 + v2} litres.",
        lambda v: F(*map(int, v.split(":"))) == milk / (v1 + v2 - milk),
        str,
    )


@template("quant.ratio.working_partner.v1", "Partnership")
def working_partner(rng):
    a, b = rng.randrange(2, 20) * 5000, rng.randrange(2, 20) * 5000
    cut = rng.choice((10, 20, 25))
    g = math.gcd(a, b)
    unit = rng.randrange(1, 40) * 100
    profit = F((a + b) // g * unit * 100, 100 - cut)
    if number(profit) is None or a == b:
        return None
    mine = F(a // g * unit)
    total = profit * cut / 100 + mine
    return one(
        f"A invests Rs {a} and B invests Rs {b}. A manages the business and first takes {cut}% of the profit for "
        f"that; the rest is shared by investment. The profit is Rs {number(profit)}. What does A get in all?",
        total,
        [
            (mine, "forgot the management share"),
            (profit * a / (a + b), "shared the whole profit by money"),
            (profit - total, "gave B's share"),
        ],
        f"A gets {cut}% first, then {a // g} parts of {(a + b) // g} of the rest.",
        lambda v: v - profit * cut / 100 == (profit - profit * cut / 100) * a / (a + b),
        rupees,
    )


# ---- speed and distance -----------------------------------------------------------------------------------------
@template("quant.speed.staggered.v1", "Time, speed and distance")
def staggered(rng):
    s1, s2, head, t = rng.randrange(30, 80, 5), rng.randrange(40, 90, 5), rng.randrange(1, 4), rng.randrange(1, 7)
    far = s1 * head + (s1 + s2) * t
    return one(
        f"Two towns are {far} km apart. A bus leaves the first at {s1} km/h. "
        f"{head} hour{'' if head == 1 else 's'} later another leaves "
        f"the second towards it at {s2} km/h. How long after the second bus starts do they meet?",
        t,
        [
            (F(far, s1 + s2), "gave both buses the same start"),
            (t + head, "counted from the first bus"),
            (F(far - s1 * head, s2), "kept the first bus still after the head start"),
        ],
        f"When the second starts, {far - s1 * head} km remain between them.",
        lambda v: s1 * (head + v) + s2 * v == far,
        hours,
    )


@template("quant.speed.pass_walker.v1", "Time, speed and distance")
def pass_walker(rng):
    length, train, man = rng.randrange(8, 40) * 10, rng.randrange(40, 100), rng.randrange(3, 9)
    way = rng.choice(("the same direction", "the opposite direction"))
    rel = train - man if way == "the same direction" else train + man
    t = F(length * 18, rel * 5)
    if number(t) is None:
        return None
    other = train + man if rel == train - man else train - man
    return one(
        f"A train {length} m long running at {train} km/h passes a person walking at {man} km/h in {way}. "
        "How long does it take?",
        t,
        [
            (F(length * 18, other * 5), "combined the speeds the wrong way"),
            (F(length * 18, train * 5), "ignored the person's speed"),
            (F(length, rel), "did not convert km/h to m/s"),
        ],
        f"The relative speed is {rel} km/h.",
        lambda v: F(rel * 1000, 3600) * v == length,
        seconds,
    )


@template("quant.speed.stoppages.v1", "Time, speed and distance")
def stoppages(rng):
    moving, stop = rng.choice((40, 45, 48, 54, 60, 72, 75, 80, 90)), rng.randrange(4, 25)
    with_stops = F(moving * (60 - stop), 60)
    if number(with_stops) is None:
        return None
    return one(
        f"Without stops a bus averages {moving} km/h; with stops it averages {number(with_stops)} km/h. "
        "For how many minutes does it stop each hour?",
        stop,
        [
            (moving - with_stops, "gave the speed lost"),
            (60 - stop, "gave the time it moves"),
            ((moving - with_stops) * 60 / with_stops, "divided by the slower speed"),
        ],
        f"It loses {number(moving - with_stops)} km each hour, which takes this long at {moving} km/h.",
        lambda v: moving * (60 - v) / 60 == with_stops,
        minutes,
    )


@template("quant.speed.slower.v1", "Time, speed and distance")
def slower(rng):
    a, b = rng.choice(((2, 3), (3, 4), (4, 5), (5, 6), (3, 5), (4, 7), (5, 7), (7, 8)))
    usual = rng.randrange(2, 40) * a
    late = F(usual * b, a) - usual
    if number(late) is None:
        return None
    return one(
        f"Walking at {a}/{b} of the usual speed, a clerk reaches the office {number(late)} minutes late. "
        "What is the usual time taken?",
        usual,
        [
            (late * a / b, "scaled the delay down"),
            (usual + late, "gave the slower time"),
            (late * b / a, "scaled the delay up"),
        ],
        f"The slower walk takes {b}/{a} of the usual time.",
        lambda v: v * b / a - v == late,
        minutes,
    )


@template("quant.speed.circular.v1", "Races")
def circular(rng):
    track = rng.choice((200, 300, 400, 600, 800, 1200))
    s1, s2 = rng.sample((2, 3, 4, 5, 6, 8, 10), 2)
    way = rng.choice(("the same direction", "opposite directions"))
    rel = abs(s1 - s2) if way == "the same direction" else s1 + s2
    t = F(track, rel)
    if number(t) is None:
        return None
    other = s1 + s2 if way == "the same direction" else abs(s1 - s2)
    return one(
        f"Two runners start together on a {track} m circular track at {s1} m/s and {s2} m/s, running in {way}. "
        "After how long do they first meet again?",
        t,
        [
            (F(track, other), "combined the speeds the wrong way"),
            (F(track, max(s1, s2)), "timed one lap only"),
            (F(2 * track, rel), "waited for two laps of gap"),
        ],
        f"They must make up one lap at {rel} m/s.",
        lambda v: v == min(F(k * track, rel) for k in range(1, 4)),
        seconds,
    )


# ---- work and pipes ---------------------------------------------------------------------------------------------
@template("quant.work.pairs.v1", "Time and work")
def pairs(rng):
    x, y, z = (rng.choice((12, 15, 18, 20, 24, 30, 36, 40, 45, 60)) for _ in range(3))
    rate = (F(1, x) + F(1, y) + F(1, z)) / 2
    if len({x, y, z}) < 3 or number(1 / rate) is None or not all(rate > F(1, k) for k in (x, y, z)):
        return None
    return one(
        f"A and B can do a job in {x} days, B and C in {y} days, and C and A in {z} days. "
        "How long do all three take together?",
        1 / rate,
        [
            (1 / (rate * 2), "counted everyone twice"),
            (F(x + y + z, 3), "averaged the times"),
            (F(x + y + z, 6), "halved the average"),
        ],
        "Adding the three rates counts each person twice.",
        lambda v: v / x + v / y + v / z == 2,
        days,
    )


@template("quant.work.alternate.v1", "Time and work")
def alternate(rng):
    a, b = rng.sample((3, 4, 5, 6, 8, 9, 10, 12, 15, 16, 18, 20, 24, 25, 30, 36, 40, 45, 48, 60), 2)
    done, day = F(0), 0
    while done < 1:
        done += F(1, a if day % 2 == 0 else b)
        day += 1
    last = a if (day - 1) % 2 == 0 else b
    total = F(day) - (done - 1) * last
    if number(total) is None:
        return None

    def check(v):
        whole = math.ceil(v) - 1
        worked = sum((F(1, a if d % 2 == 0 else b) for d in range(whole)), F(0))
        return worked + (v - whole) / (a if whole % 2 == 0 else b) == 1

    return one(
        f"A can do a job in {a} days and B in {b} days. They work on alternate days, A starting. "
        "In how many days is the job finished?",
        total,
        [
            (F(a * b, a + b), "had them work together"),
            (F(day), "counted the whole last day"),
            (2 * F(a * b, a + b) + 1, "added a day to be safe"),
        ],
        "Add one day's work at a time until the job is done.",
        check,
        days,
    )


@template("quant.work.men_children.v1", "Time and work")
def men_children(rng):
    k = rng.choice((2, 3))  # one adult does the work of k children
    adults, children = rng.randrange(2, 12), rng.randrange(2, 20)
    t = rng.randrange(4, 30)
    units = (adults * k + children) * t
    a2, c2 = rng.randrange(2, 15), rng.randrange(2, 20)
    need = F(units, a2 * k + c2)
    if number(need) is None:
        return None
    return one(
        f"One adult does as much work as {k} children. {adults} adults and {children} children finish a job in "
        f"{t} days. How long will {a2} adults and {c2} children take?",
        need,
        [
            (F((adults + children) * t, a2 + c2), "counted children as adults"),
            (F((adults + children * k) * t, a2 + c2 * k), "made a child worth more than an adult"),
            (F(t * adults, a2), "ignored the children"),
        ],
        f"The job is {units} child-days.",
        lambda v: (a2 * k + c2) * v == units,
        days,
    )


@template("quant.work.leak_delay.v1", "Pipes and cisterns")
def leak_delay(rng):
    fill, extra = rng.randrange(3, 25), rng.randrange(1, 12)
    leak = F(fill * (fill + extra), extra)
    if number(leak) is None:
        return None
    return one(
        f"A pipe fills a tank in {fill} hours. Because of a leak it takes {extra} hours longer. "
        "How long would the leak alone take to empty the full tank?",
        leak,
        [
            (fill + extra, "gave the time to fill with the leak"),
            (F(fill * (fill + extra), 2 * fill + extra), "added the two rates"),
            (extra, "gave the delay"),
        ],
        f"The leak undoes 1/{fill} - 1/{fill + extra} of the tank each hour.",
        lambda v: F(fill + extra, fill) - F(fill + extra) / v == 1,
        hours,
    )


# ---- mensuration ------------------------------------------------------------------------------------------------
@template("quant.area.wire.v1", "Mensuration")
def wire(rng):
    r = rng.randrange(1, 90) * 7
    side = F(2 * 22 * r, 7 * 4)
    shape = rng.choice(("square", "rectangle whose length is twice its width"))
    if shape == "square":
        area = side * side
        check_side = side
    else:
        width = F(2 * 22 * r, 7 * 6)
        area = 2 * width * width
        check_side = None
    if number(area) is None:
        return None
    around = F(2 * 22 * r, 7)

    def check(v):
        if check_side is not None:
            return v == (around / 4) ** 2
        return v == (around / 6) * (around / 3)

    return one(
        f"A wire bent into a circle of radius {r} cm is straightened and bent into a {shape}. "
        "What area does it now enclose? Take pi as 22/7.",
        area,
        [
            (F(22 * r * r, 7), "kept the area of the circle"),
            (around, "gave the length of the wire"),
            (area * 4, "used half the wire for each side"),
        ],
        f"The wire is {number(around)} cm long.",
        check,
        with_unit(" sq cm"),
    )


TRIPLES = ((3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41))


@template("quant.area.triangle.v1", "Mensuration")
def triangle(rng):
    a, b, c = rng.choice(TRIPLES)
    k = rng.randrange(1, 30)
    a, b, c = a * k, b * k, c * k
    area = F(a * b, 2)

    def heron(v):
        s = F(a + b + c, 2)
        return v * v == s * (s - a) * (s - b) * (s - c)

    return one(
        f"What is the area of a triangle with sides {a} cm, {b} cm and {c} cm?",
        area,
        [
            (a * b, "forgot to halve"),
            (F(a * c, 2), "used the longest side as a height"),
            (a + b + c, "gave the perimeter"),
        ],
        f"{c} squared equals {a} squared plus {b} squared, so it is right-angled.",
        heron,
        with_unit(" sq cm"),
    )


@template("quant.area.room_walls.v1", "Mensuration")
def room_walls(rng):
    length, width, height = rng.randrange(4, 15), rng.randrange(3, 10), rng.randrange(3, 6)
    rate = rng.randrange(2, 30) * 5
    openings = rng.randrange(2, 15)
    area = 2 * (length + width) * height - openings
    return one(
        f"A room is {length} m long, {width} m wide and {height} m high. Its doors and windows cover {openings} "
        f"sq m. What does painting the four walls cost at Rs {rate} per sq m?",
        area * rate,
        [
            ((area + openings) * rate, "painted over the doors and windows"),
            (((length + width) * height - openings) * rate, "painted only two walls"),
            (length * width * rate, "painted the floor"),
        ],
        f"Wall area is {area + openings} sq m less {openings}.",
        lambda v: v == rate * (length * height + width * height + length * height + width * height - openings),
        rupees,
    )


@template("quant.mensuration.wheel.v1", "Mensuration")
def wheel(rng):
    r, turns = rng.randrange(1, 8) * 7, rng.randrange(2, 90) * 25
    far = F(2 * 22 * r * turns, 7 * 100)
    return one(
        f"A wheel of radius {r} cm travels {number(far)} m. How many revolutions does it make? Take pi as 22/7.",
        turns,
        [
            (turns * 2, "used the radius as the diameter"),
            (F(far * 100, r), "divided by the radius"),
            (F(turns, 2), "used twice the circumference"),
        ],
        f"One revolution covers {number(F(2 * 22 * r, 7))} cm.",
        lambda v: v * 2 * F(22, 7) * r / 100 == far,
    )


@template("quant.volume.spheres.v1", "Mensuration")
def spheres(rng):
    small, k, h = rng.randrange(1, 7), rng.randrange(2, 7), rng.randrange(1, 4)
    big = small * k
    shape = rng.choice(("sphere", "cone"))
    if shape == "sphere":
        count, stem = (
            k**3,
            f"How many solid balls of radius {small} cm can be made by melting a ball of radius {big} cm?",
        )
        ratio = F(big**3, small**3)
    else:
        count = 3 * k**2 * h
        stem = (
            f"A cylinder of radius {big} cm and height {small * h} cm is melted into cones of radius {small} cm and "
            f"height {small} cm. How many cones are made?"
        )
        ratio = F(big * big * small * h) / F(small * small * small, 3)
    return one(
        stem,
        count,
        [
            (k**2, "compared areas"),
            (k, "compared radii"),
            (F(count, 3), "dropped the factor of three"),
            (count * 3, "used the factor of three twice"),
        ],
        "Divide the volume of the large solid by that of a small one.",
        lambda v: v == ratio,
    )


# ---- algebra and numbers ----------------------------------------------------------------------------------------
@template("quant.algebra.quadratic.v1", "Algebra")
def quadratic(rng):
    r1, r2 = rng.sample(range(-15, 30), 2)
    big = max(r1, r2)
    if big <= 0:
        return None
    b, c = -(r1 + r2), r1 * r2

    def term(value, name):
        return "" if value == 0 else f" {'+' if value > 0 else '-'} {abs(value)}{name}"

    return one(
        f"What is the larger root of x^2{term(b, 'x')}{term(c, '')} = 0?",
        big,
        [
            (abs(min(r1, r2)), "took the smaller root without its sign"),
            (abs(r1 + r2), "gave the sum of the roots"),
            (abs(r1 * r2), "gave the product of the roots"),
        ],
        f"The roots are {min(r1, r2)} and {big}.",
        lambda v: v == max(x for x in range(-40, 60) if x * x + b * x + c == 0),
    )


@template("quant.algebra.consecutive_product.v1", "Algebra")
def consecutive_product(rng):
    n, gap = rng.randrange(4, 60), rng.choice((1, 2, 3, 4))
    product = n * (n + gap)
    words = "consecutive numbers" if gap == 1 else f"positive numbers that differ by {gap}"
    return one(
        f"The product of two {words} is {product}. What is the sum of the two?",
        2 * n + gap,
        [(n, "gave the smaller number"), (n + gap, "gave the larger number"), (2 * n, "ignored the gap")],
        f"The numbers are {n} and {n + gap}.",
        lambda v: any(x * (x + gap) == product and 2 * x + gap == v for x in range(1, product + 1)),
    )


@template("quant.numbers.new_divisor.v1", "Remainders")
def new_divisor(rng):
    small, k = rng.randrange(5, 25), rng.randrange(2, 9)
    big = small * k
    r = rng.randrange(small, big)
    answer = r % small
    if answer == 0:
        return None
    return one(
        f"A number leaves remainder {r} when divided by {big}. What remainder does it leave when divided by {small}?",
        answer,
        [(r, "kept the old remainder"), (r // small, "gave the quotient"), (small - answer, "counted from the top")],
        f"{big} is a multiple of {small}, so only {r} matters.",
        lambda v: all((q * big + r) % small == v for q in range(1, 6)),
    )


@template("quant.numbers.make_divisible.v1", "Number system")
def make_divisible(rng):
    d, n = rng.randrange(7, 98), rng.randrange(1000, 99_999)
    add = (-n) % d
    if add == 0 or n % d == add:
        return None
    return one(
        f"What is the smallest number that must be added to {n} to make it divisible by {d}?",
        add,
        [
            (n % d, "gave the remainder, which is what to subtract"),
            (add + d, "went one multiple too far"),
            (d, "added the divisor"),
        ],
        f"{n} leaves remainder {n % d} on division by {d}.",
        lambda v: v == next(x for x in range(d) if (n + x) % d == 0),
    )


@template("quant.algebra.exponent.v1", "Indices and logarithms")
def exponent(rng):
    base, a, b = rng.choice((2, 3, 5)), rng.randrange(2, 4), rng.randrange(1, 10)
    x = rng.randrange(1, 15)
    top = a * x + b
    return one(
        f"If {base**a}^x x {base}^{b} = {base}^{top}, what is x?",
        x,
        [
            (top - b, "forgot to divide by the power in the base"),
            (F(top, a), "ignored the second factor"),
            (x + 1, "a slip in the indices"),
        ],
        f"{base**a}^x is {base}^({a}x), so {a}x + {b} = {top}.",
        lambda v: v.denominator == 1 and (base**a) ** int(v) * base**b == base**top,
    )


@template("quant.algebra.logarithm.v1", "Indices and logarithms")
def logarithm(rng):
    base, m, n = rng.choice((2, 3, 5, 7)), rng.randrange(2, 9), rng.randrange(2, 9)
    sign = rng.choice(("+", "-"))
    if sign == "-" and m <= n:
        return None
    answer = m + n if sign == "+" else m - n
    word = "plus" if sign == "+" else "minus"
    return one(
        f"What is log({base**m}) {word} log({base**n}), with both logarithms to base {base}?",
        answer,
        [
            (m * n, "multiplied the two logarithms"),
            (abs(m - n) if sign == "+" else m + n, "used the wrong sign"),
            (m, "ignored the second term"),
        ],
        f"The logarithms are {m} and {n}.",
        lambda v: (
            v.denominator == 1 and F(base ** int(v)) == (F(base**m * base**n) if sign == "+" else F(base**m, base**n))
        ),
    )


# ---- chance, counting, sets -------------------------------------------------------------------------------------
SUITS = ("hearts", "diamonds", "clubs", "spades")
DECK = [(rank, suit) for suit in SUITS for rank in range(1, 14)]
CARD_EVENTS = {
    "a face card (jack, queen or king)": lambda r, s: r > 10,
    "a red card": lambda r, s: s in ("hearts", "diamonds"),
    "an ace": lambda r, s: r == 1,
    "a heart or a king": lambda r, s: s == "hearts" or r == 13,
    "a red face card": lambda r, s: r > 10 and s in ("hearts", "diamonds"),
    "a spade or an ace": lambda r, s: s == "spades" or r == 1,
    "a black card with an even number from 2 to 10": lambda r, s: r % 2 == 0 and r <= 10 and s in ("clubs", "spades"),
}


@template("quant.chance.cards.v1", "Probability")
def cards(rng):
    event = rng.choice(sorted(CARD_EVENTS))
    ranks = (
        "aces",
        "twos",
        "threes",
        "fours",
        "fives",
        "sixes",
        "sevens",
        "eights",
        "nines",
        "tens",
        "jacks",
        "queens",
        "kings",
    )
    gone = rng.choice((None, *SUITS, *ranks))
    deck = [c for c in DECK if c[1] != gone and not (gone in ranks and c[0] == ranks.index(gone) + 1)]
    hits = sum(CARD_EVENTS[event](*c) for c in deck)
    if not 0 < hits < len(deck):
        return None
    answer = F(hits, len(deck))
    removed = f"All the {gone} are removed from a standard pack of 52 cards. " if gone else ""
    pack = "the rest" if gone else "a standard pack of 52 cards"
    twist = rng.choice(("is", "is not"))
    if twist == "is not":
        answer = 1 - answer
    return chances(
        f"{removed}One card is drawn at random from {pack}. What is the probability that it {twist} {event}?",
        answer,
        [(1 - answer, "found the opposite event")],
        "Count the cards that fit.",
        lambda v: v == F(sum(CARD_EVENTS[event](*c) == (twist == "is") for c in deck), len(deck)),
    )


@template("quant.chance.solvers.v1", "Probability")
def solvers(rng):
    a, b = F(1, rng.randrange(2, 9)), F(rng.randrange(1, 5), rng.randrange(5, 12))
    kind = rng.choice(
        (
            "at least one of them solves it",
            "exactly one of them solves it",
            "neither of them solves it",
            "both of them solve it",
        )
    )
    values = {
        "at least one of them solves it": a + b - a * b,
        "exactly one of them solves it": a + b - 2 * a * b,
        "neither of them solves it": (1 - a) * (1 - b),
        "both of them solve it": a * b,
    }
    answer = values[kind]

    def count(v):
        x, y = a.denominator, b.denominator
        want = {
            "at least one of them solves it": lambda p, q: p or q,
            "exactly one of them solves it": lambda p, q: p != q,
            "neither of them solves it": lambda p, q: not (p or q),
            "both of them solve it": lambda p, q: p and q,
        }[kind]
        hits = sum(bool(want(i < a.numerator, j < b.numerator)) for i in range(x) for j in range(y))
        return v == F(hits, x * y)

    return chances(
        f"The chance that A solves a problem is {fraction(a)} and that B solves it is {fraction(b)}, "
        f"independently. What is the probability that {kind}?",
        answer,
        [(v, "answered a different case") for k, v in values.items() if k != kind and 0 < v < 1],
        "Multiply the independent chances for each case that counts.",
        count,
    )


@template("quant.chance.coins.v1", "Probability")
def coin_tosses(rng):
    n = rng.randrange(3, 11)
    k = rng.randrange(0, n + 1)
    kind = rng.choice(("exactly", "at least", "at most"))
    fits = {"exactly": lambda h: h == k, "at least": lambda h: h >= k, "at most": lambda h: h <= k}[kind]
    hits = sum(math.comb(n, h) for h in range(n + 1) if fits(h))
    answer = F(hits, 2**n)
    if not 0 < answer < 1:
        return None
    return chances(
        f"A fair coin is tossed {n} times. What is the probability of {kind} {k} head{'' if k == 1 else 's'}?",
        answer,
        [(1 - answer, "found the opposite event")],
        f"{hits} of the {2**n} sequences fit.",
        lambda v: v == F(sum(fits(sum(t)) for t in itertools.product((0, 1), repeat=n)), 2**n),
    )


@template("quant.counting.at_least.v1", "Permutations and combinations")
def at_least(rng):
    men, women, size = rng.randrange(4, 9), rng.randrange(3, 8), rng.randrange(3, 6)
    k = rng.randrange(1, min(women, size) + 1)
    answer = sum(math.comb(women, w) * math.comb(men, size - w) for w in range(k, min(women, size) + 1))
    people = [1] * women + [0] * men
    exactly = math.comb(women, k) * math.comb(men, size - k)
    if answer == exactly:
        return None
    return one(
        f"A team of {size} is chosen from {men} men and {women} women. In how many ways can it have at least {k} "
        f"{'woman' if k == 1 else 'women'}?",
        answer,
        [
            (exactly, f"counted exactly {k} only"),
            (math.comb(men + women, size), "ignored the condition"),
            (math.comb(women, k) * math.comb(men + women - k, size - k), "counted the same team more than once"),
        ],
        "Add the cases for each possible number of women.",
        lambda v: v == sum(sum(c) >= k for c in itertools.combinations(people, size)),
    )


VOWEL_WORDS = (
    "ORANGE",
    "PENCIL",
    "MARKET",
    "SILVER",
    "CANDLE",
    "FOREST",
    "GARDEN",
    "ENGINE",
    "ISLAND",
    "PLANET",
    "ROCKET",
    "STREAM",
    "WINDOW",
    "BRIDGE",
    "JUMPER",
    "FLOWER",
    "DOCTOR",
    "CASTLE",
    "HAMPER",
    "LEADER",
)


@template("quant.counting.vowels.v1", "Permutations and combinations")
def vowels(rng):
    word = "".join(rng.sample(rng.choice(VOWEL_WORDS), 6))
    if len(set(word)) < 6:
        return None
    kind = rng.choice(
        (
            "all the vowels stay together",
            "no two vowels are next to each other",
            "the first letter is a vowel",
            "the arrangement starts and ends with a consonant",
        )
    )

    def fits(p):
        marks = ["V" if c in "AEIOU" else "C" for c in p]
        text = "".join(marks)
        if kind == "all the vowels stay together":
            return "V" * text.count("V") in text
        if kind == "no two vowels are next to each other":
            return "VV" not in text
        if kind == "the first letter is a vowel":
            return text[0] == "V"
        return text[0] == "C" and text[-1] == "C"

    answer = sum(fits(p) for p in itertools.permutations(word))
    if answer in (0, 720):
        return None
    return one(
        f"In how many arrangements of the letters {', '.join(word)} is it true that {kind}?",
        answer,
        [
            (720 - answer, "counted the arrangements that break the rule"),
            (720, "ignored the condition"),
            (answer // 2, "forgot the order within a group"),
        ],
        "Count the places allowed for the vowels, then arrange the rest.",
        lambda v: v == sum(fits(p) for p in itertools.permutations(word)),
    )


GROUPS = (("tea", "coffee"), ("cricket", "football"), ("Python", "Java"), ("news", "novels"))


@template("quant.sets.two.v1", "Sets")
def two_sets(rng):
    a_name, b_name = rng.choice(GROUPS)
    both, only_a, only_b, neither = (rng.randrange(3, 60) for _ in range(4))
    total = both + only_a + only_b + neither
    a, b = both + only_a, both + only_b
    return one(
        f"Of {total} students, {a} like {a_name}, {b} like {b_name} and {both} like both. How many like neither?",
        neither,
        [
            (total - a - b if total > a + b else a + b - total + 1, "counted those who like both twice"),
            (only_a + only_b, "gave those who like exactly one"),
            (total - both, "removed only those who like both"),
        ],
        f"{a} + {b} - {both} like at least one.",
        lambda v: v == len(set(range(total)) - set(range(a)) - set(range(a - both, a - both + b))),
    )


@template("quant.sets.three.v1", "Sets")
def three_sets(rng):
    regions = {r: rng.randrange(1, 15) for r in ("a", "b", "c", "ab", "bc", "ca", "abc")}
    total = sum(regions.values())
    a, b, c = (sum(v for r, v in regions.items() if x in r) for x in "abc")
    ab, bc, ca = (regions[r] + regions["abc"] for r in ("ab", "bc", "ca"))
    kind = rng.choice(("exactly one", "exactly two", "at least two"))
    size = {"exactly one": (1,), "exactly two": (2,), "at least two": (2, 3)}[kind]
    answer = sum(v for r, v in regions.items() if len(r) in size)
    return one(
        f"In a group, every person reads at least one of three papers X, Y and Z. {a} read X, {b} read Y, {c} read "
        f"Z, {ab} read X and Y, {bc} read Y and Z, {ca} read Z and X, and {regions['abc']} read all three. "
        f"How many read {kind} of the papers?",
        answer,
        [
            (ab + bc + ca, "counted the people who read all three three times"),
            (total, "gave the whole group"),
            (a + b + c - total, "gave the extra readings"),
        ],
        f"The group has {total} people; split them by how many papers they read.",
        lambda v: v == sum(1 for r, n in regions.items() for _ in range(n) if len(r) in size),
    )
