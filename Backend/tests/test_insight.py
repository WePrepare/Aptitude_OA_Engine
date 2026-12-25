"""Where the marks went (spec §6.6–6.8; FR-10.13, 10.14, 10.15). The numbers in these tests are worked by hand."""
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from backend_M10_Aptitude_OA_Engine import bank, config, insight
from backend_M10_Aptitude_OA_Engine.app import app
from backend_M10_Aptitude_OA_Engine.router import get_now
from backend_M10_Aptitude_OA_Engine.scoring import SectionSpec

NO_PENALTY = SectionSpec("s", question_count=6, duration_s=600, marks_correct=1, marks_wrong=0.0)
PENALTY = SectionSpec("s", question_count=6, duration_s=600, marks_correct=1, marks_wrong=-0.25)


def q(index, topic, outcome, seconds=None):
    return {"index": index, "topic": topic, "outcome": outcome, "time_ms": None if seconds is None else seconds * 1000}


# Median of the four times is 25 s. Question 2 is wrong after eight times that.
SECTION = [q(0, "A", "right", 20), q(1, "A", "right", 30), q(2, "B", "wrong", 200), q(3, "B", "blank", 10),
           q(4, "A", "unreached"), q(5, "B", "unreached")]


def test_a_time_sink_is_wrong_and_over_two_and_a_half_times_the_median():
    got = insight.analyse(NO_PENALTY, SECTION, {})
    assert got["time_sinks"] == [2]
    assert got["time"] == {"spent_ms": 260_000, "allowed_ms": 600_000, "on_wrong_ms": 200_000, "median_ms": 25_000,
                           "unreached": 2}


def test_the_counterfactual_spends_the_recovered_time_on_what_was_not_reached():
    # Overall 2 of 3 right gives (2+1)/(3+2) = 0.6. Topic A: (2+0.6)/3 = 0.867. Topic B: (0+0.6)/2 = 0.3.
    got = insight.analyse(NO_PENALTY, SECTION, {})["counterfactual"]
    assert got == {"recovered_ms": 200_000, "extra_questions": 2, "marks": 2, "expected_marks": 3.2}


def test_skipping_a_time_sink_also_saves_its_penalty():
    # The questions it buys could be got wrong too: 1.75 + 0.25 + (0.867 - 0.133/4) + (0.3 - 0.7/4) = 2.96.
    got = insight.analyse(PENALTY, SECTION, {})["counterfactual"]
    assert got["marks"] == 1.75 and got["expected_marks"] == 3.0


def test_each_skip_decision_is_judged():
    calls = {c["index"]: c["call"] for c in insight.analyse(NO_PENALTY, SECTION, {})["skip_calls"]}
    assert calls == {0: "good_solve", 2: "should_skip", 3: "good_skip"}


def test_a_topic_the_student_has_done_well_before_makes_leaving_it_a_bad_skip():
    # (0 + 9 + 0.6) / (1 + 10 + 1) = 0.8
    calls = {c["index"]: c["call"] for c in insight.analyse(NO_PENALTY, SECTION, {"B": (9, 10)})["skip_calls"]}
    assert calls[3] == "bad_skip"


def test_a_topic_never_answered_is_not_one_you_usually_get():
    """21 Dec live run, #93: a first session, three right elsewhere, a blank on an unseen topic, and
    "Left blank, on a topic you usually get"."""
    first = [q(0, "A", "right", 20), q(1, "A", "right", 20), q(2, "A", "right", 20), q(3, "C", "blank", 5)]
    calls = {c["index"]: c["call"] for c in insight.analyse(NO_PENALTY, first, {})["skip_calls"]}
    assert calls.get(3) != "bad_skip"
    known = {c["index"]: c["call"] for c in insight.analyse(NO_PENALTY, first, {"C": (4, 4)})["skip_calls"]}
    assert known.get(3) == "bad_skip", "with a record on C it is"


def test_the_time_a_question_takes_counts_answers_only():
    """21 Dec live run, #93: 51 s over three answers read "about 5 s a question" with blanks counted."""
    from backend_M10_Aptitude_OA_Engine.scoring import Response, median_time_ms

    answers = [Response("a", "x", 17_000), Response("b", "y", 17_000), Response("c", "z", 17_000)]
    blanks = [Response(f"n{i}", None, 0) for i in range(7)]
    assert median_time_ms(answers + blanks) == 17_000


def test_topics_are_placed_by_accuracy_and_speed():
    got = {t["topic"]: t for t in insight.analyse(NO_PENALTY, SECTION, {})["topics"]}
    assert got["A"] == {"topic": "A", "right": 2, "answered": 2, "median_ms": 25_000, "quadrant": "fast_right"}
    assert got["B"]["quadrant"] == "slow_wrong" and got["B"]["answered"] == 1


