"""Quantitative templates. Each `is_correct` works forward from the value, or counts every case; none repeats the
formula that gave the answer."""
from __future__ import annotations

import itertools
import math
from fractions import Fraction as F

from .core import Draft, fraction, number, template, with_unit

rupees = with_unit("", before="Rs ")
percent = with_unit("%")


def _grow(amount: F, rate: int, times: int = 1) -> F:
    """`amount` after `times` periods at `rate` percent each, added one period at a time."""
    for _ in range(times):
        amount += amount * rate / 100
    return amount


@template("quant.percent.successive.v1", "Percentages")
def successive(rng):
    price, up, down = rng.randrange(200, 2001, 100), rng.choice((10, 20, 25, 30, 40, 50)), rng.choice((10, 20, 25, 30))
    final = F(price * (100 + up) * (100 - down), 10_000)
    return [Draft(
        f"The price of a bag is Rs {price}. It is raised by {up}% and the new price is then cut by {down}%. "
        "What is the final price?",
        final,
        [(F(price * (100 + up - down), 100), "added the two percentages instead of applying them one after the other"),
         (F(price * (100 + up), 100), "stopped after the rise"),
         (F(price * (100 - down), 100), "applied only the cut")],
        f"After the rise the price is Rs {number(_grow(F(price), up))}. {down}% off that leaves Rs {number(final)}.",
        lambda v: v == _grow(_grow(F(price), up), -down), rupees)]


@template("quant.percent.reverse.v1", "Percentages")
def reverse(rng):
    original, up = rng.randrange(200, 5001, 100), rng.choice((5, 10, 15, 20, 25, 40, 50))
    after = F(original * (100 + up), 100)
    return [Draft(
        f"After a {up}% increase, a salary is Rs {number(after)}. What was it before the increase?",
        F(original),
        [(after * (100 - up) / 100, f"took {up}% off the new amount, not the old one"),
         (after - up, "subtracted the percentage as rupees"),
         (after * (100 + up) / 100, "increased again instead of undoing it")],
        f"The new salary is {100 + up}% of the old one, so the old one is {number(after)} x 100 / {100 + up} "
        f"= Rs {original}.",
        lambda v: _grow(F(v), up) == after, rupees)]


@template("quant.profit.discount.v1", "Profit and loss")
def discount(rng):
    mark, off = rng.randrange(10, 101, 5), rng.randrange(4, 41, 2)
    gain = F((100 + mark) * (100 - off), 100) - 100
    if gain <= 0:
        return None
    return [Draft(
        f"A shopkeeper marks an article {mark}% above its cost price and then gives a {off}% discount on the marked "
        "price. What is the profit percentage?",
        gain,
        [(F(mark - off), "subtracted the discount from the markup"),
         (F(mark), "ignored the discount"),
         (F(mark * (100 - off), 100), "took the discount off the markup only")],
        f"Take a cost of Rs 100. It is marked Rs {100 + mark} and sells at Rs {number(gain + 100)}, "
        f"a profit of {number(gain)}%.",
        lambda v: _grow(_grow(F(100), mark), -off) == 100 + v, percent)]


@template("quant.profit.cost.v1", "Profit and loss")
def cost_price(rng):
    cost, gain = rng.randrange(100, 3001, 50), rng.choice((8, 10, 12, 15, 20, 25, 30))
    sold = F(cost * (100 + gain), 100)
    if number(sold) is None:
        return None
    return [Draft(
        f"A chair is sold for Rs {number(sold)} at a profit of {gain}%. What did it cost?",
        F(cost),
        [(sold * (100 - gain) / 100, "worked the profit out on the selling price"),
         (sold - gain, "subtracted the percentage as rupees"),
         (sold * (100 + gain) / 100, "added the profit a second time")],
        f"Selling price is {100 + gain}% of cost, so cost = {number(sold)} x 100 / {100 + gain} = Rs {cost}.",
        lambda v: _grow(F(v), gain) == sold, rupees)]


@template("quant.interest.simple.v1", "Simple and compound interest")
def simple_interest(rng):
    p, r, t = rng.randrange(1000, 20001, 500), rng.randrange(4, 16), rng.randrange(2, 6)
    amount = p + F(p * r * t, 100)

    def forward(v):
        total = F(p)
        for _ in range(t):
            total += F(p * r, 100)
        return v == total

    return [Draft(
        f"Rs {p} is lent at {r}% simple interest per year. How much must be repaid after {t} years?",
        amount,
        [(F(p * r * t, 100), "gave the interest and forgot the principal"),
         (_grow(F(p), r, t), "compounded the interest"),
         (p + F(p * r, 100), "counted one year only")],
        f"Interest each year is Rs {number(F(p * r, 100))}, so after {t} years the total is Rs {number(amount)}.",
        forward, rupees)]


