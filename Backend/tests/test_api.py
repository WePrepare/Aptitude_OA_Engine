"""The practice flow through the API: server clock, one-way answers, lock-in, timer submit, review, and who may ask."""
import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from ai_core.testing import assert_refuses_strangers
from fastapi.testclient import TestClient

from backend_M10_Aptitude_OA_Engine import bank, coding, config
from backend_M10_Aptitude_OA_Engine.app import app
from backend_M10_Aptitude_OA_Engine.patterns import PATTERNS
from backend_M10_Aptitude_OA_Engine.router import get_now

REAL_DATA = Path(__file__).resolve().parents[2] / "data" / "verbal"
RIYA, ASHA = "riya-0001", "asha-0002"
T0 = datetime(2026, 11, 16, 10, 0, 0, tzinfo=UTC)
SAMPLE_KEYS = {s["id"]: s["key"] for s in json.loads((REAL_DATA / "sample_items.json").read_text(encoding="utf-8"))}


def student(cid):
    return {"X-Role": "student", "X-Candidate-Id": cid}


class Clock:
    now = T0

    def at(self, seconds: float) -> None:
        self.now = T0 + timedelta(seconds=seconds)


@pytest.fixture()
def clock():
    c = Clock()
    app.dependency_overrides[get_now] = lambda: c.now
    yield c
    app.dependency_overrides.pop(get_now, None)


@pytest.fixture()
def data(tmp_path, monkeypatch):
    """A private data folder holding only the sample questions, so no test depends on the real bank."""
    shutil.copy(REAL_DATA / "sample_items.json", tmp_path / "sample_items.json")
    monkeypatch.setattr(config, "DATA", tmp_path)
    monkeypatch.setattr(config, "ALLOW_SAMPLE", True)
    monkeypatch.setattr(config, "UNLOCK_AT", None)
    return tmp_path


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def begin(client, cid=RIYA, pattern="sample_try"):
    r = client.post("/v1/oa/attempts", json={"candidate_id": cid, "pattern_id": pattern}, headers=student(cid))
    assert r.status_code == 201, r.text
    return r.json()["attempt_id"]


def start(client, aid, cid=RIYA):
    r = client.post(f"/v1/oa/attempts/{aid}/sections/0/start", headers=student(cid))
    assert r.status_code == 200, r.text
    return r.json()


def answer(client, aid, item_id, chosen, cid=RIYA):
    return client.post(f"/v1/oa/attempts/{aid}/responses", headers=student(cid),
                       json={"section": 0, "item_id": item_id, "chosen": chosen})


def play(client, aid, picker, clock=None, step=10, cid=RIYA):
    """Answers every question in order with picker(item) -> letter or None."""
    view = start(client, aid, cid)
    secs = 0
    while view["next_question"]:
        q = view["next_question"]
        secs += step
        if clock:
            clock.at(secs)
        r = answer(client, aid, q["id"], picker(q), cid)
        assert r.status_code == 201, r.text
        view = r.json()
    return view


def right(q):
    return SAMPLE_KEYS[q["id"]]


def wrong(q):
    return "A" if SAMPLE_KEYS[q["id"]] != "A" else "B"


# ---- patterns, and who may ask ---------------------------------------------------------------------------------------
def test_the_aptitude_page_lists_every_area_and_what_is_locked_and_why(client, data):
    got = {x["id"]: x for x in client.get("/v1/oa/patterns", headers=student(RIYA)).json()}
    assert list(got) == ["verbal_practice", "logical_practice", "quant_practice", "di_practice", "sample_try", "full_practice",
                         "tcs_nqt_foundation_2027"]
    verbal = got["verbal_practice"]                                       # no data in this test folder: locked
    assert verbal["locked"] is True and verbal["ready"] == 0 and verbal["needed"] == 10
    assert "0 of 10 ready" in verbal["locked_reason"]
    for area in ("logical_practice", "quant_practice", "di_practice"):    # these are made in code
        assert got[area]["locked"] is False
    sample = got["sample_try"]
    assert sample["locked"] is False and "not from the real question bank" in sample["source_note"]


