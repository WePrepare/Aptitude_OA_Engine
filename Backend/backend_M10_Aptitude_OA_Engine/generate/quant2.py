"""More quantitative templates, covering the rest of the standard placement topics. As in `quant`, `is_correct` works
forward from the value or counts every case; none repeats the formula that gave the answer."""

from __future__ import annotations

import datetime as dt
import itertools
import math
from fractions import Fraction as F

from .core import Draft, counted, fraction, number, ordinal, template, with_unit

rupees = with_unit("", before="Rs ")
percent = with_unit("%")
metres = with_unit(" m")
days = counted("days")
hours = counted("hours")
kmph = with_unit(" km/h")
seconds = counted("seconds")
years = counted("years")


def one(stem, answer, wrong, explain, is_correct, show=number):
    value = answer if isinstance(answer, str) else F(answer)
    return [Draft(stem, value, wrong, explain, is_correct, show)]


# ---- numbers ----------------------------------------------------------------------------------------------------
@template("quant.numbers.hcf_remainders.v1", "LCM and HCF")
def hcf_remainders(rng):
    d = rng.randrange(12, 60)
    qa, qb = rng.sample(range(4, 30), 2)
    ra, rb = rng.randrange(1, d), rng.randrange(1, d)
    a, b = d * qa + ra, d * qb + rb

    def largest(v):
        fits = [k for k in range(max(ra, rb) + 1, min(a, b) + 1) if a % k == ra and b % k == rb]
        return bool(fits) and v == max(fits)

    best = math.gcd(a - ra, b - rb)
    if best != d:
        return None
    return one(
        f"What is the largest number that divides {a} leaving remainder {ra}, and divides {b} leaving remainder {rb}?",
        d,
        [
            (F(math.gcd(a, b)), "took the HCF without removing the remainders"),
            (F(d * 2), "doubled the HCF"),
            (F(a - ra - (b - rb)) if a - ra > b - rb else F(b - rb - (a - ra)), "gave the difference"),
        ],
        f"The number divides {a - ra} and {b - rb}, and their HCF is {d}.",
        largest,
    )


@template("quant.numbers.lcm_remainder.v1", "LCM and HCF")
def lcm_remainder(rng):
    parts = sorted(rng.sample((4, 5, 6, 8, 9, 10, 12, 15, 16, 18, 20), 3))
    r = rng.randrange(1, parts[0])
    lcm = math.lcm(*parts)
    return one(
        f"What is the smallest number above {r} that leaves remainder {r} when divided by each of "
        f"{parts[0]}, {parts[1]} and {parts[2]}?",
        lcm + r,
        [
            (F(lcm), "forgot to add the remainder"),
            (F(math.prod(parts) + r), "multiplied instead of taking the LCM"),
            (F(lcm - r), "subtracted the remainder"),
        ],
        f"The LCM is {lcm}; add the remainder: {lcm + r}.",
        lambda v: v == next(n for n in itertools.count(r + 1) if all(n % p == r for p in parts)),
    )


@template("quant.numbers.unit_digit.v1", "Number system")
def unit_digit(rng):
    base, power = rng.randrange(12, 99), rng.randrange(15, 120)
    if base % 10 in (0, 1, 5, 6):
        return None
    digit = (base**power) % 10
    others = [x for x in range(1, 10) if x != digit]
    rng.shuffle(others)
    return one(
        f"What is the unit digit of {base} raised to the power {power}?",
        str(digit),
        [(str(x), "lost the place in the repeating cycle") for x in others],
        f"Only the last digit of {base} matters, and its powers repeat in a cycle of at most 4.",
        lambda v: str(pow(base % 10, power, 10)) == v,
        str,
    )