def test_topics_close_to_the_usual_time_are_not_called_slow():
    # 6.6 s and 7.0 s both read as "7 s". The section's median is 6.6 s: a topic a hair above it is not slow.
    near = [q(0, "A", "right", 6.6), q(1, "B", "right", 7.0), q(2, "C", "right", 6.6),
            q(3, "D", "right", 6.6), q(4, "E", "right", 7.0)]
    got = {t["topic"]: t["quadrant"] for t in insight.analyse(NO_PENALTY, near, {})["topics"]}
    assert set(got.values()) == {"fast_right"}


def test_a_topic_well_over_the_usual_time_is_still_slow():
    far = [q(0, "A", "right", 6), q(1, "B", "right", 6), q(2, "C", "right", 6), q(3, "D", "right", 12)]
    got = {t["topic"]: t["quadrant"] for t in insight.analyse(NO_PENALTY, far, {})["topics"]}
    assert got["D"] == "slow_right" and got["A"] == "fast_right"


@pytest.mark.parametrize("questions", [
    [],
    [q(0, "A", "unreached"), q(1, "A", "unreached")],
    [q(0, "A", "blank", 5)],
    [q(0, "A", "held", 5)],
    [q(0, "A", "wrong", 50)],
])
def test_a_thin_section_still_analyses(questions):
    got = insight.analyse(NO_PENALTY, questions, {})
    assert got["counterfactual"] is None and got["time_sinks"] == []


def test_guessing_advice_follows_the_marking():
    free = insight.analyse(NO_PENALTY, SECTION, {})["guessing"]
    assert free["blind_ev"] == 0.25 and "3 blank or not reached" in free["advice"]
    priced = insight.analyse(PENALTY, SECTION, {})["guessing"]
    assert priced["blind_ev"] == 0.0625 and priced["one_ruled_out_ev"] == pytest.approx(0.1667)
    harsh = SectionSpec("s", question_count=6, duration_s=600, marks_correct=1, marks_wrong=-0.5)
    assert "loses" in insight.analyse(harsh, SECTION, {})["guessing"]["advice"]


@pytest.mark.parametrize("cohort", [[], [50.0] * 99])
def test_under_a_hundred_students_the_percentile_is_an_estimate_and_says_so(cohort):
    got = insight.percentile(70, cohort)
    assert got["basis"] == "estimate" and 1 <= got["value"] <= 99
    assert "not with real students" in got["note"]
    assert insight.percentile(90, cohort)["value"] > got["value"] > insight.percentile(30, cohort)["value"]


@pytest.mark.parametrize(
    ("value", "band"),
    [(99, "in the top tenth"), (90, "in the top tenth"), (80, "in the top quarter"), (60, "in the upper half"),
     (30, "in the lower half"), (10, "in the bottom quarter")],
)
def test_an_estimate_is_given_as_a_place_not_a_number(value, band):
    assert insight._band(value) == band


def test_only_an_estimate_carries_a_band():
    assert "band" in insight.percentile(70, [])
    assert "band" not in insight.percentile(70, [50.0] * 60 + [70.0] * 20 + [90.0] * 20)


def test_from_a_hundred_students_it_is_measured_against_them():
    got = insight.percentile(70, [50.0] * 60 + [70.0] * 20 + [90.0] * 20)
    assert got["value"] == 70 and got["basis"] == "cohort" and "100 other students" in got["note"]
    assert insight.percentile(100, [0.0] * 100)["value"] == 99


# ---- through the API ------------------------------------------------------------------------------------------------
T0 = datetime(2026, 11, 16, 10, 0, 0, tzinfo=UTC)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    monkeypatch.setattr(config, "ALLOW_SAMPLE", True)
    monkeypatch.setattr(config, "UNLOCK_AT", None)
    now = {"t": T0}
    app.dependency_overrides[get_now] = lambda: now["t"]
    with TestClient(app) as c:
        c.now = now
        yield c
    app.dependency_overrides.pop(get_now, None)