def test_the_marking_is_stated_and_no_cutoff_is_invented(client, data):
    got = {x["id"]: x for x in client.get("/v1/oa/patterns", headers=student(RIYA)).json()}
    s = got["verbal_practice"]["sections"][0]
    assert (s["question_count"], s["duration_s"], s["marks_correct"], s["marks_wrong"]) == (10, 600, 1, 0)
    assert s["cutoff_pct"] is None and s["cutoff_source"] is None and "not a company" in got["verbal_practice"]["source_note"]


@pytest.mark.gate
def test_only_the_student_can_start_an_attempt_and_only_they_can_read_it(client, data, clock):
    other = {"candidate_id": RIYA, "pattern_id": "sample_try"}
    assert client.post("/v1/oa/attempts", json=other, headers=student(ASHA)).status_code == 403
    assert client.post("/v1/oa/attempts", json=other).status_code in (401, 403)
    aid = begin(client)
    for path in (f"/v1/oa/attempts/{aid}/state", f"/v1/oa/attempts/{aid}/analysis"):
        assert client.get(path, headers=student(ASHA)).status_code == 403
    assert client.post(f"/v1/oa/attempts/{aid}/sections/0/start", headers=student(ASHA)).status_code == 403
    assert answer(client, aid, "sample.1", "B", cid=ASHA).status_code == 403
    assert client.get(f"/v1/oa/attempts/{uuid4()}/state", headers=student(RIYA)).status_code == 404


@pytest.mark.gate
def test_the_shared_stranger_check_passes(client, data):
    assert_refuses_strangers(client, app)


def test_every_route_is_under_the_oa_noun_or_is_meta():
    own = {p for p in app.openapi()["paths"] if p.startswith("/v1/") and p != "/v1/deps"}   # /v1/deps: every module
    assert own and all(p.startswith("/v1/oa/") or p == "/v1/oa" for p in own)


# ---- the clock -----------------------------------------------------------------------------------------------------------
def test_starting_a_section_sets_the_servers_end_time_and_serves_the_first_question_without_its_key(client, data, clock):
    view = start(client, begin(client))
    assert view["ends_at"] == (T0 + timedelta(seconds=600)).isoformat() and view["remaining_ms"] == 600_000
    assert view["total"] == 10 and view["answered"] == 0
    q = view["next_question"]
    assert q["index"] == 0 and set(q["options"]) == {"A", "B", "C", "D"} and q["sample"] is True
    assert "key" not in json.dumps(view).lower().replace("keyboard", "")


def test_ec_10_1_a_refresh_resumes_with_the_true_time_left_and_the_same_question(client, data, clock):
    aid = begin(client)
    first = start(client, aid)
    clock.at(130)
    again = start(client, aid)
    assert again["remaining_ms"] == 470_000 and again["next_question"]["id"] == first["next_question"]["id"]
    assert again["ends_at"] == first["ends_at"]                                  # starting again never restarts the clock
    state = client.get(f"/v1/oa/attempts/{aid}/state", headers=student(RIYA)).json()
    assert state["sections"][0]["remaining_ms"] == 470_000


def test_ec_10_14_an_answer_two_seconds_late_counts_and_one_later_does_not(client, data, clock):
    aid = begin(client)
    q = start(client, aid)["next_question"]
    clock.at(601.5)
    assert answer(client, aid, q["id"], "A").status_code == 201
    q2 = client.get(f"/v1/oa/attempts/{aid}/state", headers=student(RIYA)).json()
    assert q2["sections"][0]["status"] == "submitted" and q2["sections"][0]["submitted_by"] == "timer"
    clock.at(700)
    late = answer(client, aid, "sample.99", "A")
    assert late.status_code in (404, 409)


