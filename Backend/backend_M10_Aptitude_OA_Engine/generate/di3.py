"""Data interpretation, third set. Each dataset is a table of rows by columns; it asks five questions drawn from the
kinds below, so datasets differ in what they ask as well as in what they are about. Every answer is read back from the
table that is shown."""

from __future__ import annotations

import itertools
from fractions import Fraction as F

from .core import Draft, number, template, with_unit
from .di import _ratio, _ratio_draft, _unique_top

percent = with_unit("%")


class Table:
    def __init__(self, data):
        self.data = data
        self.cols = data["columns"][1:]
        self.rows = [row[0] for row in data["rows"]]
        self.head = data["columns"][0].lower()

    def at(self, row, col):
        """Read from the table as shown, which is what every check uses."""
        return self.data["rows"][self.rows.index(row)][1 + self.cols.index(col)]

    def column(self, col):
        return {r: self.at(r, col) for r in self.rows}

    def total(self, row):
        return sum(self.at(row, c) for c in self.cols)

    def draft(self, stem, answer, wrong, explain, check, show=number):
        wrong = [(v if isinstance(v, str) else F(v), why) for v, why in wrong]
        return Draft(stem, answer if isinstance(answer, str) else F(answer), wrong, explain, check, show, self.data)


# ---- question kinds ---------------------------------------------------------------------------------------------
def column_total(rng, t):
    c = rng.choice(t.cols)
    total = sum(t.column(c).values())
    return t.draft(
        f"What is the total of the '{c}' column?",
        total,
        [
            (total - t.at(t.rows[-1], c), "left out a row"),
            (t.total(t.rows[0]), "added along a row"),
            (total + t.at(t.rows[0], c), "counted a row twice"),
        ],
        f"Add every figure under {c}.",
        lambda x: x == sum(row[1 + t.cols.index(c)] for row in t.data["rows"]),
    )


def column_gap(rng, t):
    c = rng.choice(t.cols)
    values = t.column(c)
    gap = max(values.values()) - min(values.values())
    if gap == 0:
        return None
    return t.draft(
        f"In '{c}', by how much does the largest figure exceed the smallest?",
        gap,
        [
            (max(values.values()), "gave the largest"),
            (min(values.values()), "gave the smallest"),
            (max(values.values()) + min(values.values()), "added them"),
        ],
        f"{max(values.values())} less {min(values.values())}.",
        lambda x: min(values.values()) + x == max(values.values()),
    )


def share_of_column(rng, t):
    c = rng.choice(t.cols)
    total = sum(t.column(c).values())
    good = [r for r in t.rows if number(F(t.at(r, c) * 100, total))]
    if not good:
        return None
    r = rng.choice(good)
    share = F(t.at(r, c) * 100, total)
    return t.draft(
        f"What percentage of the '{c}' total belongs to {r}?",
        share,
        [
            (F(t.at(r, c)), "gave the figure itself"),
            (100 - share, "gave everyone else's share"),
            (F(t.at(r, c) * 100, total - t.at(r, c)), f"compared {r} with the rest"),
        ],
        f"{t.at(r, c)} out of {total}.",
        lambda x: total * x == t.at(r, c) * 100,
        percent,
    )


def row_ratio(rng, t):
    a, b = rng.sample(t.cols, 2)
    r = rng.choice(t.rows)
    x, y = t.at(r, a), t.at(r, b)
    if x == y:
        return None
    return _ratio_draft(
        f"For {r}, what is the ratio of '{a}' to '{b}'?",
        x,
        y,
        [(t.total(r), y), (sum(t.column(a).values()), sum(t.column(b).values()))],
        f"{x} to {y} reduces to {_ratio(F(x, y))}.",
        t.data,
    )


