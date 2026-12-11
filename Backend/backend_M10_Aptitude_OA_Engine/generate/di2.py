"""More data-interpretation sets (FR-10.9). Each dataset is a table of rows by two or three columns; the five
questions are read off it, and each answer is checked against the figures shown."""

from __future__ import annotations

import itertools
from fractions import Fraction as F

from .core import Draft, number, template, with_unit
from .di import _ratio, _ratio_draft, _unique_top

percent = with_unit("%")


def _table_set(rng, title, unit, head, rows, cols, low, high, step, thing):
    """Five questions on a rows-by-columns table: a row total, a column average, a percentage change between the first
    and last column, the row with the largest total, and a ratio."""
    v = {r: {c: rng.randrange(low, high + 1, step) for c in cols} for r in rows}
    data = {
        "title": title,
        "unit": unit,
        "columns": [head, *cols],
        "rows": [[r, *[v[r][c] for c in cols]] for r in rows],
        "chart": "bar",
    }
    totals = {r: sum(v[r].values()) for r in rows}
    best = _unique_top(totals)
    first, last = cols[0], cols[-1]
    changed = [r for r in rows if v[r][last] > v[r][first] and number(F((v[r][last] - v[r][first]) * 100, v[r][first]))]
    if best is None or not changed:
        return None

    r0 = rng.choice(rows)
    q1 = Draft(
        f"What is the total {thing} for {r0} across {', '.join(cols)}?",
        F(totals[r0]),
        [
            (F(totals[r0] - v[r0][last]), "left out a column"),
            (F(sum(v[r][first] for r in rows)), "added down a column"),
            (F(totals[r0] + v[r0][first]), "counted a column twice"),
        ],
        f"Add the row for {r0}.",
        lambda x: x - sum(data["rows"][rows.index(r0)][1:]) == 0,
        number,
        data,
    )

    c0 = rng.choice(cols)
    column = [v[r][c0] for r in rows]
    mean = F(sum(column), len(rows))
    q2 = Draft(
        f"What is the average {thing} per {head.lower()} in {c0}?",
        mean,
        [
            (F(sum(column)), "gave the total"),
            (F(max(column) + min(column), 2), "averaged the largest and smallest"),
            (F(sum(column), len(rows) + 1), "divided by the wrong count"),
        ],
        f"The {len(rows)} figures for {c0} add to {sum(column)}.",
        lambda x: x * len(rows) == sum(row[1 + cols.index(c0)] for row in data["rows"]),
        number,
        data,
    )

    r1 = rng.choice(changed)
    old, new = v[r1][first], v[r1][last]
    rise = F((new - old) * 100, old)
    q3 = Draft(
        f"By what percentage did the figure for {r1} rise from {first} to {last}?",
        rise,
        [
            (F((new - old) * 100, new), "divided by the later figure"),
            (F(new - old), "gave the rise in units"),
            (F(new * 100, old), "forgot to take away 100%"),
        ],
        f"A rise of {new - old} on {old}.",
        lambda x: old * (100 + x) == new * 100,
        percent,
        data,
    )

    q4 = Draft(
        f"Which {head.lower()} has the highest total across all the columns?",
        best,
        [(r, "did not add every column") for r in rows if r != best],
        "The totals are " + ", ".join(f"{r}: {totals[r]}" for r in rows) + ".",
        lambda x: all(totals[x] > totals[r] for r in rows if r != x),
        str,
        data,
    )

    a, b = rng.sample(rows, 2)
    ca = rng.choice(cols)
    if v[a][ca] == v[b][ca]:
        return None
    q5 = _ratio_draft(
        f"In {ca}, what is the ratio of the figure for {a} to that for {b}?",
        v[a][ca],
        v[b][ca],
        [(totals[a], totals[b]), (v[a][first], v[a][last])],
        f"{v[a][ca]} to {v[b][ca]} reduces to {_ratio(F(v[a][ca], v[b][ca]))}.",
        data,
    )
    return [q1, q2, q3, q4, q5]


def _years(rng, n=3):
    start = rng.randrange(2019, 2024)
    return [str(start + i) for i in range(n)]


@template("di.production.factories.v1", "Data interpretation: production", parts=5)
def production(rng):
    cols = _years(rng)
    return _table_set(
        rng,
        "Units made by each factory",
        "thousand units",
        "Factory",
        rng.sample(["Pune", "Chennai", "Indore", "Surat", "Mysuru", "Nashik"], 4),
        cols,
        40,
        480,
        10,
        "production",
    )