def test_ec_10_3_a_section_left_running_is_submitted_by_the_timer_and_the_analysis_is_ready(client, data, clock):
    aid = begin(client)
    start(client, aid)
    clock.at(5000)                                            # the laptop slept for over an hour
    got = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student(RIYA))
    assert got.status_code == 200 and got.json()["sections"][0]["submitted_by"] == "timer"


# ---- answering ------------------------------------------------------------------------------------------------------------
def test_questions_are_answered_in_order_and_an_answer_is_locked_in(client, data, clock):
    aid = begin(client)
    view = start(client, aid)
    q0 = view["next_question"]["id"]
    ids = [i for i in SAMPLE_KEYS if i != q0]
    assert answer(client, aid, ids[0], "A").status_code == 409                  # cannot jump ahead
    first = answer(client, aid, q0, "B")
    assert first.status_code == 201 and first.json()["answered"] == 1
    again = answer(client, aid, q0, "C")                                         # cannot change it
    assert again.status_code == 200 and again.json()["created"] is False and again.json()["answered"] == 1
    assert answer(client, aid, "not-an-item", "A").status_code == 404
    bad = answer(client, aid, first.json()["next_question"]["id"], "Z")
    assert bad.status_code == 422


def test_the_time_a_question_took_is_measured_by_the_server(client, data, clock):
    aid = begin(client)
    q = start(client, aid)["next_question"]
    clock.at(7)
    assert answer(client, aid, q["id"], "A").status_code == 201
    clock.at(20)
    submitted = client.post(f"/v1/oa/attempts/{aid}/sections/0/submit", headers=student(RIYA))
    assert submitted.status_code == 200
    qs = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student(RIYA)).json()["sections"][0]["questions"]
    assert qs[0]["time_spent_ms"] == 7000


def test_a_client_cannot_report_its_own_time(client, data, clock):
    aid = begin(client)
    q = start(client, aid)["next_question"]
    r = client.post(f"/v1/oa/attempts/{aid}/responses", headers=student(RIYA),
                    json={"section": 0, "item_id": q["id"], "chosen": "A", "time_spent_ms": 1})
    assert r.status_code == 201                                                  # extra field ignored, not trusted


# ---- review ---------------------------------------------------------------------------------------------------------------
def test_answers_are_shown_only_after_the_section_ends(client, data, clock):
    aid = begin(client)
    start(client, aid)
    refused = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student(RIYA))
    assert refused.status_code == 409 and "once a section has ended" in refused.json()["detail"]


def test_a_perfect_run_scores_ten_of_ten_and_the_review_shows_the_right_answers(client, data, clock):
    aid = begin(client)
    play(client, aid, right, clock)
    client.post(f"/v1/oa/attempts/{aid}/sections/0/submit", headers=student(RIYA))
    got = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student(RIYA)).json()
    s = got["sections"][0]
    assert (s["score"]["marks"], s["score"]["max_marks"], s["score"]["correct"], s["score"]["percent"]) == (10, 10, 10, 100)
    assert all(q["correct"] is True and q["correct_key"] == SAMPLE_KEYS[q["id"]] for q in s["questions"])
    assert got["uses_sample_items"] is True and "sample questions" in got["notice"]
    assert s["skill_graph"]["written"] is False


def test_wrong_answers_and_blanks_cost_nothing_in_this_pattern(client, data, clock):
    aid = begin(client)
    seen = {"n": 0}

    def picker(q):
        seen["n"] += 1
        return right(q) if seen["n"] <= 4 else (None if seen["n"] <= 7 else wrong(q))

    play(client, aid, picker, clock)
    client.post(f"/v1/oa/attempts/{aid}/sections/0/submit", headers=student(RIYA))
    s = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student(RIYA)).json()["sections"][0]["score"]
    assert (s["correct"], s["wrong"], s["skipped"], s["marks"]) == (4, 3, 3, 4)


