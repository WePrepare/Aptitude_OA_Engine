"""Data interpretation: a made-up dataset and five questions on it. The numbers are shown as a chart and as a table
(spec Trap 6), and every question is answered from those numbers alone."""
from __future__ import annotations

import itertools
from fractions import Fraction as F

from .core import Draft, number, template, with_unit

rupees = with_unit("", before="Rs ")
percent = with_unit("%")
degrees = with_unit(" degrees")


def _ratio(value: F) -> str:
    return f"{value.numerator}:{value.denominator}"


def _ratio_draft(stem, a, b, others, explain, data):
    answer = _ratio(F(a, b))
    wrong = [(_ratio(F(b, a)), "wrote the ratio the other way round")]
    wrong += [(_ratio(F(x, y)), "read the wrong figures") for x, y in others]
    wrong += [(_ratio(F(a + step, b)), "a slip in the arithmetic") for step in (b, 2 * b, 3 * b)]
    return Draft(stem, answer, wrong, explain, lambda v: F(*map(int, v.split(":"))) == F(a, b), str, data)


def _unique_top(values: dict):
    top = max(values.values())
    winners = [k for k, v in values.items() if v == top]
    return winners[0] if len(winners) == 1 else None


@template("di.sales.yearly.v1", "Data interpretation: sales", parts=5)
def sales(rng):
    products = rng.sample(["pens", "bags", "lamps", "chairs", "fans", "clocks", "kettles", "bottles"], 4)
    start = rng.randrange(2018, 2023)
    years = [str(start + i) for i in range(4)]
    sold = {p: {y: rng.randrange(100, 601, 20) for y in years} for p in products}
    data = {"title": f"Units sold by a shop, {years[0]} to {years[-1]}", "unit": "units",
            "columns": ["Product", *years], "rows": [[p, *[sold[p][y] for y in years]] for p in products],
            "chart": "bar"}

    rises = [(p, a, b) for p in products for a, b in itertools.combinations(years, 2)
             if sold[p][b] > sold[p][a] and number(F((sold[p][b] - sold[p][a]) * 100, sold[p][a]))]
    totals = {y: sum(sold[p][y] for p in products) for y in years}
    best = _unique_top(totals)
    if not rises or best is None:
        return None

    p0 = rng.choice(products)
    total = sum(sold[p0].values())
    q1 = Draft(f"How many {p0} were sold in all the years shown?", total,
               [(total - sold[p0][years[-1]], "left out a year"), (totals[years[0]], "added a year down, not a row"),
                (total + sold[p0][years[0]], "counted a year twice")],
               f"Add the row for {p0}: {total}.", lambda v: v == sum(sold[p0].values()), number, data)

    p, a, b = rng.choice(rises)
    old, new = sold[p][a], sold[p][b]
    rise = F((new - old) * 100, old)
    q2 = Draft(f"By what percentage did sales of {p} rise from {a} to {b}?", rise,
               [(F((new - old) * 100, new), "divided by the new figure instead of the old one"),
                (F(new - old), "gave the rise in units"), (F(new * 100, old), "forgot to take away the old 100%")],
               f"The rise is {new - old} on {old}, which is {number(rise)}%.",
               lambda v: old + old * v / 100 == new, percent, data)

    year = rng.choice(years)
    mean = F(totals[year], len(products))
    q3 = Draft(f"What was the average number sold per product in {year}?", mean,
               [(F(totals[year]), "gave the total"), (F(totals[year], len(years) + 1), "divided by the wrong count"),
                (F(sum(sorted(sold[q][year] for q in products)[1:3]), 2), "gave the middle value")],
               f"The {len(products)} figures for {year} add to {totals[year]}, an average of {number(mean)}.",
               lambda v: v * len(products) == totals[year], number, data)

    q4 = Draft("In which year were total sales the highest?", best,
               [(y, "did not add up every product") for y in years if y != best],
               f"The yearly totals are {', '.join(f'{y}: {totals[y]}' for y in years)}.",
               lambda v: all(totals[v] > totals[y] for y in years if y != v), str, data)

    x, z = rng.sample(products, 2)
    ya, yb = rng.choice(years), rng.choice(years)
    if sold[x][ya] == sold[z][yb]:
        return None
    q5 = _ratio_draft(f"What is the ratio of {x} sold in {ya} to {z} sold in {yb}?", sold[x][ya], sold[z][yb],
                      [(sold[x][yb], sold[z][ya]), (sold[x][ya], sold[x][yb])],
                      f"{sold[x][ya]} to {sold[z][yb]} reduces to {_ratio(F(sold[x][ya], sold[z][yb]))}.", data)
    return [q1, q2, q3, q4, q5]