@template("quant.interest.difference.v1", "Simple and compound interest")
def interest_difference(rng):
    p, r = rng.randrange(1000, 40001, 1000), rng.choice((5, 8, 10, 12, 15, 20))
    gap = F(p * r * r, 10_000)
    return [Draft(
        f"What is the difference between the compound and the simple interest on Rs {p} for 2 years at {r}% "
        "per year, compounded yearly?",
        gap,
        [(F(2 * p * r, 100), "gave the simple interest itself"),
         (F(p * r, 100), "gave one year's interest"),
         (gap * 2, "doubled the interest on interest")],
        f"The only difference is the second year's interest on the first year's Rs {number(F(p * r, 100))}, "
        f"which is Rs {number(gap)}.",
        lambda v: v == (_grow(F(p), r, 2) - p) - 2 * F(p * r, 100), rupees)]


@template("quant.ratio.share.v1", "Ratios")
def ratio_share(rng):
    a, b, c = rng.sample(range(2, 10), 3)
    unit = rng.randrange(20, 301, 10)
    total, share = (a + b + c) * unit, b * unit
    return [Draft(
        f"Rs {total} is shared between P, Q and R in the ratio {a}:{b}:{c}. How much does Q get?",
        F(share),
        [(F(a * unit), "gave P's share"), (F(c * unit), "gave R's share"),
         (F(total, 3), "split it equally"), (F(total * b, a + c), "divided by the other two parts only")],
        f"There are {a + b + c} parts of Rs {unit} each. Q has {b} parts: Rs {share}.",
        lambda v: F(v) * a / b + v + F(v) * c / b == total, rupees)]


@template("quant.average.joins.v1", "Averages")
def average_joins(rng):
    n, old, rise = rng.randrange(5, 31), rng.randrange(20, 61), rng.randrange(1, 5)
    new = old + rise
    joined = new + n * rise
    return [Draft(
        f"The average weight of {n} students is {old} kg. When one more joins, the average becomes {new} kg. "
        "What does the new student weigh?",
        F(joined),
        [(F(new), "gave the new average"),
         (F(old + n * rise), "forgot that the newcomer also takes the new average"),
         (F(new + rise), "shared the rise with one person only")],
        f"The total goes from {n * old} to {(n + 1) * new}, so the newcomer weighs {joined} kg.",
        lambda v: F(sum([old] * n) + v, n + 1) == new, with_unit(" kg"))]


@template("quant.work.together.v1", "Time and work")
def work_together(rng):
    a, b = rng.sample(range(4, 61), 2)
    days = F(a * b, a + b)
    if number(days) is None:
        return None
    return [Draft(
        f"A can finish a job in {a} days and B in {b} days. How long do they take working together?",
        days,
        [(F(a + b, 2), "averaged the two times"), (F(a + b), "added the times"),
         (F(abs(a - b)), "subtracted the times")],
        f"In a day they do 1/{a} + 1/{b} of the job, so the whole job takes {number(days)} days.",
        lambda v: F(v) / a + F(v) / b == 1, with_unit(" days"))]


@template("quant.work.leak.v1", "Pipes and cisterns")
def leak(rng):
    a, b, out = rng.randrange(4, 31), rng.randrange(4, 31), rng.randrange(6, 61)
    rate = F(1, a) + F(1, b) - F(1, out)
    if rate <= 0 or number(1 / rate) is None:
        return None
    return [Draft(
        f"Two pipes fill a tank in {a} hours and {b} hours, and a drain empties it in {out} hours. "
        "With all three open, how long does it take to fill the empty tank?",
        1 / rate,
        [(F(a * b, a + b), "left the drain out"),
         (1 / (F(1, a) + F(1, b) + F(1, out)), "added the drain instead of subtracting it"),
         (F(a + b - out), "added and subtracted the times themselves")],
        f"Net filling per hour is 1/{a} + 1/{b} - 1/{out}, so the tank takes {number(1 / rate)} hours.",
        lambda v: F(v) / a + F(v) / b - F(v) / out == 1, with_unit(" hours"))]


@template("quant.speed.platform.v1", "Time, speed and distance")
def platform(rng):
    length, seconds, plat = rng.randrange(120, 401, 20), rng.randrange(6, 21), rng.randrange(100, 601, 20)
    answer = F((length + plat) * seconds, length)
    if plat == length or number(answer) is None:
        return None
    return [Draft(
        f"A train {length} m long passes a pole in {seconds} seconds. How long does it take to pass a platform "
        f"{plat} m long?",
        answer,
        [(F(plat * seconds, length), "forgot the train's own length"),
         (seconds + F(plat * seconds, length) + seconds, "counted the train's own time twice"),
         (F(length * seconds, length + plat), "turned the ratio upside down")],
        f"The train does {length}/{seconds} m each second and must cover {length + plat} m: "
        f"{number(answer)} seconds.",
        lambda v: F(length, seconds) * v == length + plat, with_unit(" s"))]


@template("quant.speed.meeting.v1", "Time, speed and distance")
def meeting(rng):
    u, v_ = rng.sample(range(20, 91, 5), 2)
    hours = F(rng.randrange(2, 13), 2)
    gap = (u + v_) * hours
    if gap.denominator != 1:
        return None
    return [Draft(
        f"Two cars start {gap} km apart and drive towards each other at {u} km/h and {v_} km/h. "
        "After how many hours do they meet?",
        hours,
        [(gap / abs(u - v_), "subtracted the speeds, as if one were chasing the other"),
         (gap / max(u, v_), "let only the faster car move"),
         (gap / min(u, v_), "let only the slower car move")],
        f"They close {u + v_} km every hour, so {gap} km takes {number(hours)} hours.",
        lambda h: u * F(h) == gap - v_ * F(h), with_unit(" hours"))]