def test_ec_10_6_a_section_with_no_answers_explains_itself_and_records_nothing(client, data, clock):
    aid = begin(client)
    start(client, aid)
    client.post(f"/v1/oa/attempts/{aid}/sections/0/submit", headers=student(RIYA))
    s = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student(RIYA)).json()["sections"][0]
    assert s["score"]["recorded"] is False and "no score to record" in s["score"]["not_recorded_reason"]
    assert s["skill_graph"]["eligible"] is False


def test_leaving_midway_still_produces_the_analysis(client, data, clock):
    aid = begin(client)
    view = start(client, aid)
    clock.at(10)
    answer(client, aid, view["next_question"]["id"], right(view["next_question"]))
    left = client.post(f"/v1/oa/attempts/{aid}/abandon", headers=student(RIYA)).json()
    assert left["status"] == "abandoned"
    s = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student(RIYA)).json()["sections"][0]
    assert s["score"]["correct"] == 1 and s["submitted_by"] == "abandoned" and len(s["questions"]) == 10


def test_a_finished_section_cannot_be_started_again(client, data, clock):
    aid = begin(client)
    start(client, aid)
    client.post(f"/v1/oa/attempts/{aid}/sections/0/submit", headers=student(RIYA))
    again = client.post(f"/v1/oa/attempts/{aid}/sections/0/start", headers=student(RIYA))
    assert again.status_code == 409 and "locked" in again.json()["detail"]


def test_recent_attempts_are_listed_for_the_student(client, data, clock):
    begin(client, "history-hana")
    got = client.get("/v1/oa/candidates/history-hana/attempts", headers=student("history-hana")).json()
    assert got and got[0]["pattern"] == "Try it with sample questions"
    assert client.get("/v1/oa/candidates/history-hana/attempts", headers=student(ASHA)).status_code == 403


# ---- the bank: verified only, samples labelled, quarantine ----------------------------------------------------------------
def real_item(i, key="B"):
    return {"id": f"real.{i}", "topic": "Sentence correction", "stem": f"Real question {i}?",
            "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
            "key": {"label": key, "status": "verified", "basis": "reviewer", "confidence": "high", "note": ""},
            "servable": True}


def write_bank(data, n, *, drafts=0):
    items = [real_item(i) for i in range(1, n + 1)]
    for i in range(n + 1, n + drafts + 1):
        d = real_item(i)
        d["key"]["status"] = "unverified"
        items.append(d)
    (data / "items.json").write_text(json.dumps(items), encoding="utf-8")


def try_start(client, pattern="verbal_practice", cid=RIYA):
    return client.post("/v1/oa/attempts", json={"candidate_id": cid, "pattern_id": pattern}, headers=student(cid))


@pytest.mark.gate
def test_verbal_is_locked_with_nothing_reviewed_and_cannot_be_started_even_with_samples_on(client, data):
    r = try_start(client)
    assert r.status_code == 423 and "0 of 10 ready" in r.json()["detail"]
    assert bank.pool_for(PATTERNS["verbal_practice"]) == {}


@pytest.mark.gate
def test_an_area_name_is_not_a_pattern_that_can_be_started(client, data):
    for area in ("quant", "logical", "di"):
        assert try_start(client, area).status_code == 404                            # there is no pattern to start


@pytest.mark.gate
def test_drafts_never_unlock_verbal_however_many_there_are(client, data):
    write_bank(data, 0, drafts=40)
    r = try_start(client)
    assert r.status_code == 423 and "0 of 10 ready" in r.json()["detail"]


def test_nine_reviewed_questions_still_lock_it_and_the_tenth_unlocks_it_by_itself(client, data):
    write_bank(data, 9)
    r = try_start(client)
    assert r.status_code == 423 and "9 of 10 ready" in r.json()["detail"]
    write_bank(data, 10)
    assert try_start(client).status_code == 201
    listing = {x["id"]: x for x in client.get("/v1/oa/patterns", headers=student(RIYA)).json()}
    assert listing["verbal_practice"]["locked"] is False and listing["verbal_practice"]["ready"] == 10