@template("di.marks.students.v1", "Data interpretation: marks", parts=5)
def marks(rng):
    return _table_set(
        rng,
        "Marks out of 100 in three tests",
        "marks",
        "Student",
        rng.sample(["Asha", "Bharat", "Chitra", "Dev", "Esha", "Farid", "Gita"], 4),
        ["Test 1", "Test 2", "Test 3"],
        30,
        98,
        2,
        "marks",
    )


@template("di.enrolment.courses.v1", "Data interpretation: enrolment", parts=5)
def enrolment(rng):
    cols = _years(rng)
    return _table_set(
        rng,
        "Students enrolled by course",
        "students",
        "Course",
        rng.sample(["Python", "Java", "Design", "Cloud", "Data", "Security"], 4),
        cols,
        40,
        400,
        5,
        "enrolment",
    )


@template("di.library.books.v1", "Data interpretation: library", parts=5)
def library(rng):
    return _table_set(
        rng,
        "Books issued by a library, by term",
        "books",
        "Section",
        rng.sample(["Fiction", "Science", "History", "Law", "Maths", "Arts"], 4),
        ["Term 1", "Term 2", "Term 3"],
        100,
        900,
        20,
        "number of books issued",
    )


@template("di.transport.modes.v1", "Data interpretation: transport", parts=5)
def transport(rng):
    modes = rng.sample(["bus", "metro", "cycle", "car", "walking", "scooter", "train"], 5)
    cuts = sorted(rng.sample(range(1, 25), 4))
    gaps = [b - a for a, b in zip([0, *cuts], [*cuts, 25], strict=True)]
    if max(gaps) > 10:
        return None
    share = dict(zip(modes, [4 * g for g in gaps], strict=True))
    total = rng.randrange(8, 80) * 100
    people = {m: total * share[m] // 100 for m in modes}
    data = {
        "title": f"How {total} students travel to college",
        "unit": "% of students",
        "columns": ["Mode", "Share (%)"],
        "rows": [[m, share[m]] for m in modes],
        "chart": "pie",
    }
    pairs = [(a, b) for a, b in itertools.permutations(modes, 2) if share[a] > share[b]]
    top = _unique_top(share)
    if not pairs or top is None:
        return None

    m = rng.choice(modes)
    q1 = Draft(
        f"How many students travel by {m}?",
        F(people[m]),
        [
            (F(share[m]), "gave the percentage"),
            (F(total - people[m]), "gave everyone else"),
            (F(share[m] * 10), "took the total as 1000"),
        ],
        f"{share[m]}% of {total}.",
        lambda x: x * 100 == share[m] * total,
        number,
        data,
    )
    a, b = rng.choice(pairs)
    q2 = Draft(
        f"How many more students travel by {a} than by {b}?",
        F(people[a] - people[b]),
        [
            (F(share[a] - share[b]), "gave the gap in percentage points"),
            (F(people[a] + people[b]), "added them"),
            (F(people[a]), f"gave all of {a}"),
        ],
        f"{share[a] - share[b]}% of {total}.",
        lambda x: x * 100 == (share[a] - share[b]) * total,
        number,
        data,
    )
    q3 = Draft(
        "Which is the most common way of travelling?",
        top,
        [(m, "misread the chart") for m in modes if m != top],
        f"{top} has the largest share, {share[top]}%.",
        lambda x: all(share[x] > share[m] for m in modes if m != x),
        str,
        data,
    )
    c = rng.choice(modes)
    angle = F(share[c] * 18, 5)
    q4 = Draft(
        f"What angle does {c} take in the pie chart?",
        angle,
        [(F(share[c]), "gave the percentage"), (angle * 2, "used 720 degrees"), (angle / 2, "used a half circle")],
        f"{share[c]}% of 360 degrees.",
        lambda x: x * 100 == share[c] * 360,
        with_unit(" degrees"),
        data,
    )
    d, e = rng.sample(modes, 2)
    if share[d] == share[e]:
        return None
    q5 = _ratio_draft(
        f"What is the ratio of students travelling by {d} to those travelling by {e}?",
        people[d],
        people[e],
        [(share[d], 100), (people[d], total)],
        f"{share[d]} to {share[e]} reduces to {_ratio(F(share[d], share[e]))}.",
        data,
    )
    return [q1, q2, q3, q4, q5]