def best_row(rng, t):
    c = rng.choice(t.cols)
    values = t.column(c)
    top = _unique_top(values)
    if top is None:
        return None
    return t.draft(
        f"Which {t.head} has the highest figure under '{c}'?",
        top,
        [(r, "read the wrong row or column") for r in t.rows if r != top],
        f"{top} has {values[top]}.",
        lambda x: all(values[x] > values[r] for r in t.rows if r != x),
        str,
    )


def above_average(rng, t):
    c = rng.choice(t.cols)
    values = t.column(c)
    mean = F(sum(values.values()), len(values))
    count = sum(v > mean for v in values.values())
    return t.draft(
        f"In the '{c}' column, how many figures are above the column's average?",
        count,
        [
            (len(values) - count, "counted those at or below the average"),
            (count + 1, "included one too many"),
            (len(values), "counted every row"),
            (count - 1, "missed one"),
        ],
        f"The average is {number(mean) or f'{float(mean):.2f}'}.",
        lambda x: x == len([v for v in values.values() if v * len(values) > sum(values.values())]),
    )


def combined_share(rng, t):
    c = rng.choice(t.cols)
    total = sum(t.column(c).values())
    pairs = [p for p in itertools.combinations(t.rows, 2) if number(F((t.at(p[0], c) + t.at(p[1], c)) * 100, total))]
    if not pairs:
        return None
    a, b = rng.choice(pairs)
    both = t.at(a, c) + t.at(b, c)
    return t.draft(
        f"What percentage of the '{c}' total do {a} and {b} make together?",
        F(both * 100, total),
        [
            (F(both), "gave the sum itself"),
            (100 - F(both * 100, total), "gave the others' share"),
            (F(t.at(a, c) * 100, total), f"counted {a} only"),
        ],
        f"{both} out of {total}.",
        lambda x: total * x == both * 100,
        percent,
    )


def row_difference(rng, t):
    """How far one column exceeds another along a row: profit, shortfall, increase, as the columns make it."""
    a, b = rng.sample(t.cols, 2)
    good = [r for r in t.rows if t.at(r, a) > t.at(r, b)]
    if not good:
        return None
    r = rng.choice(good)
    gap = t.at(r, a) - t.at(r, b)
    return t.draft(
        f"For {r}, by how much does '{a}' exceed '{b}'?",
        gap,
        [(t.at(r, a) + t.at(r, b), "added them"), (t.at(r, a), f"gave '{a}' alone"), (t.at(r, b), f"gave '{b}' alone")],
        f"{t.at(r, a)} less {t.at(r, b)}.",
        lambda x: t.at(r, b) + x == t.at(r, a),
    )


def row_percent_of(rng, t):
    a, b = rng.sample(t.cols, 2)
    good = [r for r in t.rows if number(F(t.at(r, a) * 100, t.at(r, b)))]
    if not good:
        return None
    r = rng.choice(good)
    share = F(t.at(r, a) * 100, t.at(r, b))
    return t.draft(
        f"For {r}, '{a}' is what percentage of '{b}'?",
        share,
        [
            (
                F(t.at(r, b) * 100, t.at(r, a)) if number(F(t.at(r, b) * 100, t.at(r, a))) else share + 10,
                "divided the wrong way round",
            ),
            (abs(100 - share), "gave the difference from 100%"),
            (F(t.at(r, a)), "gave the figure itself"),
        ],
        f"{t.at(r, a)} out of {t.at(r, b)}.",
        lambda x: t.at(r, b) * x == t.at(r, a) * 100,
        percent,
    )


def column_average(rng, t):
    c = rng.choice(t.cols)
    values = list(t.column(c).values())
    mean = F(sum(values), len(values))
    return t.draft(
        f"What is the average of the '{c}' column?",
        mean,
        [
            (F(sum(values)), "gave the total"),
            (F(max(values) + min(values), 2), "averaged the extremes"),
            (F(sum(values), len(values) + 1), "divided by the wrong count"),
        ],
        f"The {len(values)} figures add to {sum(values)}.",
        lambda x: x * len(values) == sum(values),
    )