def test_an_unlocked_verbal_section_serves_reviewed_questions_only_never_samples(client, data, clock):
    write_bank(data, 10)
    aid = begin(client, pattern="verbal_practice")
    view = start(client, aid)
    assert view["total"] == 10 and view["uses_sample_items"] is False and view["notice"] is None
    assert view["next_question"]["sample"] is False and view["next_question"]["id"].startswith("real.")


def test_the_sample_try_out_serves_samples_only_and_says_so(client, data, clock):
    write_bank(data, 10)                                       # even with a full real bank, the try-out stays samples
    view = start(client, begin(client))
    assert view["uses_sample_items"] is True and view["next_question"]["id"].startswith("sample.")
    assert "sample questions" in view["notice"]


def test_the_sample_try_out_can_be_switched_off(client, data, monkeypatch):
    monkeypatch.setattr(config, "ALLOW_SAMPLE", False)
    r = try_start(client, "sample_try")
    assert r.status_code == 423 and "switched off" in r.json()["detail"]
    got = {x["id"]: x for x in client.get("/v1/oa/patterns", headers=student(RIYA)).json()}
    assert got["sample_try"]["locked"] is True


@pytest.mark.gate
def test_an_unverified_draft_is_never_served_even_if_the_file_says_servable(client, data):
    write_bank(data, 0, drafts=1)
    assert bank.pool(allow_sample=False) == {}


def test_ec_10_9_with_a_lower_bar_the_section_is_shortened_and_says_so(client, data, monkeypatch):
    monkeypatch.setattr(config, "UNLOCK_AT", 3)                # a lower bar, to reach the shortened path
    write_bank(data, 3)
    aid = begin(client, pattern="verbal_practice")
    view = start(client, aid)
    assert view["total"] == 3 and view["shortened_from"] == 10 and view["uses_sample_items"] is False
    assert view["notice"] is None and view["next_question"]["sample"] is False


@pytest.mark.gate
def test_a_key_pulled_after_unlock_that_drops_the_bank_below_the_bar_locks_it_again(client, data):
    write_bank(data, 10)
    aid = begin(client, pattern="verbal_practice")             # attempt created while unlocked
    (data / "quarantine.json").write_text(json.dumps(["real.1"]), encoding="utf-8")
    r = client.post(f"/v1/oa/attempts/{aid}/sections/0/start", headers=student(RIYA))
    assert r.status_code == 423 and "9 of 10 ready" in r.json()["detail"]


def test_the_order_is_fixed_for_an_attempt_and_differs_between_attempts(client, data, clock):
    a, b = begin(client), begin(client)
    qa1, qb1 = start(client, a)["next_question"]["id"], start(client, b)["next_question"]["id"]
    assert start(client, a)["next_question"]["id"] == qa1                         # same attempt, same order
    firsts = {start(client, begin(client))["next_question"]["id"] for _ in range(8)}
    assert len(firsts) > 1 or qa1 != qb1                                          # different attempts do not all match


@pytest.mark.gate
def test_ec_10_8_a_quarantined_question_is_not_served_scored_or_shown_with_a_key(client, data, monkeypatch, clock):
    monkeypatch.setattr(config, "UNLOCK_AT", 5)
    write_bank(data, 5)
    aid = begin(client, pattern="verbal_practice")
    play(client, aid, lambda q: "B", clock)                                       # all five answered, all right
    client.post(f"/v1/oa/attempts/{aid}/sections/0/submit", headers=student(RIYA))
    before = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student(RIYA)).json()["sections"][0]["score"]
    assert before["marks"] == 5
    (data / "quarantine.json").write_text(json.dumps(["real.3"]), encoding="utf-8")   # a student reported a wrong key
    after = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student(RIYA)).json()["sections"][0]
    held = next(q for q in after["questions"] if q["id"] == "real.3")
    assert held["under_review"] is True and held["correct_key"] is None and held["correct"] is None
    assert after["score"]["max_marks"] == 4 and after["score"]["marks"] == 4          # out of the score AND the maximum
    assert "under review" in after["score"]["notes"][0]
    assert "real.3" not in bank.pool()                                                 # and never served again