@template("di.placement.departments.v1", "Data interpretation: placements", parts=5)
def placement(rng):
    departments = rng.sample(["CSE", "ECE", "EEE", "Mechanical", "Civil", "Chemical", "IT", "AI"], 5)
    appeared = {d: rng.choice((80, 100, 120, 160, 200, 240, 250, 300, 400)) for d in departments}
    placed = {d: rng.randrange(appeared[d] * 3 // 10, appeared[d] * 9 // 10, 5) for d in departments}
    data = {"title": "Campus placement by department", "unit": "students",
            "columns": ["Department", "Appeared", "Placed"],
            "rows": [[d, appeared[d], placed[d]] for d in departments], "chart": "bar"}

    rate = {d: F(placed[d], appeared[d]) for d in departments}
    best = _unique_top(rate)
    exact = [d for d in departments if number(rate[d] * 100)]
    left = {d: appeared[d] - placed[d] for d in departments}
    pairs = [(a, b) for a, b in itertools.permutations(departments, 2) if left[a] > left[b]]
    if best is None or not exact or not pairs:
        return None

    q1 = Draft("Which department placed the highest share of the students who appeared?", best,
               [(d, "compared the numbers placed, not the share") for d in
                sorted((d for d in departments if d != best), key=lambda d: -placed[d])],
               f"{best} placed {placed[best]} of {appeared[best]}, the highest share.",
               lambda v: all(rate[v] > rate[d] for d in departments if d != v), str, data)

    total = sum(placed.values())
    q2 = Draft("How many students were placed in all?", total,
               [(sum(appeared.values()), "added the students who appeared"),
                (total - placed[departments[-1]], "left out a department"), (total + 10, "a slip in the addition")],
               f"The Placed column adds to {total}.", lambda v: v == sum(placed.values()), number, data)

    d = rng.choice(exact)
    q3 = Draft(f"What percentage of the {d} students who appeared were placed?", rate[d] * 100,
               [(100 - rate[d] * 100, "gave the share not placed"), (F(placed[d]), "gave the number placed"),
                (F(placed[d] * 100, total), "took the share of all placed students")],
               f"{placed[d]} of {appeared[d]} is {number(rate[d] * 100)}%.",
               lambda v: appeared[d] * v == placed[d] * 100, percent, data)

    a, b = rng.choice(pairs)
    q4 = Draft(f"How many more {a} students than {b} students were left unplaced?", left[a] - left[b],
               [(abs(placed[a] - placed[b]), "compared the students placed"),
                (abs(appeared[a] - appeared[b]), "compared the students who appeared"),
                (left[a], f"gave all of {a}'s unplaced students")],
               f"Unplaced: {a} {left[a]}, {b} {left[b]}. The difference is {left[a] - left[b]}.",
               lambda v: placed[a] + (left[b] + v) == appeared[a], number, data)

    x, z = rng.sample(departments, 2)
    if placed[x] == placed[z]:
        return None
    q5 = _ratio_draft(f"What is the ratio of students placed from {x} to those placed from {z}?", placed[x], placed[z],
                      [(appeared[x], appeared[z]), (left[x], left[z])],
                      f"{placed[x]} to {placed[z]} reduces to {_ratio(F(placed[x], placed[z]))}.", data)
    return [q1, q2, q3, q4, q5]


@template("di.budget.shares.v1", "Data interpretation: budget", parts=5)
def budget(rng):
    heads = rng.sample(["rent", "food", "travel", "books", "fees", "internet", "health", "phone"], 5)
    cuts = sorted(rng.sample(range(1, 20), 4))
    if max(b - a for a, b in zip([0, *cuts], [*cuts, 20], strict=True)) > 8:     # no head over 40%
        return None
    shares = dict(zip(heads, [5 * (b - a) for a, b in zip([0, *cuts], [*cuts, 20], strict=True)], strict=True))
    total = rng.randrange(20_000, 100_001, 2_000)
    amount = {h: F(total * shares[h], 100) for h in heads}
    data = {"title": f"Monthly budget of Rs {total}", "unit": "% of the total", "columns": ["Head", "Share (%)"],
            "rows": [[h, shares[h]] for h in heads], "chart": "pie"}
    ordered = [(a, b) for a, b in itertools.permutations(heads, 2) if shares[a] > shares[b]]
    if not ordered:
        return None

    h = rng.choice(heads)
    q1 = Draft(f"How much is spent on {h}?", amount[h],
               [(F(shares[h] * 1000), "read the percentage as thousands"),
                (F(total) - amount[h], "gave what is spent on everything else"), (amount[h] * 2, "doubled it")],
               f"{shares[h]}% of Rs {total} is Rs {number(amount[h])}.",
               lambda v: v * 100 == total * shares[h], rupees, data)

    a, b = rng.choice(ordered)
    q2 = Draft(f"How much more is spent on {a} than on {b}?", amount[a] - amount[b],
               [(amount[a] + amount[b], "added instead of subtracting"), (amount[a], f"gave the whole of {a}"),
                (amount[b], f"gave the whole of {b}")],
               f"The shares differ by {shares[a] - shares[b]}%, which is Rs {number(amount[a] - amount[b])}.",
               lambda v: amount[b] + v == amount[a], rupees, data)

    c, d = rng.sample(heads, 2)
    both = amount[c] + amount[d]
    q3 = Draft(f"How much is spent on {c} and {d} together?", both,
               [(abs(amount[c] - amount[d]), "subtracted instead of adding"),
                (F(total) - both, "gave what is left over"), (amount[c], f"counted {c} only")],
               f"Together they take {shares[c] + shares[d]}%: Rs {number(both)}.",
               lambda v: v * 100 == total * (shares[c] + shares[d]), rupees, data)

    e = rng.choice(heads)
    angle = F(shares[e] * 18, 5)
    q4 = Draft(f"What angle does {e} take in the pie chart?", angle,
               [(F(shares[e]), "gave the percentage as the angle"), (angle * 2, "used 720 degrees for the circle"),
                (angle / 2, "used a half circle")],
               f"{shares[e]}% of 360 degrees is {number(angle)} degrees.",
               lambda v: v * 100 == shares[e] * 360, degrees, data)

    f = rng.choice(heads)
    up = rng.choice((10, 20, 25, 50))
    new = total + amount[f] * up / 100
    q5 = Draft(f"If spending on {f} rises by {up}% and nothing else changes, what is the new total?", new,
               [(F(total * (100 + up), 100), "raised the whole budget"), (amount[f] * (100 + up) / 100,
                f"gave the new figure for {f} only"), (F(total) + up * 100, "added the percentage as rupees")],
               f"{f} goes up by Rs {number(new - total)}, so the total is Rs {number(new)}.",
               lambda v: v - total == amount[f] * up / 100, rupees, data)
    return [q1, q2, q3, q4, q5]