def sit(client, who, answers, pattern="quant_practice"):
    """Sits one section as `who`; answers(n) says whether question n is answered rightly (True) or left blank."""
    headers = {"X-Role": "student", "X-Candidate-Id": who}
    aid = client.post("/v1/oa/attempts", json={"candidate_id": who, "pattern_id": pattern},
                      headers=headers).json()["attempt_id"]
    view = client.post(f"/v1/oa/attempts/{aid}/sections/0/start", headers=headers).json()
    n = 0
    while view["next_question"]:
        item_id = view["next_question"]["id"]
        client.now["t"] += timedelta(seconds=5)
        chosen = bank.items_for([item_id])[item_id]["key"] if answers(n) else None
        view = client.post(f"/v1/oa/attempts/{aid}/responses", headers=headers,
                           json={"section": 0, "item_id": item_id, "chosen": chosen}).json()
        n += 1
    client.post(f"/v1/oa/attempts/{aid}/sections/0/submit", headers=headers)
    return client.get(f"/v1/oa/attempts/{aid}/analysis", headers=headers).json()["sections"][0]


def test_a_section_comes_back_with_its_analysis_and_an_estimated_percentile(client):
    s = sit(client, "insight-one", lambda n: n < 7)
    assert s["insight"]["topics"] and s["insight"]["time"]["allowed_ms"] == 600_000
    assert s["percentile"]["basis"] == "estimate"


def test_nothing_answered_gets_no_percentile(client):
    s = sit(client, "insight-two", lambda n: False)
    assert s["percentile"] is None and s["insight"]["topics"] == []


def test_the_sample_try_out_gets_no_percentile(client, tmp_path):
    from pathlib import Path
    real = Path(__file__).resolve().parents[2] / "data" / "verbal" / "sample_items.json"
    (tmp_path / "sample_items.json").write_bytes(real.read_bytes())
    assert sit(client, "insight-three", lambda n: True, "sample_try")["percentile"] is None


def test_earlier_attempts_inform_the_skip_calls(client, monkeypatch):
    # The same questions every sitting, and a record of two on each topic: "a topic you usually get" needs two
    # answers on it (insight.USUALLY_AFTER). Drawn afresh each sitting, the blanks' topics were often new ones,
    # and the test passed or failed with the draw.
    drawn = bank.select_for
    monkeypatch.setattr(bank, "select_for", lambda pattern, seed, **kw: drawn(pattern, "same-sitting", **kw))
    for _ in range(insight.USUALLY_AFTER):
        sit(client, "insight-four", lambda n: True)
    s = sit(client, "insight-four", lambda n: n == 0)
    assert "bad_skip" in {c["call"] for c in s["insight"]["skip_calls"]}


def test_enough_other_students_make_it_a_cohort_percentile(client, monkeypatch):
    monkeypatch.setattr(insight, "COHORT_MIN", 2)
    sit(client, "cohort-a", lambda n: n < 2, "di_practice")
    sit(client, "cohort-b", lambda n: n < 4, "di_practice")
    got = sit(client, "cohort-c", lambda n: True, "di_practice")["percentile"]
    assert got["basis"] == "cohort" and got["value"] >= 80      # other tests' students are in the cohort too


def test_the_question_file_is_read_once_until_it_changes(tmp_path, monkeypatch):
    """The results page asks for the bank for every student it compares with: from disk, that was most of a second."""
    import json
    import os

    from backend_M10_Aptitude_OA_Engine import bank

    item = {"id": "v.1", "stem": "s", "options": {"A": "x", "B": "y"}, "topic": "Error spotting",
            "key": {"label": "A", "basis": "reviewer", "confidence": "high", "status": "verified", "note": ""}}
    file, reads, real = tmp_path / "items.json", [], bank.json.loads
    file.write_text(json.dumps([item]), encoding="utf-8")
    monkeypatch.setattr(bank.json, "loads", lambda text: reads.append(1) or real(text))
    assert [bank.items_for(["v.1"], data=tmp_path)["v.1"]["key"] for _ in range(20)] == ["A"] * 20
    assert len(reads) == 1
    before = bank.keys_version(tmp_path)
    file.write_text(json.dumps([item | {"key": item["key"] | {"label": "B"}}]), encoding="utf-8")
    os.utime(file, ns=(1, 1))
    assert bank.items_for(["v.1"], data=tmp_path)["v.1"]["key"] == "B", "a corrected key counts at once"
    assert bank.keys_version(tmp_path) != before


def test_a_blind_guess_is_worth_what_the_options_make_it(client, monkeypatch):
    """Most verbal questions have five options; the page said a guess was worth 0.25 there (25 Dec)."""
    from pathlib import Path
    monkeypatch.setattr(config, "DATA", Path(__file__).resolve().parents[2] / "data" / "verbal")
    guessing = {p: sit(client, f"insight-guess-{p}", lambda n: True, p)["insight"]["guessing"]
                for p in ("verbal_practice", "quant_practice")}
    assert guessing["verbal_practice"]["blind_ev"] == 0.2 and guessing["quant_practice"]["blind_ev"] == 0.25
