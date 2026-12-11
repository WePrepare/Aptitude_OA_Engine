"""Generated questions through the API: open without a bank, no key before the end, reviewed with their working, and
pulled by template when one is wrong (EC-10.8)."""
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend_M10_Aptitude_OA_Engine import bank, config
from backend_M10_Aptitude_OA_Engine.app import app
from backend_M10_Aptitude_OA_Engine.generate import core
from backend_M10_Aptitude_OA_Engine.router import get_now

REAL = Path(__file__).resolve().parents[2] / "data" / "verbal"
RIYA = "riya-0001"
T0 = datetime(2026, 11, 16, 10, 0, 0, tzinfo=UTC)
HEADERS = {"X-Role": "student", "X-Candidate-Id": RIYA}
SHOWN_DURING_A_SECTION = {"kind", "unit", "index", "id", "stem", "options", "sample", "draft", "data"}


@pytest.fixture()
def clock():
    now = {"t": T0}
    app.dependency_overrides[get_now] = lambda: now["t"]
    yield now
    app.dependency_overrides.pop(get_now, None)


@pytest.fixture()
def data(tmp_path, monkeypatch):
    """An empty data folder: nothing but what is generated."""
    monkeypatch.setattr(config, "DATA", tmp_path)
    monkeypatch.setattr(config, "ALLOW_SAMPLE", True)
    monkeypatch.setattr(config, "UNLOCK_AT", None)
    return tmp_path


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def listing(client):
    return {x["id"]: x for x in client.get("/v1/oa/patterns", headers=HEADERS).json()}


def begin(client, pattern):
    made = client.post("/v1/oa/attempts", json={"candidate_id": RIYA, "pattern_id": pattern}, headers=HEADERS)
    assert made.status_code == 201, made.text
    aid = made.json()["attempt_id"]
    return aid, client.post(f"/v1/oa/attempts/{aid}/sections/0/start", headers=HEADERS).json()


def play(client, pattern, clock, pick):
    """Answers every question with pick(item) and returns (attempt id, the questions as they were shown)."""
    aid, view = begin(client, pattern)
    shown, seconds = [], 0
    while view["next_question"]:
        q = view["next_question"]
        shown.append(q)
        seconds += 5
        clock["t"] = T0 + timedelta(seconds=seconds)
        chosen = pick(bank.items_for([q["id"]])[q["id"]])
        view = client.post(f"/v1/oa/attempts/{aid}/responses", headers=HEADERS,
                           json={"section": 0, "item_id": q["id"], "chosen": chosen}).json()
    client.post(f"/v1/oa/attempts/{aid}/sections/0/submit", headers=HEADERS)
    return aid, shown


def review(client, aid):
    got = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=HEADERS)
    assert got.status_code == 200, got.text
    return got.json()["sections"][0]


def right(item):
    return item["key"]


def wrong(item):
    return next(letter for letter in item["options"] if letter != item["key"])


def test_generated_areas_are_open_with_no_bank_at_all(client, data):
    got = listing(client)
    assert list(got) == ["verbal_practice", "logical_practice", "quant_practice", "di_practice", "sample_try",
                         "full_practice", "tcs_nqt_foundation_2027"]
    for area in ("logical_practice", "quant_practice", "di_practice"):
        assert got[area]["locked"] is False and got[area]["built"] is True


@pytest.mark.gate
@pytest.mark.parametrize("pattern", ["quant_practice", "logical_practice", "di_practice"])
def test_no_key_working_or_trap_is_sent_before_the_section_ends(client, data, clock, pattern):
    _, shown = play(client, pattern, clock, right)
    assert len(shown) == 10 and len({q["id"] for q in shown}) == 10
    assert all(set(q) == SHOWN_DURING_A_SECTION for q in shown)


def test_a_quantitative_section_is_marked_and_reviewed_with_its_working(client, data, clock):
    aid, _ = play(client, "quant_practice", clock, right)
    s = review(client, aid)
    assert s["score"]["marks"] == 10 and s["score"]["max_marks"] == 10
    assert all(q["explanation"] and q["mistake"] is None and q["draft"] is False for q in s["questions"])


def test_a_wrong_answer_is_told_which_mistake_it_matches(client, data, clock):
    aid, _ = play(client, "quant_practice", clock, wrong)
    for q in review(client, aid)["questions"]:
        assert q["mistake"] == core.make(q["id"])["traps"][q["chosen"]]


def test_a_data_section_shows_two_datasets_during_and_after(client, data, clock):
    aid, shown = play(client, "di_practice", clock, right)
    assert len({q["id"].rsplit(":", 1)[0] for q in shown}) == 2
    assert all(q["data"]["rows"] and q["data"]["columns"] for q in shown)
    assert [q["data"] for q in review(client, aid)["questions"]] == [q["data"] for q in shown]


def test_logical_mixes_the_bank_with_generated_puzzles(client, data, clock, monkeypatch):
    monkeypatch.setattr(config, "DATA", REAL)
    _, shown = play(client, "logical_practice", clock, right)
    made = [q for q in shown if q["id"].startswith("gen:")]
    assert len(made) == 7 and len(shown) - len(made) == 3
    assert len({core.template_of(q["id"]) for q in made}) == 7


@pytest.mark.gate
def test_a_pulled_template_leaves_both_the_score_and_the_maximum(client, data, clock):
    aid, shown = play(client, "quant_practice", clock, right)
    pulled = core.template_of(shown[0]["id"])
    (data / "quarantine.json").write_text(json.dumps([pulled]), encoding="utf-8")
    s = review(client, aid)
    assert s["score"]["marks"] == 9 and s["score"]["max_marks"] == 9
    held = s["questions"][0]
    assert held["under_review"] is True and held["stem"]
    assert held["correct_key"] is None and held["explanation"] is None and held["mistake"] is None


@pytest.mark.gate
def test_a_pulled_template_is_not_served_again(client, data, clock):
    pulled = core.templates_in("quant")[:3]
    (data / "quarantine.json").write_text(json.dumps(pulled), encoding="utf-8")
    _, shown = play(client, "quant_practice", clock, right)
    assert not {core.template_of(q["id"]) for q in shown} & set(pulled)


def test_pulling_every_template_of_an_area_locks_it(client, data):
    (data / "quarantine.json").write_text(json.dumps(core.templates_in("di")), encoding="utf-8")
    assert listing(client)["di_practice"]["locked"] is True
    got = client.post("/v1/oa/attempts", json={"candidate_id": RIYA, "pattern_id": "di_practice"}, headers=HEADERS)
    assert got.status_code == 423