@template("quant.numbers.trailing_zeros.v1", "Number system")
def trailing_zeros(rng):
    n = rng.randrange(25, 400)
    zeros = n // 5 + n // 25 + n // 125

    def count(v):
        text = str(math.factorial(n))
        return v == len(text) - len(text.rstrip("0"))

    return one(
        f"How many zeros are there at the end of {n}! (the factorial of {n})?",
        zeros,
        [
            (F(n // 5), "forgot that 25 gives two fives"),
            (F(n // 10), "counted only the tens"),
            (F(n // 2), "counted the twos, which are never the limit"),
        ],
        f"Count the fives: {n // 5} + {n // 25} + {n // 125} = {zeros}.",
        count,
    )


@template("quant.numbers.factor_count.v1", "Number system")
def factor_count(rng):
    a, b, c, e = rng.randrange(1, 7), rng.randrange(1, 4), rng.randrange(0, 3), rng.randrange(0, 2)
    n = 2**a * 3**b * 5**c * 7**e
    if n > 60_000:
        return None
    count = (a + 1) * (b + 1) * (c + 1) * (e + 1)
    return one(
        f"How many positive factors does {n} have?",
        count,
        [
            (F(a + b + c + e), "added the powers"),
            (F(a * b * max(c, 1)), "did not add one to each power"),
            (F(count - 2), "left out 1 and the number itself"),
        ],
        f"{n} = 2^{a} x 3^{b} x 5^{c} x 7^{e}; add one to each power and multiply: {count} factors.",
        lambda v: v == sum(n % k == 0 for k in range(1, n + 1)),
    )


@template("quant.numbers.consecutive_even.v1", "Number system")
def consecutive_even(rng):
    count, first = rng.choice((3, 4, 5, 6)), rng.randrange(2, 120, 2)
    terms = [first + 2 * i for i in range(count)]
    total = sum(terms)
    return one(
        f"The sum of {count} consecutive even numbers is {total}. What is the largest of them?",
        terms[-1],
        [
            (F(terms[0]), "gave the smallest"),
            (F(total, count), "gave the average"),
            (F(terms[-1] + 2), "went one step too far"),
        ],
        f"Their average is {number(F(total, count))}, and the numbers are {', '.join(map(str, terms))}.",
        lambda v: v % 2 == 0 and sum(int(v) - 2 * i for i in range(count)) == total,
    )


@template("quant.numbers.reversed_digits.v1", "Number system")
def reversed_digits(rng):
    tens, units = rng.sample(range(1, 10), 2)
    value, swapped = 10 * tens + units, 10 * units + tens
    gap, total = swapped - value, tens + units
    word = "more" if gap > 0 else "less"

    reverse = rng.random() < 0.5  # ask for the number, or for it reversed
    answer, other = (swapped, value) if reverse else (value, swapped)

    def holds(v):
        a, b = divmod(int(v), 10)
        n = 10 * b + a if reverse else int(v)
        x, y = divmod(n, 10)
        return v.denominator == 1 and x + y == total and (10 * y + x) - n == gap

    asked = "the reversed number" if reverse else "the number"
    return one(
        f"The digits of a two-digit number add to {total}. The number formed by reversing them is {abs(gap)} "
        f"{word} than the number itself. What is {asked}?",
        answer,
        [
            (F(other), "mixed up the number and its reverse"),
            (F(answer + 9), "a slip in the difference"),
            (F(answer - 9), "a slip in the difference"),
        ],
        f"The digits differ by {abs(gap) // 9} and add to {total}, so the number is {value} "
        f"and reversed it is {swapped}.",
        holds,
    )


@template("quant.numbers.two_unknowns.v1", "Linear equations")
def two_unknowns(rng):
    pen, pencil = rng.randrange(8, 60), rng.randrange(2, 25)
    a, b, c, d = rng.randrange(2, 8), rng.randrange(2, 8), rng.randrange(2, 8), rng.randrange(2, 8)
    if a * d == b * c:
        return None
    first, second = a * pen + b * pencil, c * pen + d * pencil
    return one(
        f"{a} pens and {b} pencils cost Rs {first}. {c} pens and {d} pencils cost Rs {second}. What does one pen cost?",
        pen,
        [
            (F(pencil), "gave the price of a pencil"),
            (F(first, a + b), "divided a total by the number of items"),
            (F(pen + pencil), "gave one of each"),
        ],
        f"Solving the two together gives a pen at Rs {pen} and a pencil at Rs {pencil}.",
        lambda v: F(first - a * v, b) == F(second - c * v, d),
        rupees,
    )


# ---- percentages ------------------------------------------------------------------------------------------------
@template("quant.percent.population.v1", "Percentages")
def population(rng):
    start, rate, n = rng.randrange(2, 80) * 4000, rng.choice((5, 10, 20, 25)), rng.choice((2, 3))
    end = F(start) * F(100 + rate, 100) ** n

    def back(v):
        for _ in range(n):
            v = v / (1 + F(rate, 100))
        return v == start

    return one(
        f"A town of {start} people grows by {rate}% every year. How many people will it have after {n} years?",
        end,
        [
            (F(start * (100 + rate * n), 100), "added the same number every year"),
            (F(start * (100 + rate), 100), "applied one year only"),
            (end - start, "gave the increase only"),
        ],
        f"Multiply by {number(F(100 + rate, 100))} once for each of the {n} years: {number(end)}.",
        back,
    )


@template("quant.percent.depreciation.v1", "Percentages")
def depreciation(rng):
    cost, rate = rng.randrange(2, 90) * 10_000, rng.choice((10, 20, 25))
    now = F(cost) * F(100 - rate, 100) ** 2

    def forward(v):
        value = F(cost)
        for _ in range(2):
            value -= value * rate / 100
        return v == value

    return one(
        f"A machine bought for Rs {cost} loses {rate}% of its value each year. What is it worth after 2 years?",
        now,
        [
            (F(cost * (100 - 2 * rate), 100), "took the same amount off both years"),
            (F(cost * (100 - rate), 100), "applied one year only"),
            (cost - now, "gave the value lost"),
        ],
        f"After one year Rs {number(F(cost * (100 - rate), 100))}, after two Rs {number(now)}.",
        forward,
        rupees,
    )


@template("quant.percent.more_less.v1", "Percentages")
def more_less(rng):
    more = rng.choice((25, 50, 60, 100, 150, 300, 400))
    less = F(more * 100, 100 + more)
    if number(less) is None:
        return None
    base = rng.randrange(2, 400) * 100
    bigger = base * (100 + more) // 100
    return one(
        f"Asha earns Rs {bigger} and Ravi earns Rs {base}, so Asha earns {more}% more than Ravi. "
        "Ravi earns what percentage less than Asha?",
        less,
        [
            (F(more), "used the same percentage both ways"),
            (F(100 - less), "gave Ravi's share of Asha's pay"),
            (F(more, 2), "halved the percentage"),
        ],
        f"The gap is Rs {bigger - base} out of Asha's Rs {bigger}, which is {number(less)}%.",
        lambda v: bigger - bigger * v / 100 == base,
        percent,
    )


@template("quant.percent.pass_marks.v1", "Percentages")
def pass_marks(rng):
    total, share = rng.randrange(3, 20) * 100, rng.choice((30, 33, 35, 36, 40, 45))
    need = total * share // 100
    short = rng.randrange(5, 60)
    got = need - short
    if got <= 0 or total * share % 100:
        return None
    return one(
        f"A student scores {got} marks and fails by {short} marks. The pass mark is {share}% of the total. "
        "What is the total?",
        total,
        [
            (F(got * 100, share), "ignored the marks missed by"),
            (F((got - short) * 100, share), "subtracted the shortfall"),
            (F(need), "gave the pass mark"),
        ],
        f"The pass mark is {got} + {short} = {need}, which is {share}% of {total}.",
        lambda v: v * share == (got + short) * 100,
    )


@template("quant.percent.election.v1", "Percentages")
def election(rng):
    share, total = rng.randrange(52, 71), rng.randrange(10, 300) * 100
    winner = total * share // 100
    margin = winner - (total - winner)
    return one(
        f"In an election between two candidates, the winner got {share}% of the votes and won by {margin} votes. "
        "How many votes were cast?",
        total,
        [
            (F(margin * 100, share), "took the margin as the winner's share"),
            (F(margin * 100, 100 - share), "took the margin as the loser's share"),
            (F(winner), "gave the winner's votes"),
        ],
        f"The margin is {2 * share - 100}% of the votes, so there were {total}.",
        lambda v: v * share / 100 - v * (100 - share) / 100 == margin,
    )


@template("quant.percent.consumption.v1", "Percentages")
def consumption(rng):
    rise = rng.choice((25, 60, 100, 150))
    price, kilos = rng.randrange(2, 30) * 10, rng.choice((13, 26, 40, 52, 65))
    cut = F(rise * 100, 100 + rise)
    if number(cut) is None:
        return None
    return one(
        f"Rice costing Rs {price} a kg goes up by {rise}%. A family buying {kilos} kg a month wants to spend the "
        "same as before. By what percentage must it cut the quantity?",
        cut,
        [
            (F(rise), "cut by the same percentage as the rise"),
            (100 - cut, "gave the quantity kept"),
            (F(rise, 2), "halved the rise"),
        ],
        f"The new price is {100 + rise}% of the old, so only 100/{100 + rise} of the rice fits the budget.",
        lambda v: price * F(100 + rise, 100) * kilos * (1 - v / 100) == price * kilos,
        percent,
    )


# ---- profit and loss --------------------------------------------------------------------------------------------
@template("quant.profit.successive_discount.v1", "Profit and loss")
def successive_discount(rng):
    a, b = rng.randrange(5, 41, 5), rng.randrange(4, 31, 2)
    price = rng.randrange(2, 100) * 100
    single = 100 - F((100 - a) * (100 - b), 100)
    return one(
        f"A television listed at Rs {price} gets a {a}% discount and then a further {b}% discount. "
        "What single discount would give the same price?",
        single,
        [
            (F(a + b), "added the two discounts"),
            (F(max(a, b)), "kept only the larger one"),
            (100 - single, "gave the share paid"),
        ],
        f"The buyer pays {100 - a}% of {100 - b}%, which is {number(100 - single)}% of the list price.",
        lambda v: price * (100 - v) == price * F(100 - a, 100) * (100 - b),
        percent,
    )


@template("quant.profit.false_weight.v1", "Profit and loss")
def false_weight(rng):
    given = rng.choice((500, 625, 750, 800, 900, 950, 960))
    price = rng.randrange(20, 200)
    gain = F((1000 - given) * 100, given)
    if number(gain) is None:
        return None
    return one(
        f"A trader sells sugar at its cost price of Rs {price} a kg, but gives only {given} g for each kg. "
        "What is the profit percentage?",
        gain,
        [
            (F(1000 - given, 10), "divided by 1000 g instead of the weight given"),
            (F(given, 10), "gave the share of the weight handed over"),
            (F(0), "thought selling at cost gains nothing"),
        ],
        f"The trader is paid for 1000 g and parts with {given} g: a gain of {1000 - given} on {given}.",
        lambda v: F(given, 1000) * price * (1 + v / 100) == price,
        percent,
    )


@template("quant.profit.same_price.v1", "Profit and loss")
def same_price(rng):
    r = rng.choice((10, 20, 25, 30, 40, 50))
    sp = rng.randrange(2, 90) * 25 * (100 - r) * (100 + r) // 100
    loss = F(r * r, 100)
    paid = F(sp * 100, 100 + r) + F(sp * 100, 100 - r)
    return one(
        f"Two articles are each sold for Rs {sp}, one at a profit of {r}% and the other at a loss of {r}%. "
        "What is the overall loss percentage?",
        loss,
        [
            (F(r), "gave one article's percentage"),
            (F(2 * r), "added the two percentages"),
            (loss * 2, "counted the loss twice"),
        ],
        f"The costs differ, so they do not cancel: overall the loss is {number(loss)}%.",
        lambda v: paid * (1 - v / 100) == 2 * sp,
        percent,
    )


@template("quant.profit.free_items.v1", "Profit and loss")
def free_items(rng):
    buy, free = rng.randrange(1, 10), rng.randrange(1, 6)
    price = rng.randrange(2, 60) * 10
    off = F(free * 100, buy + free)
    if number(off) is None:
        return None
    return one(
        f"A shop offers: buy {buy} soaps at Rs {price} each and get {free} free. "
        "What is the effective discount percentage?",
        off,
        [
            (F(free * 100, buy), "divided by the soaps paid for"),
            (100 - off, "gave the share paid"),
            (F(free * 10), "read the free count as tens of percent"),
        ],
        f"{buy + free} soaps go for the price of {buy}.",
        lambda v: (buy + free) * price * (1 - v / 100) == buy * price,
        percent,
    )


@template("quant.profit.equal_counts.v1", "Profit and loss")
def equal_counts(rng):
    sold, cost_n = rng.randrange(8, 40), rng.randrange(9, 60)
    if not sold < cost_n:
        return None
    gain = F((cost_n - sold) * 100, sold)
    if number(gain) is None:
        return None
    return one(
        f"The cost price of {cost_n} pens equals the selling price of {sold} pens. What is the profit percentage?",
        gain,
        [
            (F((cost_n - sold) * 100, cost_n), "divided by the larger count"),
            (F(cost_n - sold), "gave the difference"),
            (F(cost_n * 100, sold), "did not take away 100%"),
        ],
        f"Take a cost of Rs 1 a pen: {sold} pens cost Rs {sold} and sell for Rs {cost_n}.",
        lambda v: sold * (1 + v / 100) == cost_n,
        percent,
    )


# ---- interest ---------------------------------------------------------------------------------------------------
@template("quant.interest.compound.v1", "Simple and compound interest")
def compound(rng):
    p, r, t = rng.randrange(1, 60) * 8000, rng.choice((5, 10, 20, 25)), rng.choice((2, 3))
    amount = F(p) * F(100 + r, 100) ** t

    def forward(v):
        total = F(p)
        for _ in range(t):
            total += total * r / 100
        return v == total

    return one(
        f"What does Rs {p} amount to in {t} years at {r}% per year compound interest, compounded yearly?",
        amount,
        [
            (F(p * (100 + r * t), 100), "used simple interest"),
            (amount - p, "gave the interest only"),
            (F(p) * F(100 + r, 100) ** (t - 1), "stopped a year early"),
        ],
        f"Multiply by {number(F(100 + r, 100))} for each of the {t} years.",
        forward,
        rupees,
    )


@template("quant.interest.find_rate.v1", "Simple and compound interest")
def find_rate(rng):
    p, r, t = rng.randrange(5, 200) * 100, rng.randrange(3, 19), rng.randrange(2, 8)
    interest = p * r * t // 100
    return one(
        f"At what yearly rate of simple interest does Rs {p} earn Rs {interest} in {t} years?",
        r,
        [
            (F(interest * 100, p), "forgot to divide by the number of years"),
            (F(interest, t), "gave one year's interest"),
            (F(r + t), "added the years to the rate"),
        ],
        f"One year's interest is Rs {number(F(interest, t))}, which is {r}% of Rs {p}.",
        lambda v: p * v * t == interest * 100,
        percent,
    )


@template("quant.interest.find_principal.v1", "Simple and compound interest")
def find_principal(rng):
    p, r, t = rng.randrange(5, 200) * 100, rng.randrange(4, 16), rng.randrange(2, 6)
    amount = p + p * r * t // 100
    return one(
        f"A sum lent at {r}% simple interest becomes Rs {amount} in {t} years. What was the sum?",
        p,
        [
            (F(amount * (100 - r * t), 100), "took the percentage off the final amount"),
            (F(amount * 100, 100 + r), "allowed for one year only"),
            (F(amount - p), "gave the interest"),
        ],
        f"The amount is {100 + r * t}% of the sum.",
        lambda v: v + v * r * t / 100 == amount,
        rupees,
    )


@template("quant.interest.doubling.v1", "Simple and compound interest")
def doubling(rng):
    n, times = rng.choice((4, 5, 6, 8, 10, 12, 15, 16, 20, 25)), rng.randrange(3, 9)
    p = rng.randrange(1, 50) * 100
    answer = n * (times - 1)
    rate = F(100, n)
    return one(
        f"At simple interest, Rs {p} doubles in {n} years. In how many years will it become {times} times itself?",
        answer,
        [
            (F(n * times), "multiplied the doubling time by the multiple"),
            (F(n * times, 2), "treated it as doubling"),
            (F(n + times), "added the numbers"),
        ],
        f"Interest equal to the sum builds up every {n} years, and {times - 1} such amounts are needed.",
        lambda v: p + p * rate * v / 100 == times * p,
        years,
    )


# ---- ratio, mixtures, partnership -------------------------------------------------------------------------------
@template("quant.ratio.add_water.v1", "Mixtures")
def add_water(rng):
    a, b = rng.sample(range(1, 10), 2)
    unit = rng.randrange(2, 30)
    milk, water = a * unit, b * unit
    c = rng.randrange(1, 10)
    d = rng.randrange(c + 1, 14)
    if math.gcd(c, d) != 1:
        return None
    add = F(milk * d, c) - water
    if add <= 0 or number(add) is None:
        return None
    return one(
        f"A can holds {milk} litres of milk and {water} litres of water. How many litres of water must be added "
        f"to make the ratio of milk to water {c}:{d}?",
        add,
        [
            (F(milk * d, c), "gave the total water needed"),
            (F(abs(d - c) * unit), "added the difference in parts"),
            (add + water, "counted the old water twice"),
        ],
        f"For {milk} litres of milk the water must be {number(F(milk * d, c))} litres.",
        lambda v: F(milk) / (water + v) == F(c, d),
        with_unit(" litres"),
    )


@template("quant.ratio.alligation.v1", "Mixtures")
def alligation(rng):
    cheap, dear = rng.randrange(20, 80), rng.randrange(90, 200)
    a, b = rng.randrange(1, 8), rng.randrange(1, 8)
    mean = F(a * cheap + b * dear, a + b)
    if math.gcd(a, b) != 1 or a == b or number(mean) is None:
        return None
    return one(
        f"In what ratio must tea at Rs {cheap} a kg be mixed with tea at Rs {dear} a kg so that the mixture "
        f"costs Rs {number(mean)} a kg?",
        f"{a}:{b}",
        [
            (f"{b}:{a}", "wrote the ratio the other way round"),
            (f"{a}:{a + b}", "gave a share of the whole"),
            (f"{b}:{a + b}", "gave the other share of the whole"),
            (f"{a + 1}:{b}", "a slip in the arithmetic"),
        ],
        f"The distances from the mean price are in the opposite ratio: {a}:{b}.",
        lambda v: (lambda x, y: F(x * cheap + y * dear, x + y) == mean)(*map(int, v.split(":"))),
        str,
    )


@template("quant.ratio.partnership.v1", "Partnership")
def partnership(rng):
    a, b = rng.randrange(2, 20) * 1000, rng.randrange(2, 20) * 1000
    ma, mb = 12, rng.randrange(3, 12)
    unit = rng.randrange(2, 40) * 100
    wa, wb = a * ma, b * mb
    g = math.gcd(wa, wb)
    profit = (wa + wb) // g * unit
    share = wb // g * unit
    return one(
        f"Anil invests Rs {a} for the whole year. Bina joins later and invests Rs {b} for {mb} months. "
        f"The year's profit is Rs {profit}. What is Bina's share?",
        share,
        [
            (F(profit * b, a + b), "ignored the months"),
            (F(wa // g * unit), "gave Anil's share"),
            (F(profit, 2), "split the profit equally"),
        ],
        f"Share by money x months: {wa} to {wb}.",
        lambda v: v * wa == (profit - v) * wb,
        rupees,
    )


@template("quant.ratio.income_spend.v1", "Ratios")
def income_spend(rng):
    i1, i2 = rng.sample(range(2, 10), 2)
    e1, e2 = rng.sample(range(1, 10), 2)
    unit_i, unit_e = rng.randrange(2, 60) * 500, rng.randrange(1, 60) * 500
    sa, sb = i1 * unit_i - e1 * unit_e, i2 * unit_i - e2 * unit_e
    if sa <= 0 or sb <= 0 or i1 * e2 == i2 * e1:
        return None
    return one(
        f"The incomes of P and Q are in the ratio {i1}:{i2} and their spending in the ratio {e1}:{e2}. "
        f"P saves Rs {sa} and Q saves Rs {sb}. What is P's income?",
        i1 * unit_i,
        [(F(i2 * unit_i), "gave Q's income"), (F(e1 * unit_e), "gave P's spending"), (F(sa + sb), "added the savings")],
        f"One income part is Rs {unit_i}, so P earns Rs {i1 * unit_i}.",
        lambda v: F(v - sa, e1) == F(v * i2 / i1 - sb, e2),
        rupees,
    )


@template("quant.ratio.coins.v1", "Ratios")
def coins(rng):
    a, b, c = (rng.randrange(1, 9) for _ in range(3))
    unit = rng.randrange(4, 60) * 2
    total = unit * (5 * a + 2 * b) + unit * c
    return one(
        f"A bag has Rs 5, Rs 2 and Re 1 coins in the ratio {a}:{b}:{c}, worth Rs {total} in all. "
        "How many Rs 5 coins are there?",
        a * unit,
        [
            (F(b * unit), "gave the Rs 2 coins"),
            (F(total * a, a + b + c), "split the value, not the number of coins"),
            (F(a * unit * 5), "gave the value of the Rs 5 coins"),
        ],
        f"Each ratio part is {unit} coins.",
        lambda v: 5 * v + 2 * v * b / a + v * c / a == total,
    )


# ---- averages ---------------------------------------------------------------------------------------------------
@template("quant.average.replace.v1", "Averages")
def replace_member(rng):
    n, gain, old = rng.randrange(5, 30), rng.choice((1, 2, F(1, 2), F(3, 2), 3)), rng.randrange(35, 75)
    new = old + n * gain
    return one(
        f"The average weight of {n} people rises by {number(gain)} kg when one person weighing {old} kg is "
        "replaced by a new person. What does the new person weigh?",
        new,
        [
            (old + F(gain), "added the rise once"),
            (F(n) * gain, "gave only the total rise"),
            (old - n * gain, "subtracted instead of adding"),
        ],
        f"The total rises by {n} x {number(gain)} kg, all of it from the new person.",
        lambda v: F(v - old, n) == gain,
        with_unit(" kg"),
    )


@template("quant.average.consecutive.v1", "Averages")
def consecutive_average(rng):
    count, first = rng.choice((5, 7, 9, 11)), rng.randrange(3, 200)
    terms = range(first, first + count)
    mean = F(sum(terms), count)
    return one(
        f"The average of {count} consecutive whole numbers is {number(mean)}. What is the smallest of them?",
        first,
        [
            (F(first + count - 1), "gave the largest"),
            (mean, "gave the average"),
            (mean - count, "stepped back too far"),
        ],
        f"The average is the middle number, with {count // 2} numbers below it.",
        lambda v: F(sum(int(v) + i for i in range(count)), count) == mean,
    )


@template("quant.average.innings.v1", "Averages")
def innings(rng):
    n, avg, up = rng.randrange(6, 30), rng.randrange(18, 60), rng.randrange(1, 6)
    runs = (n + 1) * (avg + up) - n * avg
    return one(
        f"A batter averages {avg} runs over {n} innings. How many runs must the batter score in the next innings "
        f"to raise the average to {avg + up}?",
        runs,
        [
            (F(avg + up), "scored only the new average"),
            (F(avg + n * up), "forgot the extra innings"),
            (F((n + 1) * up), "gave the rise alone"),
        ],
        f"The new total must be {(n + 1) * (avg + up)}; the old total is {n * avg}.",
        lambda v: F(n * avg + v, n + 1) == avg + up,
    )


@template("quant.average.round_trip.v1", "Time, speed and distance")
def round_trip(rng):
    a, b = rng.sample((20, 24, 30, 36, 40, 45, 48, 60, 72, 80, 90, 120), 2)
    far = rng.randrange(2, 40) * 12
    mean = F(2 * a * b, a + b)
    if number(mean) is None:
        return None
    return one(
        f"A van covers {far} km at {a} km/h and returns over the same road at {b} km/h. "
        "What is its average speed for the whole trip?",
        mean,
        [
            (F(a + b, 2), "averaged the two speeds"),
            (F(abs(a - b)), "gave the difference"),
            (mean * 2, "used one leg's distance for both"),
        ],
        f"Average speed is total distance over total time: {number(mean)} km/h.",
        lambda v: F(2 * far) / v == F(far, a) + F(far, b),
        kmph,
    )


@template("quant.average.two_groups.v1", "Averages")
def two_groups(rng):
    n, m = rng.randrange(10, 60), rng.randrange(10, 60)
    a, b = rng.randrange(40, 90), rng.randrange(40, 90)
    mean = F(n * a + m * b, n + m)
    if a == b or n == m or number(mean) is None:
        return None
    return one(
        f"A class of {n} students averages {a} marks and another of {m} students averages {b} marks. "
        "What is the average of all the students together?",
        mean,
        [
            (F(a + b, 2), "averaged the two averages"),
            (F(n * b + m * a, n + m), "swapped the class sizes"),
            (F(n * a + m * b, 2), "divided the total by two"),
        ],
        f"Total marks {n * a + m * b} over {n + m} students.",
        lambda v: v * n + v * m == n * a + m * b,
    )


# ---- speed and distance -----------------------------------------------------------------------------------------
@template("quant.speed.overtake.v1", "Time, speed and distance")
def overtake(rng):
    la, lb = rng.randrange(8, 30) * 10, rng.randrange(8, 30) * 10
    slow, diff = rng.randrange(30, 80), rng.choice((18, 27, 36, 45, 54))
    fast = slow + diff
    t = F((la + lb) * 18, diff * 5)
    if number(t) is None:
        return None
    return one(
        f"A train {la} m long at {fast} km/h overtakes a train {lb} m long going the same way at {slow} km/h. "
        "How long does it take to pass it completely?",
        t,
        [
            (F((la + lb) * 18, (fast + slow) * 5), "added the speeds"),
            (F(la * 18, diff * 5), "used one train's length"),
            (F(la + lb, diff), "did not convert km/h to m/s"),
        ],
        f"The relative speed is {diff} km/h over {la + lb} m.",
        lambda v: F(fast * 5, 18) * v - F(slow * 5, 18) * v == la + lb,
        seconds,
    )


@template("quant.speed.boat_still.v1", "Boats and streams")
def boat_still(rng):
    boat, stream = rng.randrange(8, 30), rng.randrange(2, 7)
    down, up = boat + stream, boat - stream
    km = math.lcm(down, up)
    if km > 800:
        return None
    t1, t2 = km // down, km // up
    return one(
        f"A boat goes {km} km downstream in {t1} hours and returns upstream in {t2} hours. "
        "What is its speed in still water?",
        boat,
        [
            (F(stream), "gave the speed of the stream"),
            (F(down), "gave the downstream speed"),
            (F(up), "gave the upstream speed"),
        ],
        f"Downstream {down} km/h, upstream {up} km/h; still-water speed is halfway between.",
        lambda v: v - (F(km, t1) - v) == F(km, t2),
        kmph,
    )


@template("quant.speed.boat_time.v1", "Boats and streams")
def boat_time(rng):
    boat, stream, t = rng.randrange(8, 25), rng.randrange(2, 7), rng.randrange(2, 9)
    km = (boat - stream) * t
    answer = F(km, boat + stream)
    if number(answer) is None:
        return None
    return one(
        f"A boat's speed in still water is {boat} km/h and the stream flows at {stream} km/h. It takes {t} hours "
        "to go a certain distance upstream. How long does it take to come back?",
        answer,
        [
            (F(km, boat), "ignored the stream on the way back"),
            (F(t), "gave the same time both ways"),
            (F(km, stream), "used the stream's speed"),
        ],
        f"The distance is {km} km, covered back at {boat + stream} km/h.",
        lambda v: (boat + stream) * v == (boat - stream) * t,
        hours,
    )


@template("quant.speed.late_early.v1", "Time, speed and distance")
def late_early(rng):
    s1, s2 = sorted(rng.sample((3, 4, 5, 6, 8, 10, 12, 15), 2))
    late, early = rng.choice((5, 6, 10, 12, 15)), rng.choice((5, 6, 10, 12, 15))
    km = F(late + early, 60) / (F(1, s1) - F(1, s2))
    if number(km) is None:
        return None
    return one(
        f"Walking at {s1} km/h a student reaches college {late} minutes late; at {s2} km/h the student is "
        f"{early} minutes early. How far is the college?",
        km,
        [
            (km * 60, "left the minutes as hours"),
            (F((s2 - s1) * (late + early), 60), "multiplied by the speed gap"),
            (km / 2, "halved the distance"),
        ],
        f"The two times differ by {late + early} minutes.",
        lambda v: v / s1 - v / s2 == F(late + early, 60),
        with_unit(" km"),
    )


@template("quant.speed.chase.v1", "Time, speed and distance")
def chase(rng):
    thief, police, head = rng.randrange(6, 14), rng.randrange(15, 25), rng.randrange(2, 30) * 20
    t = F(head, police - thief)
    if number(t) is None:
        return None
    return one(
        f"A thief runs at {thief} m/s and is {head} m ahead of a police officer who gives chase at {police} m/s. "
        "How far does the officer run before catching the thief?",
        t * police,
        [
            (t * thief, "gave the distance the thief ran"),
            (F(head * police, police + thief), "added the speeds"),
            (F(head), "gave the head start"),
        ],
        f"The gap closes at {police - thief} m/s, so it takes {number(t)} seconds.",
        lambda v: v / police * thief + head == v,
        metres,
    )


@template("quant.speed.race.v1", "Races")
def race(rng):
    track = rng.choice((100, 200, 400, 500, 800, 1000))
    by_ab, by_bc = rng.randrange(1, 16) * track // 100, rng.randrange(1, 16) * track // 100
    b = track - by_ab
    c_when_a = F(b * (track - by_bc), track)
    answer = track - c_when_a
    if number(answer) is None or not by_ab or not by_bc:
        return None
    return one(
        f"In a {track} m race, A beats B by {by_ab} m and B beats C by {by_bc} m. By how many metres does A beat C?",
        answer,
        [
            (F(by_ab + by_bc), "added the two margins"),
            (F(abs(by_ab - by_bc)), "subtracted the margins"),
            (c_when_a, "gave how far C had run"),
        ],
        f"When A finishes, B has run {b} m and C {number(c_when_a)} m.",
        lambda v: (track - v) / b == F(track - by_bc, track),
        metres,
    )


# ---- time and work ----------------------------------------------------------------------------------------------
@template("quant.work.leaves.v1", "Time and work")
def leaves(rng):
    a, b = rng.sample((10, 12, 15, 18, 20, 24, 30, 36, 40), 2)
    together = rng.randrange(2, 8)
    left = 1 - together * (F(1, a) + F(1, b))
    if left <= 0:
        return None
    rest = left * b
    if number(rest) is None:
        return None

    def forward(v):
        done = sum((F(1, a) + F(1, b) for _ in range(together)), F(0))
        return done + v / b == 1

    return one(
        f"A can do a job in {a} days and B in {b} days. They work together for {together} days and then A leaves. "
        "How many more days does B need to finish?",
        rest,
        [
            (left * a, "left the work to A instead"),
            (F(b - together), "ignored the work A did"),
            (left * F(a * b, a + b), "kept both of them working"),
        ],
        f"Together they finish {fraction(1 - left)} of the job; B does the rest alone.",
        forward,
        days,
    )


@template("quant.work.efficiency.v1", "Time and work")
def efficiency(rng):
    k, t = rng.choice((2, 3, 4, 5)), rng.randrange(3, 60)
    slow = t * (k + 1)
    return one(
        f"P works {k} times as fast as Q. Working together they finish a job in {t} days. "
        "How many days would Q take alone?",
        slow,
        [(F(slow, k), "gave P's time"), (F(t * k), "left Q out of the team"), (F(t * 2), "treated them as equals")],
        f"Q does one part in {k + 1} of the work each day.",
        lambda v: t * (F(1, v) + F(k, v)) == 1,
        days,
    )


@template("quant.work.men_days.v1", "Time and work")
def men_days(rng):
    men, d, h = rng.randrange(6, 40), rng.randrange(6, 30), rng.choice((6, 8, 9, 10))
    more, h2 = rng.randrange(6, 60), rng.choice((6, 8, 9, 10))
    need = F(men * d * h, more * h2)
    if number(need) is None or men == more:
        return None
    return one(
        f"{men} workers working {h} hours a day finish a job in {d} days. How many days will {more} workers take "
        f"working {h2} hours a day?",
        need,
        [
            (F(more * h2 * d, men * h), "treated more workers as meaning more days"),
            (F(men * d, more), "ignored the change in hours"),
            (F(d), "ignored both changes"),
        ],
        f"The job is {men * d * h} worker-hours.",
        lambda v: more * h2 * v == men * h * d,
        days,
    )


@template("quant.work.wages.v1", "Time and work")
def wages(rng):
    a, b = rng.sample((6, 8, 10, 12, 15, 20, 24, 30), 2)
    unit = rng.randrange(2, 60) * 50
    share_a, share_b = F(1, a), F(1, b)
    g = math.lcm(a, b)
    total = unit * (g // a + g // b)
    mine = unit * (g // a)
    return one(
        f"A can do a job in {a} days and B in {b} days. They do it together and are paid Rs {total}. "
        "What is A's share?",
        mine,
        [
            (F(unit * (g // b)), "gave B's share"),
            (F(total, 2), "split the money equally"),
            (F(total * a, a + b), "shared in proportion to the days, not the work"),
        ],
        f"Pay follows work done, and their daily work is in the ratio {g // a}:{g // b}.",
        lambda v: v * share_b == (total - v) * share_a,
        rupees,
    )


@template("quant.work.three_pipes.v1", "Pipes and cisterns")
def three_pipes(rng):
    a, b, c = rng.sample((6, 8, 10, 12, 15, 18, 20, 24, 30, 36), 3)
    rate = F(1, a) + F(1, b) - F(1, c)
    if rate <= 0 or number(1 / rate) is None:
        return None
    return one(
        f"Two pipes fill a tank in {a} hours and {b} hours, and a third empties it in {c} hours. "
        "With all three open, how long does the empty tank take to fill?",
        1 / rate,
        [
            (1 / (F(1, a) + F(1, b)), "ignored the emptying pipe"),
            (1 / (F(1, a) + F(1, b) + F(1, c)), "added the emptying pipe as a third filler"),
            (F(a + b - c) if a + b > c else F(c), "combined the hours directly"),
        ],
        f"In one hour {fraction(rate) or number(rate)} of the tank fills.",
        lambda v: v / a + v / b - v / c == 1,
        hours,
    )


# ---- mensuration ------------------------------------------------------------------------------------------------
@template("quant.area.rectangle.v1", "Mensuration")
def rectangle(rng):
    a, b = rng.sample(range(2, 10), 2)
    if math.gcd(a, b) != 1:
        return None
    unit = rng.randrange(2, 25)
    length, width = max(a, b) * unit, min(a, b) * unit
    around = 2 * (length + width)
    return one(
        f"The sides of a rectangle are in the ratio {max(a, b)}:{min(a, b)} and its perimeter is {around} m. "
        "What is its area?",
        length * width,
        [
            (F(length * width * 4), "used the whole perimeter as length plus width"),
            (F(around * unit), "mixed up the sides"),
            (F(length * length), "squared the longer side"),
        ],
        f"The sides are {length} m and {width} m.",
        lambda v: any(
            x * y == v and x * min(a, b) == y * max(a, b) and 2 * (x + y) == around
            for x in range(1, around // 2)
            for y in [around // 2 - x]
        ),
        with_unit(" sq m"),
    )


@template("quant.area.path.v1", "Mensuration")
def path(rng):
    length, width, w = rng.randrange(15, 90), rng.randrange(10, 60), rng.randrange(1, 6)
    area = (length + 2 * w) * (width + 2 * w) - length * width

    def by_strips(v):
        long_strips = 2 * (length + 2 * w) * w
        short_strips = 2 * width * w
        return v == long_strips + short_strips

    return one(
        f"A path {w} m wide runs all around the outside of a {length} m by {width} m lawn. "
        "What is the area of the path?",
        area,
        [
            (F(2 * w * (length + width)), "left out the four corners"),
            (F((length + w) * (width + w) - length * width), "added the width on one side only"),
            (F((length + 2 * w) * (width + 2 * w)), "gave the area including the lawn"),
        ],
        f"Outer rectangle {length + 2 * w} by {width + 2 * w}, less the lawn.",
        by_strips,
        with_unit(" sq m"),
    )


@template("quant.volume.cubes.v1", "Mensuration")
def melted_cubes(rng):
    small, k = rng.randrange(1, 10), rng.randrange(2, 16)
    big = small * k

    def count(v):
        along = sum(1 for start in range(0, big, small))
        return v == along * along * along

    return one(
        f"A solid cube of side {big} cm is melted and recast into cubes of side {small} cm. "
        "How many small cubes are made?",
        k**3,
        [(F(k * k), "compared areas, not volumes"), (F(k), "compared sides"), (F(3 * k), "added the three directions")],
        f"{k} fit along each edge, so {k} x {k} x {k}.",
        count,
    )


@template("quant.volume.cylinder.v1", "Mensuration")
def cylinder(rng):
    r, h = rng.randrange(1, 12) * 7, rng.randrange(3, 40)
    volume = F(22, 7) * r * r * h
    return one(
        f"What is the volume of a cylinder of radius {r} cm and height {h} cm? Take pi as 22/7.",
        volume,
        [
            (F(2 * 22, 7) * r * h, "found the curved surface area"),
            (F(22, 7) * (2 * r) ** 2 * h, "used the diameter"),
            (volume / 3, "used the formula for a cone"),
        ],
        f"Base area {number(F(22, 7) * r * r)} sq cm times height {h} cm.",
        lambda v: v * 7 == 22 * r * r * h,
        with_unit(" cu cm"),
    )


@template("quant.area.side_change.v1", "Mensuration")
def side_change(rng):
    up, down = rng.randrange(10, 101, 5), rng.randrange(4, 41, 4)
    change = F((100 + up) * (100 - down), 100) - 100
    if change <= 0:
        return None
    side = rng.randrange(2, 30) * 10
    return one(
        f"The length of a {side} m square plot is increased by {up}% and its width reduced by {down}%. "
        "By what percentage does the area increase?",
        change,
        [
            (F(up - down), "subtracted the two percentages"),
            (F(up), "ignored the width"),
            (change + 100, "gave the new area as a share of the old"),
        ],
        f"The new area is {100 + up}% of {100 - down}% of the old.",
        lambda v: F(side * (100 + up), 100) * F(side * (100 - down), 100) == side * side * (1 + v / 100),
        percent,
    )


# ---- sequences --------------------------------------------------------------------------------------------------
@template("quant.series.ap_term.v1", "Progressions")
def ap_term(rng):
    first, step, n = rng.randrange(1, 40), rng.randrange(2, 15), rng.randrange(10, 60)
    term = first
    for _ in range(n - 1):
        term += step
    return one(
        f"An arithmetic progression starts {first}, {first + step}, {first + 2 * step}. What is its {ordinal(n)} term?",
        first + (n - 1) * step,
        [
            (F(first + n * step), "added one step too many"),
            (F(n * step), "forgot the first term"),
            (F(first + (n - 2) * step), "stopped a step early"),
        ],
        f"Start at {first} and add {step} a total of {n - 1} times.",
        lambda v: v == term,
    )


@template("quant.series.ap_sum.v1", "Progressions")
def ap_sum(rng):
    first, step, n = rng.randrange(1, 30), rng.randrange(1, 12), rng.randrange(8, 40)
    last = first + (n - 1) * step
    return one(
        f"What is the sum of the first {n} terms of the progression {first}, {first + step}, {first + 2 * step}?",
        F(n * (first + last), 2),
        [
            (F(n * last), "used the last term for every term"),
            (F(first + last), "added only the ends"),
            (F(n * (first + last + step), 2), "went one term too far"),
        ],
        f"The ends add to {first + last}, and there are {n} terms.",
        lambda v: v == sum(first + i * step for i in range(n)),
    )


@template("quant.series.gp_term.v1", "Progressions")
def gp_term(rng):
    first, ratio, n = rng.randrange(1, 15), rng.choice((2, 3, 4)), rng.randrange(5, 10)
    term = first
    for _ in range(n - 1):
        term *= ratio
    return one(
        f"A geometric progression starts {first}, {first * ratio}, {first * ratio**2}. What is its {ordinal(n)} term?",
        first * ratio ** (n - 1),
        [
            (F(first * ratio**n), "multiplied once too often"),
            (F(first * ratio * (n - 1)), "multiplied, not raised"),
            (F(first * ratio ** (n - 2)), "stopped a step early"),
        ],
        f"Multiply {first} by {ratio} a total of {n - 1} times.",
        lambda v: v == term,
    )


# ---- counting and chance ----------------------------------------------------------------------------------------
WORDS = (
    "BANANA",
    "LEVEL",
    "COFFEE",
    "PEPPER",
    "BALLOON",
    "MAMMAL",
    "SUCCESS",
    "COMMITTEE",
    "TOMORROW",
    "SETTEE",
    "TEPEE",
    "ASSASSIN",
    "INDIA",
    "KAYAK",
    "PAPAYA",
    "MIRROR",
    "BUTTER",
    "TATTOO",
)


@template("quant.counting.word.v1", "Permutations and combinations")
def word_arrangements(rng):
    word = rng.choice(WORDS)
    extra = rng.choice("XQZJ") if rng.random() < 0.75 else ""
    word += extra * rng.randrange(1, 3)
    if len(word) > 9:
        return None
    counts = {c: word.count(c) for c in set(word)}
    answer = math.factorial(len(word)) // math.prod(math.factorial(k) for k in counts.values())
    return one(
        f"In how many different ways can all the letters of {word} be arranged?",
        answer,
        [
            (F(math.factorial(len(word))), "ignored the repeated letters"),
            (F(math.factorial(len(counts))), "arranged each letter once"),
            (F(math.factorial(len(word)) // math.prod(counts.values())), "divided by the counts, not their factorials"),
        ],
        f"{len(word)}! divided by the factorial of each repeat count.",
        lambda v: v == len(set(itertools.permutations(word))),
    )


@template("quant.counting.handshakes.v1", "Permutations and combinations")
def handshakes(rng):
    n = rng.randrange(6, 160)
    total = n * (n - 1) // 2
    return one(
        f"At a meeting, every pair of people shakes hands exactly once, {total} handshakes in all. "
        "How many people are there?",
        n,
        [
            (F(n - 1), "stopped one person short"),
            (F(n + 1), "counted one person too many"),
            (F(math.isqrt(total)), "took the square root of the handshakes"),
        ],
        f"{n} x {n - 1} / 2 = {total}.",
        lambda v: sum(range(int(v))) == total,
    )


@template("quant.counting.grid_paths.v1", "Permutations and combinations")
def grid_paths(rng):
    right, up = rng.randrange(2, 17), rng.randrange(2, 10)

    def walk(v):
        ways = [1] * (right + 1)
        for _ in range(up):
            ways = list(itertools.accumulate(ways))
        return v == ways[-1]

    answer = math.comb(right + up, up)
    return one(
        f"A robot moves only one block right or one block up at a time. In how many ways can it reach a point "
        f"{right} blocks right and {up} blocks up?",
        answer,
        [
            (F(right * up), "multiplied the two distances"),
            (F(2 ** (right + up)), "allowed any move at every step"),
            (F(math.comb(right + up - 1, up)), "fixed the first move"),
        ],
        f"Choose which {up} of the {right + up} moves go up.",
        walk,
    )


@template("quant.counting.numbers.v1", "Permutations and combinations")
def digit_numbers(rng):
    digits = sorted(rng.sample(range(1, 10), rng.randrange(4, 8)))
    length = rng.randrange(2, min(4, len(digits) - 1) + 1)
    kind = rng.choice(("even", "odd"))
    want = 0 if kind == "even" else 1
    ends = [d for d in digits if d % 2 == want]
    if not ends:
        return None
    answer = len(ends) * math.perm(len(digits) - 1, length - 1)
    return one(
        f"How many {length}-digit {kind} numbers can be formed from the digits "
        f"{', '.join(map(str, digits))} without repeating a digit?",
        answer,
        [
            (F(math.perm(len(digits), length)), f"counted every number, not only the {kind} ones"),
            (F(len(ends) * len(digits) ** (length - 1)), "allowed digits to repeat"),
            (F(math.perm(len(digits) - 1, length - 1)), "allowed only one last digit"),
        ],
        f"{len(ends)} choices for the last digit, then arrange the rest.",
        lambda v: v == sum(p[-1] % 2 == want for p in itertools.permutations(digits, length)),
    )


@template("quant.chance.two_dice.v1", "Probability")
def two_dice(rng):
    total = rng.randrange(3, 12)
    kind = rng.choice(("exactly", "at least", "at most", "less than", "more than"))
    fits = {
        "exactly": lambda s: s == total,
        "at least": lambda s: s >= total,
        "at most": lambda s: s <= total,
        "less than": lambda s: s < total,
        "more than": lambda s: s > total,
    }[kind]
    colour = rng.choice((("red", "blue"), ("white", "black"), ("green", "yellow"), ("pink", "grey")))
    ways = sum(fits(a + b) for a in range(1, 7) for b in range(1, 7))
    if not 0 < ways < 36:
        return None
    answer = F(ways, 36)
    wrong = [(F(k, 36), "miscounted the pairs") for k in (ways + 1, ways - 1, ways + 6, ways - 6) if 0 < k < 36]
    wrong += [(1 - answer, "found the opposite event"), (F(ways, 12), "took twelve outcomes")]
    return [
        Draft(
            f"A {colour[0]} die and a {colour[1]} die are thrown together. "
            f"What is the probability that the total is {kind} {total}?",
            answer,
            wrong,
            f"{ways} of the 36 equally likely pairs fit.",
            lambda v: v == F(sum(fits(a + b) for a, b in itertools.product(range(1, 7), repeat=2)), 36),
            fraction,
        )
    ]


@template("quant.chance.at_least_one.v1", "Probability")
def at_least_one(rng):
    red, blue, drawn = rng.randrange(2, 9), rng.randrange(2, 9), rng.choice((2, 3))
    if blue < drawn:
        return None
    none = F(math.comb(blue, drawn), math.comb(red + blue, drawn))
    answer = 1 - none
    balls = [1] * red + [0] * blue
    wrong = [
        (none, "found the chance of none"),
        (F(red, red + blue), "drew only one ball"),
        (F(drawn * red, (red + blue) * drawn + 1), "added the chances"),
        (F(red, red + blue + drawn), "a slip"),
    ]
    return [
        Draft(
            f"A box has {red} red and {blue} blue balls. {drawn} are taken out together. What is the probability "
            "that at least one is red?",
            answer,
            wrong,
            f"1 minus the chance that all {drawn} are blue.",
            lambda v: v == F(sum(any(c) for c in itertools.combinations(balls, drawn)), math.comb(len(balls), drawn)),
            fraction,
        )
    ]


# ---- clocks and calendars ---------------------------------------------------------------------------------------
@template("quant.clock.angle.v1", "Clocks")
def clock_angle(rng):
    h, m = rng.randrange(1, 13), rng.randrange(0, 60, 2)
    angle = abs(F(30 * (h % 12) + F(m, 2)) - 6 * m)
    angle = min(angle, 360 - angle)
    if angle == 0:
        return None

    def by_ticks(v):
        hour = (F(h % 12) + F(m, 60)) / 12
        gap = abs(hour - F(m, 60)) % 1
        return v == min(gap, 1 - gap) * 360

    return one(
        f"What is the smaller angle between the hands of a clock at {h}:{m:02d}?",
        angle,
        [
            (F(abs(30 * (h % 12) - 6 * m)), "kept the hour hand fixed on the hour"),
            (360 - angle, "gave the reflex angle"),
            (angle + 6, "a minute out"),
        ],
        f"The hour hand is at {number(30 * (h % 12) + F(m, 2)) or 0} degrees and the minute hand at {6 * m}.",
        by_ticks,
        with_unit(" degrees"),
    )


@template("quant.calendar.weekday.v1", "Calendars")
def weekday(rng):
    start = dt.date(2024, 1, 1) + dt.timedelta(days=rng.randrange(1500))
    gap = rng.randrange(20, 400)
    names = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    answer = names[(start + dt.timedelta(days=gap)).weekday()]
    others = [n for n in names if n != answer]
    rng.shuffle(others)
    return one(
        f"{start.day} {start:%B %Y} is a {names[start.weekday()]}. What day of the week is it {gap} days later?",
        answer,
        [(n, "miscounted the odd days") for n in others],
        f"{gap} days is {gap // 7} weeks and {gap % 7} days.",
        lambda v: v == names[(start.weekday() + gap % 7) % 7],
        str,
    )


@template("quant.ages.ratio.v1", "Ages")
def age_ratio(rng):
    a, b = sorted(rng.sample(range(2, 12), 2))
    unit, ahead = rng.randrange(2, 9), rng.randrange(3, 16)
    young, old = a * unit, b * unit
    later = F(young + ahead, old + ahead)
    return one(
        f"The ages of two sisters are in the ratio {a}:{b}. After {ahead} years the ratio will be "
        f"{later.numerator}:{later.denominator}. How old is the younger sister now?",
        young,
        [
            (F(old), "gave the older sister's age"),
            (F(young + ahead), "gave her age later"),
            (F(a * ahead), "used the years as one ratio part"),
        ],
        f"One part is {unit} years: the sisters are {young} and {old}.",
        lambda v: F(v + ahead, v * b / a + ahead) == later,
        years,
    )