@template("quant.numbers.bells.v1", "LCM and HCF")
def bells(rng):
    a, b, c = rng.sample(range(4, 31), 3)
    answer = math.lcm(a, b, c)
    if answer > 600 or answer == max(a, b, c):
        return None
    return [Draft(
        f"Three bells ring every {a}, {b} and {c} seconds. They ring together now. After how many seconds do they "
        "next ring together?",
        answer,
        [(a * b * c, "multiplied the three, ignoring common factors"),
         (math.lcm(a, b), "left out the third bell"),
         (a + b + c, "added the intervals"),
         (answer * 2, "gave the second time they meet")],
        f"The first time all three fit is the least common multiple of {a}, {b} and {c}: {answer} seconds.",
        lambda v: v == next(n for n in itertools.count(1) if n % a == 0 and n % b == 0 and n % c == 0),
        with_unit(" s"))]


@template("quant.numbers.remainder.v1", "Remainders")
def remainder(rng):
    a, b, c = rng.sample(range(5, 21), 3)
    left = rng.randrange(1, min(a, b, c))
    common = math.lcm(a, b, c)
    if common > 800:
        return None
    return [Draft(
        f"What is the smallest number greater than {left} that leaves a remainder of {left} when divided by "
        f"{a}, by {b} and by {c}?",
        common + left,
        [(common, "forgot to add the remainder"), (common - left, "subtracted the remainder"),
         (a * b * c + left, "multiplied the divisors, ignoring common factors")],
        f"The least common multiple is {common}; adding the remainder gives {common + left}.",
        lambda v: v == next(n for n in itertools.count(left + 1)
                            if n % a == left and n % b == left and n % c == left), number)]


@template("quant.counting.committee.v1", "Permutations and combinations")
def committee(rng):
    men, women, size = rng.randrange(3, 11), rng.randrange(3, 11), rng.randrange(2, 6)
    answer = math.comb(men + women, size) - math.comb(men, size)
    people = [("m", i) for i in range(men)] + [("w", i) for i in range(women)]
    return [Draft(
        f"A team of {size} is chosen from {men} men and {women} women. In how many ways can this be done if the "
        "team has at least one woman?",
        answer,
        [(math.comb(men + women, size), "counted every team, including the all-men ones"),
         (women * math.comb(men + women - 1, size - 1), "picked a woman first, counting some teams twice"),
         (math.comb(women, size), "counted only all-women teams"),
         (women * math.comb(men, size - 1), "counted teams with exactly one woman")],
        f"All teams ({math.comb(men + women, size)}) minus the all-men teams ({math.comb(men, size)}) "
        f"is {answer}.",
        lambda v: v == sum(1 for team in itertools.combinations(people, size) if any(g == "w" for g, _ in team)),
        number)]


@template("quant.chance.same_colour.v1", "Probability")
def same_colour(rng):
    red, blue = rng.randrange(2, 12), rng.randrange(2, 12)
    total = red + blue
    answer = F(red * (red - 1) + blue * (blue - 1), total * (total - 1))
    balls = ["r"] * red + ["b"] * blue

    def counted(v):
        pairs = list(itertools.combinations(range(total), 2))
        return v == F(sum(1 for i, j in pairs if balls[i] == balls[j]), len(pairs))

    return [Draft(
        f"A bag holds {red} red and {blue} blue balls. Two are drawn together. What is the chance that they are the "
        "same colour?",
        answer,
        [(F(red * red + blue * blue, total * total), "put the first ball back before drawing the second"),
         (1 - answer, "gave the chance that they differ"),
         (F(red * (red - 1), total * (total - 1)), "counted only two reds"),
         (F(blue * (blue - 1), total * (total - 1)), "counted only two blues")],
        f"Same-colour pairs divided by all pairs gives {fraction(answer)}.",
        counted, fraction)]


@template("quant.ages.father.v1", "Ages")
def ages(rng):
    son, times = rng.randrange(3, 31), rng.randrange(3, 9)
    later = rng.randrange(2, times)
    father = times * son
    years = F(son * (times - later), later - 1)
    if years.denominator != 1 or not 2 <= years <= 60 or father > 75:
        return None
    years = years.numerator
    return [Draft(
        f"A father is {times} times as old as his son. In {years} years he will be {later} times as old. "
        "How old is the son now?",
        son,
        [(son + years, f"gave the son's age in {years} years"), (father, "gave the father's age"),
         (years, "took the number of years as the age"), (son * 2, "doubled the age")],
        f"With the son aged x: {times}x + {years} = {later}(x + {years}), so x = {son}.",
        lambda x: x > 0 and times * x + years == later * (x + years), with_unit(" years"))]