def test_the_health_check_says_whether_sample_questions_are_on(client, data):
    h = client.get("/health").json()
    assert h["module"] == "M10" and h["sample_questions"] is True and "verbal_practice" in h["patterns"] and "sample_try" in h["patterns"]


def test_deps_lists_every_upstream_as_optional_with_a_sentence_a_student_can_act_on(client):
    got = client.get("/v1/deps").json()
    assert {d["module_id"] for d in got} == {"M04", "M05", "M07", "M15"}
    assert all(d["required"] is False and d["on_missing"] for d in got)


def test_the_status_route_answers(client):
    assert client.get("/status").status_code == 200


def test_full_assessment_locks_sections_and_remembers_review_flags(client, data, clock):
    aid = begin(client, pattern="full_practice")
    base = f"/v1/oa/attempts/{aid}"

    def post(path, body=None):
        return client.post(base + path, json=body, headers=student(RIYA))

    assert post("/sections/2/start").status_code == 409
    for idx, navigation in enumerate(("one_way", "free", "mark_review")):
        view = post(f"/sections/{idx}/start").json()
        assert view["navigation"] == navigation
        if idx:
            question = view["questions"][7]
            assert "key" not in question
            pick = {"section": idx, "item_id": question["id"], "chosen": "A", "marked": idx == 2}
            first = post("/responses", pick)
            assert first.status_code == 201
            saved = first.json()["saved"][question["id"]]
            assert saved["marked"] == (idx == 2)
            assert post("/responses", pick).status_code == 200
            assert post("/responses", {**pick, "chosen": "B"}).status_code == 409
            assert post("/responses", {**pick, "chosen": "B", "revision": saved["revision"]}).status_code == 200
        assert post(f"/sections/{idx}/submit").status_code == 200
        assert post(f"/sections/{idx}/start").status_code == 409
    result = client.get(base + "/analysis", headers=student(RIYA)).json()
    assert result["status"] == "done"
    assert len(result["sections"]) == 3


def test_browser_attempt_requires_its_writer_on_every_mutation(client, data):
    token = "original-browser-session-token-123456"
    state = client.post("/v1/oa/attempts", headers=student(RIYA),
                        json={"candidate_id": RIYA, "pattern_id": "sample_try", "writer": token}).json()
    base = f"/v1/oa/attempts/{state['attempt_id']}"
    assert state["writer_required"]
    for path, body in [("/sections/0/start", {}), ("/sections/0/submit", {}), ("/abandon", {}),
                       ("/responses", {"section": 0, "item_id": "sample.1", "chosen": "A"})]:
        assert client.post(base + path, json=body, headers=student(RIYA)).status_code == 403
    assert client.post(base + "/sections/0/start", json={"writer": token}, headers=student(RIYA)).status_code == 200


def test_report_holds_generated_template_and_rescores_attempt(client, data, clock):
    aid = begin(client, pattern="quant_practice")
    question = start(client, aid)["next_question"]
    item_id = question["id"]
    clock.at(10)
    assert answer(client, aid, item_id, bank.items_for([item_id])[item_id]["key"]).status_code == 201
    base = f"/v1/oa/attempts/{aid}"
    report = base + "/sections/0/reports"
    assert client.post(report, headers=student(RIYA), json={"item_id": item_id}).status_code == 409
    client.post(base + "/sections/0/submit", headers=student(RIYA))
    assert client.post(report, headers=student(RIYA), json={"item_id": item_id}).status_code == 200
    section = client.get(base + "/analysis", headers=student(RIYA)).json()["sections"][0]
    assert section["score"]["max_marks"] == 9 and section["questions"][0]["under_review"]


