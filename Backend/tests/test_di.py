"""FR-10.9: data-interpretation sets. Each answer is recomputed here from the question's words and the data the student
is shown, and from nothing else."""
import re
from fractions import Fraction as F

import pytest

from backend_M10_Aptitude_OA_Engine.generate import core

KINDS = ["di.sales.yearly.v1", "di.placement.departments.v1", "di.budget.shares.v1"]


def sets(template_id, seeds=range(100)):
    return [[core.make(i) for i in core.item_ids(template_id, s)] for s in seeds]


def number(text):
    return F(re.search(r"\d+(\.\d+)?", text).group(0))


def check(item):
    stem, data, got = item["stem"], item["data"], item["options"][item["key"]]
    head = data["columns"]
    rows = {row[0]: dict(zip(head[1:], row[1:], strict=True)) for row in data["rows"]}
    if m := re.fullmatch(r"How many (.+) were sold in all the years shown\?", stem):
        return number(got) == sum(rows[m[1]].values())
    if m := re.fullmatch(r"By what percentage did sales of (.+) rise from (\d+) to (\d+)\?", stem):
        old, new = rows[m[1]][m[2]], rows[m[1]][m[3]]
        return number(got) == F((new - old) * 100, old)
    if m := re.fullmatch(r"What was the average number sold per product in (\d+)\?", stem):
        return number(got) == F(sum(r[m[1]] for r in rows.values()), len(rows))
    if stem == "In which year were total sales the highest?":
        totals = {year: sum(r[year] for r in rows.values()) for year in head[1:]}
        return [y for y, t in totals.items() if t == max(totals.values())] == [got]
    if m := re.fullmatch(r"What is the ratio of (.+) sold in (\d+) to (.+) sold in (\d+)\?", stem):
        a, b = (int(x) for x in got.split(":"))
        return F(a, b) == F(rows[m[1]][m[2]], rows[m[3]][m[4]])
    if stem == "Which department placed the highest share of the students who appeared?":
        rate = {d: F(r["Placed"], r["Appeared"]) for d, r in rows.items()}
        return [d for d, v in rate.items() if v == max(rate.values())] == [got]
    if stem == "How many students were placed in all?":
        return number(got) == sum(r["Placed"] for r in rows.values())
    if m := re.fullmatch(r"What percentage of the (.+) students who appeared were placed\?", stem):
        return number(got) == F(rows[m[1]]["Placed"] * 100, rows[m[1]]["Appeared"])
    if m := re.fullmatch(r"How many more (.+) students than (.+) students were left unplaced\?", stem):
        left = {d: r["Appeared"] - r["Placed"] for d, r in rows.items()}
        return number(got) == left[m[1]] - left[m[2]]
    if m := re.fullmatch(r"What is the ratio of students placed from (.+) to those placed from (.+)\?", stem):
        a, b = (int(x) for x in got.split(":"))
        return F(a, b) == F(rows[m[1]]["Placed"], rows[m[2]]["Placed"])
    total = number(re.search(r"Rs (\d+)", data["title"]).group(0))
    share = {k: r[head[1]] for k, r in rows.items()}
    assert sum(share.values()) == 100
    if m := re.fullmatch(r"How much is spent on (.+) and (.+) together\?", stem):
        return number(got) == total * (share[m[1]] + share[m[2]]) / 100
    if m := re.fullmatch(r"How much is spent on (.+)\?", stem):
        return number(got) == total * share[m[1]] / 100
    if m := re.fullmatch(r"How much more is spent on (.+) than on (.+)\?", stem):
        return number(got) == total * (share[m[1]] - share[m[2]]) / 100
    if m := re.fullmatch(r"What angle does (.+) take in the pie chart\?", stem):
        return number(got) == F(share[m[1]] * 360, 100)
    if m := re.fullmatch(r"If spending on (.+) rises by (\d+)% and nothing else changes, what is the new total\?", stem):
        return number(got) == total + total * share[m[1]] / 100 * int(m[2]) / 100
    raise AssertionError(f"no check for: {stem}")


@pytest.mark.gate
@pytest.mark.parametrize("template_id", KINDS)
def test_every_answer_follows_from_the_data_shown(template_id):
    for questions in sets(template_id):
        assert len(questions) == 5
        assert len({str(q["data"]) for q in questions}) == 1, "a set asks about one dataset"
        assert len({q["stem"] for q in questions}) == 5
        data = questions[0]["data"]
        assert data["chart"] in ("bar", "pie") and data["title"] and data["unit"]
        assert all(len(row) == len(data["columns"]) for row in data["rows"])
        for item in questions:
            assert check(item), (item["stem"], item["options"][item["key"]], data)


def test_a_section_takes_whole_sets():
    ids = core.ids_for("di", 10, "attempt:0")
    assert len(ids) == 10 and [i.rsplit(":", 1)[1] for i in ids] == list("0123401234")
    assert len({i.rsplit(":", 1)[0] for i in ids}) == 2