# ---- datasets ---------------------------------------------------------------------------------------------------
def _build(rng, title, unit, head, names, cols, ranges, kinds):
    """`ranges` gives (low, high, step) per column."""
    rows = [[n, *[rng.randrange(lo, hi + 1, step) for lo, hi, step in ranges]] for n in names]
    table = Table({"title": title, "unit": unit, "columns": [head, *cols], "rows": rows, "chart": "bar"})
    drafts = [kind(rng, table) for kind in kinds]
    return None if any(d is None for d in drafts) else drafts


def _dataset(template_id, topic, title, unit, head, names, count, cols, ranges, kinds):
    @template(template_id, f"Data interpretation: {topic}", parts=5)
    def build(rng):
        return _build(rng, title, unit, head, rng.sample(names, count), cols, ranges, kinds)

    return build


_dataset(
    "di.company.accounts.v1",
    "income and spending",
    "Income and spending of five firms",
    "Rs lakh",
    "Firm",
    ["Apex", "Birch", "Crest", "Delta", "Ember", "Flint", "Grove"],
    5,
    ["Income", "Spending"],
    [(300, 900, 20), (100, 500, 20)],
    [row_difference, column_total, row_percent_of, best_row, row_ratio],
)
_dataset(
    "di.exam.results.v1",
    "exam results",
    "Students registered and passed",
    "students",
    "College",
    ["North", "South", "East", "West", "Central", "Lake"],
    4,
    ["Registered", "Passed"],
    [(400, 900, 20), (100, 400, 20)],
    [row_percent_of, column_gap, share_of_column, above_average, row_difference],
)
_dataset(
    "di.farm.crops.v1",
    "crop output",
    "Output of a district's crops",
    "thousand tonnes",
    "Crop",
    ["rice", "wheat", "maize", "cotton", "pulses", "millet"],
    4,
    ["2023", "2024"],
    [(100, 600, 20), (100, 600, 20)],
    [column_total, row_difference, share_of_column, row_ratio, column_gap],
)
_dataset(
    "di.shop.stock.v1",
    "stock",
    "Items received and sold by a store",
    "items",
    "Item",
    ["shoes", "shirts", "belts", "caps", "bags", "socks"],
    5,
    ["Received", "Sold"],
    [(300, 700, 10), (50, 300, 10)],
    [row_difference, column_average, row_percent_of, best_row, combined_share],
)
_dataset(
    "di.hostel.expense.v1",
    "hostel costs",
    "Monthly costs of four hostels",
    "Rs thousand",
    "Hostel",
    ["Ganga", "Yamuna", "Kaveri", "Godavari", "Narmada"],
    4,
    ["Food", "Power", "Staff"],
    [(100, 400, 10), (30, 120, 10), (60, 200, 10)],
    [column_total, row_ratio, share_of_column, best_row, column_gap],
)
_dataset(
    "di.airline.passengers.v1",
    "passengers",
    "Passengers carried on five routes",
    "thousand passengers",
    "Route",
    ["Delhi", "Mumbai", "Kochi", "Pune", "Jaipur", "Patna", "Surat"],
    5,
    ["January", "June"],
    [(50, 450, 10), (50, 450, 10)],
    [column_total, column_gap, combined_share, above_average, row_ratio],
)
_dataset(
    "di.sports.medals.v1",
    "medals",
    "Medals won at a college meet",
    "medals",
    "House",
    ["Red", "Blue", "Green", "Yellow", "White"],
    4,
    ["Gold", "Silver", "Bronze"],
    [(4, 24, 1), (4, 24, 1), (4, 24, 1)],
    [column_total, row_ratio, best_row, above_average, row_difference],
)
_dataset(
    "di.water.usage.v1",
    "water use",
    "Water used by four blocks",
    "kilolitres",
    "Block",
    ["A", "B", "C", "D", "E", "F"],
    4,
    ["Summer", "Monsoon", "Winter"],
    [(200, 600, 20), (100, 300, 20), (100, 400, 20)],
    [share_of_column, column_average, row_difference, row_ratio, best_row],
)
_dataset(
    "di.website.visits.v1",
    "website visits",
    "Visits and sign-ups by campaign",
    "people",
    "Campaign",
    ["email", "search", "social", "video", "poster", "radio"],
    5,
    ["Visits", "Sign-ups"],
    [(500, 2000, 100), (50, 400, 10)],
    [row_percent_of, column_total, best_row, share_of_column, column_gap],
)
_dataset(
    "di.canteen.sales.v1",
    "canteen sales",
    "Plates sold in a canteen",
    "plates",
    "Dish",
    ["idli", "dosa", "rice", "noodles", "puri", "upma"],
    4,
    ["Morning", "Noon", "Evening"],
    [(40, 300, 10), (40, 300, 10), (40, 300, 10)],
    [column_total, combined_share, row_difference, above_average, row_ratio],
)
_dataset(
    "di.bank.accounts.v1",
    "bank accounts",
    "Accounts opened and closed by branch",
    "accounts",
    "Branch",
    ["Anna Nagar", "Beach Road", "Civil Lines", "Dock", "East Gate"],
    4,
    ["Opened", "Closed"],
    [(300, 900, 20), (40, 280, 20)],
    [row_difference, column_average, row_percent_of, column_gap, share_of_column],
)
_dataset(
    "di.city.rainfall.v1",
    "rainfall",
    "Rainfall in five cities",
    "mm",
    "City",
    ["Agra", "Bhopal", "Cuttack", "Dehradun", "Erode", "Guntur"],
    5,
    ["July", "August"],
    [(100, 500, 10), (100, 500, 10)],
    [column_average, best_row, above_average, column_gap, row_ratio],
)
_dataset(
    "di.project.hours.v1",
    "project hours",
    "Hours planned and spent on tasks",
    "hours",
    "Task",
    ["design", "coding", "testing", "writing", "review", "setup"],
    5,
    ["Planned", "Spent"],
    [(40, 200, 5), (40, 240, 5)],
    [column_total, row_percent_of, column_gap, combined_share, best_row],
)
_dataset(
    "di.clinic.visits.v1",
    "clinic visits",
    "Patients seen by department",
    "patients",
    "Department",
    ["dental", "eye", "skin", "general", "bone", "child"],
    4,
    ["Week 1", "Week 2", "Week 3"],
    [(30, 200, 5), (30, 200, 5), (30, 200, 5)],
    [column_average, share_of_column, row_difference, best_row, above_average],
)
_dataset(
    "di.energy.sources.v1",
    "energy",
    "Power generated by source",
    "units",
    "Source",
    ["solar", "wind", "hydro", "gas", "coal", "biomass"],
    5,
    ["2022", "2024"],
    [(100, 800, 20), (100, 800, 20)],
    [combined_share, column_total, row_percent_of, row_difference, column_gap],
)
_dataset(
    "di.courses.fees.v1",
    "course fees",
    "Fee and seats of five courses",
    "per student and seats",
    "Course",
    ["welding", "tailoring", "typing", "baking", "wiring", "painting"],
    5,
    ["Fee (Rs)", "Seats"],
    [(2000, 9000, 500), (20, 80, 5)],
    [column_average, best_row, column_gap, above_average, share_of_column],
)
_dataset(
    "di.team.runs.v1",
    "cricket",
    "Runs scored by batters in three matches",
    "runs",
    "Batter",
    ["Iyer", "Khan", "Das", "Nair", "Roy", "Singh"],
    4,
    ["Match 1", "Match 2", "Match 3"],
    [(10, 120, 2), (10, 120, 2), (10, 120, 2)],
    [column_total, row_difference, row_ratio, best_row, combined_share],
)