def test_leaving_a_finished_test_does_not_turn_it_into_an_abandoned_one(client, data):
    aid = begin(client, pattern="quant_practice")
    start(client, aid)
    base = f"/v1/oa/attempts/{aid}"
    client.post(base + "/sections/0/submit", headers=student(RIYA))
    assert client.post(base + "/abandon", headers=student(RIYA)).json()["status"] == "done"


class _Judge:
    """Stands in for M07: an easy and a medium problem, and a report once code is submitted."""

    def __init__(self):
        self.submits = 0

    def __call__(self, path, body=None, token=""):
        if path == "problems":
            return [{"id": "two-sum", "difficulty": "Easy"}, {"id": "merge", "difficulty": "Medium"}]
        if path == "turns":
            return {"executed": True, "turn_id": body["question_id"], "token": "secret",
                    "problem": {"title": body["question_id"], "statement": "s", "starter_code": "", "examples": []}}
        if path.endswith("/submit"):
            self.submits += 1
            return {"status": "submitted", "report": {"total": 80, "tiers": {"visible": {"passed": 2, "total": 2}}}}
        return {"submitted": False, "report": None}


def finish(client, aid, sections=(0, 1, 2)):
    base = f"/v1/oa/attempts/{aid}"
    for idx in sections:
        assert client.post(f"{base}/sections/{idx}/start", headers=student(RIYA)).status_code == 200
        client.post(f"{base}/sections/{idx}/submit", headers=student(RIYA))
    return base


def test_the_coding_round_follows_the_full_assessment_and_closes_on_time(client, data, clock, monkeypatch):
    judge = _Judge()
    monkeypatch.setattr(coding, "request", judge)
    aid = begin(client, pattern="full_practice")
    assert client.post(f"/v1/oa/attempts/{aid}/coding/start", headers=student(RIYA)).status_code == 409
    base = finish(client, aid)
    round_ = client.post(base + "/coding/start", headers=student(RIYA))
    assert round_.status_code == 200 and "secret" not in round_.text
    assert [p["prompt"]["title"] for p in round_.json()["problems"]] == ["two-sum", "merge"]
    clock.at(60)
    done = client.post(base + "/coding/submit", headers=student(RIYA), json={"problem": 0, "source": "x = 1"}).json()
    assert done["solved"] == 1 and done["needed"] == 1 and done["problems"][1]["score"] is None
    clock.at(15 * 60 + 3)
    late = client.post(base + "/coding/submit", headers=student(RIYA), json={"problem": 1, "source": "x = 1"})
    assert late.status_code == 409 and judge.submits == 1


def test_one_section_of_a_full_test_can_be_practised_alone(client, data):
    state = client.post("/v1/oa/attempts", headers=student(RIYA),
                        json={"candidate_id": RIYA, "pattern_id": "full_practice", "sections": [2]}).json()
    assert [s["name"] for s in state["sections"]] == ["Data Interpretation"]
    base = finish(client, state["attempt_id"], sections=(2,))
    got = client.get(base + "/analysis", headers=student(RIYA)).json()
    assert got["status"] == "done" and not got["coding_available"]
    bad = client.post("/v1/oa/attempts", headers=student(RIYA),
                      json={"candidate_id": RIYA, "pattern_id": "full_practice", "sections": [3]})
    assert bad.status_code == 422


def test_a_drill_asks_only_its_topic_and_is_not_listed(client, data):
    listed = {p["id"] for p in client.get("/v1/oa/patterns", headers=student(RIYA)).json()}
    assert not any(i.startswith("drill:") for i in listed) and "skip_drill" not in listed
    aid = begin(client, pattern="drill:percentages")
    start(client, aid)
    base = f"/v1/oa/attempts/{aid}"
    client.post(base + "/sections/0/submit", headers=student(RIYA))
    got = client.get(base + "/analysis", headers=student(RIYA)).json()["sections"][0]
    assert len(got["questions"]) == 8 and {q["topic"] for q in got["questions"]} == {"Percentages"}
    assert any("random" not in n and "Answer even a few" in n for n in got["score"]["notes"])      # EC-10.6
    nothing = client.post("/v1/oa/attempts", headers=student(RIYA),
                          json={"candidate_id": RIYA, "pattern_id": "drill:nothing"})
    assert nothing.status_code == 404


def test_a_typed_answer_is_marked_by_its_value(client, data, clock):
    shutil.copy(REAL_DATA / "items.json", data / "items.json")                # the pattern has a verbal section
    aid = begin(client, pattern="tcs_nqt_foundation_2027")
    base = f"/v1/oa/attempts/{aid}"
    q = client.post(base + "/sections/0/start", headers=student(RIYA)).json()["next_question"]
    assert q["kind"] == "numeric" and q["options"] == {} and "key" not in q
    key = bank.items_for([q["id"]])[q["id"]]["key"]
    clock.at(20)
    for nonsense in ("A", "-4", "1/2", "0", "1.234"):
        assert answer(client, aid, q["id"], nonsense).status_code == 422, nonsense
    assert answer(client, aid, q["id"], f"0{key}").status_code == 201
    client.post(base + "/sections/0/submit", headers=student(RIYA))
    shown = client.get(base + "/analysis", headers=student(RIYA)).json()["sections"][0]["questions"][0]
    assert shown["correct"] and shown["chosen"] == shown["correct_key"] == key


def test_a_changed_answer_and_the_last_attempt_are_reported(client, data, clock):
    first = begin(client, pattern="full_practice")
    base = finish(client, first, sections=(0,))
    aid = begin(client, pattern="full_practice")
    base = finish(client, aid, sections=(0,))
    view = client.post(base + "/sections/1/start", headers=student(RIYA)).json()
    item = view["questions"][0]["id"]
    key = bank.items_for([item])[item]["key"]
    wrong_letter = next(x for x in "ABCD" if x != key)
    saved = client.post(base + "/responses", headers=student(RIYA),
                        json={"section": 1, "item_id": item, "chosen": key}).json()["saved"][item]
    client.post(base + "/responses", headers=student(RIYA),
                json={"section": 1, "item_id": item, "chosen": wrong_letter, "revision": saved["revision"]})
    client.post(base + "/sections/1/submit", headers=student(RIYA))
    got = client.get(base + "/analysis", headers=student(RIYA)).json()["sections"][1]
    assert got["changes"] == {"answers": 1, "right_to_wrong": 1, "wrong_to_right": 0}


def test_a_reviewer_can_release_a_reported_key_and_read_the_measures(client, data, clock):
    from ai_core import service

    aid = begin(client, pattern="quant_practice")
    item = start(client, aid)["next_question"]["id"]
    base = f"/v1/oa/attempts/{aid}"
    client.post(base + "/sections/0/submit", headers=student(RIYA))
    client.post(base + "/sections/0/reports", headers=student(RIYA), json={"item_id": item})
    assert client.get("/v1/oa/internal/reports", headers=student(RIYA)).status_code == 401
    target = client.get("/v1/oa/internal/reports", headers=service.headers()).json()[0]
    measures = client.get("/v1/oa/internal/metrics", headers=service.headers()).json()
    assert measures["section_completion_rate"] is not None and measures["reported_key_rate"] > 0
    assert client.delete(f"/v1/oa/internal/reports/{target}", headers=service.headers()).status_code == 200
    assert not client.get(base + "/analysis", headers=student(RIYA)).json()["sections"][0]["questions"][0]["under_review"]
