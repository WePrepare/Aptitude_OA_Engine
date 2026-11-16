"""Areas and key tiers: only what has data is usable, and a key's trust is always visible to the student."""
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend_M10_Aptitude_OA_Engine import bank, config, runner, serving
from backend_M10_Aptitude_OA_Engine.app import app
from backend_M10_Aptitude_OA_Engine.patterns import PATTERNS
from backend_M10_Aptitude_OA_Engine.router import get_now

REAL = Path(__file__).resolve().parents[2] / "data" / "verbal"
RIYA = "riya-0001"
T0 = datetime(2026, 11, 16, 10, 0, 0, tzinfo=UTC)


def student(cid=RIYA):
    return {"X-Role": "student", "X-Candidate-Id": cid}


@pytest.fixture()
def clock():
    now = {"t": T0}
    app.dependency_overrides[get_now] = lambda: now["t"]
    yield now
    app.dependency_overrides.pop(get_now, None)


@pytest.fixture()
def real(monkeypatch):
    """The committed bank, exactly as it is."""
    monkeypatch.setattr(config, "DATA", REAL)
    monkeypatch.setattr(config, "ALLOW_SAMPLE", True)
    monkeypatch.setattr(config, "UNLOCK_AT", None)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def listing(client):
    return {x["id"]: x for x in client.get("/v1/oa/patterns", headers=student()).json()}


def run_section(client, pattern, clock, right=True):
    a = client.post("/v1/oa/attempts", json={"candidate_id": RIYA, "pattern_id": pattern}, headers=student())
    assert a.status_code == 201, a.text
    aid = a.json()["attempt_id"]
    view = client.post(f"/v1/oa/attempts/{aid}/sections/0/start", headers=student()).json()
    pool = bank.pool_for(PATTERNS[pattern])
    first, seconds = view, 0
    while view["next_question"]:
        q = view["next_question"]
        seconds += 5
        clock["t"] = T0 + timedelta(seconds=seconds)
        letter = pool[q["id"]]["key"] if right else None
        view = client.post(f"/v1/oa/attempts/{aid}/responses", headers=student(),
                           json={"section": 0, "item_id": q["id"], "chosen": letter}).json()
    client.post(f"/v1/oa/attempts/{aid}/sections/0/submit", headers=student())
    return aid, first


# ---- what the committed data makes usable ----------------------------------------------------------------------------
def test_with_the_real_bank_verbal_and_logical_are_open_and_quant_and_di_stay_locked(client, real):
    got = listing(client)
    assert got["verbal_practice"]["locked"] is False and got["verbal_practice"]["ready"] >= 10
    assert got["logical_practice"]["locked"] is False and got["logical_practice"]["ready"] >= 10
    assert got["quant"]["locked"] is True and got["di"]["locked"] is True
    assert "Not built yet" in got["quant"]["locked_reason"] and "Not built yet" in got["di"]["locked_reason"]


def test_each_area_serves_only_its_own_questions(real):
    verbal, logical = (bank.pool_for(PATTERNS[p]) for p in ("verbal_practice", "logical_practice"))
    assert verbal and logical and not set(verbal) & set(logical)
    assert {it["topic"] for it in logical.values()} == {"Syllogisms"}
    assert "Syllogisms" not in {it["topic"] for it in verbal.values()}


@pytest.mark.gate
def test_a_low_confidence_draft_is_never_served_anywhere(real):
    bank_items = json.loads((REAL / "items.json").read_text(encoding="utf-8"))
    low = {i["id"] for i in bank_items if i["key"] and i["key"]["confidence"] == "low"}
    assert low                                                        # there are some, so this test means something
    served = set(bank.pool(allow_sample=False))
    assert not served & low
    for p in ("verbal_practice", "logical_practice"):
        assert not set(bank.pool_for(PATTERNS[p])) & low


@pytest.mark.gate
def test_an_item_with_no_key_is_never_served(real):
    unkeyed = [i["id"] for i in json.loads((REAL / "items.json").read_text(encoding="utf-8")) if not i["key"]]
    assert unkeyed and not set(unkeyed) & set(bank.pool(allow_sample=False))


# ---- key tiers are visible -------------------------------------------------------------------------------------------
def test_a_logical_section_uses_code_computed_keys_and_carries_no_warning(client, real, clock):
    aid, first = run_section(client, "logical_practice", clock)
    assert first["has_unreviewed"] is False and first["notice"] is None and first["uses_sample_items"] is False
    out = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student()).json()
    s = out["sections"][0]
    assert s["score"]["correct"] == 10 and s["score"]["marks"] == 10
    assert out["notice"] is None and all(q["draft"] is False for q in s["questions"])


def test_a_verbal_section_says_its_answers_are_drafts_and_tags_each_question(client, real, clock):
    aid, first = run_section(client, "verbal_practice", clock)
    assert first["has_unreviewed"] is True and "not reviewed" in first["notice"] and "skill profile" in first["notice"]
    assert first["next_question"]["draft"] is True
    out = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student()).json()
    assert out["has_unreviewed"] is True and out["notice"] == first["notice"]
    s = out["sections"][0]
    assert s["score"]["correct"] == 10 and all(q["draft"] is True for q in s["questions"])


@pytest.mark.gate
def test_results_from_unreviewed_answers_never_go_to_the_skill_profile(client, real, clock):
    aid, _ = run_section(client, "verbal_practice", clock)
    sg = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=student()).json()["sections"][0]["skill_graph"]
    assert sg["written"] is False and sg["eligible"] is False
    assert any("not been reviewed" in r for r in sg["reasons"])


def test_the_sample_try_out_is_still_samples_only_beside_the_real_bank(client, real, clock):
    _, first = run_section(client, "sample_try", clock)
    assert first["uses_sample_items"] is True and first["next_question"]["sample"] is True


# ---- the tiers, one at a time ------------------------------------------------------------------------------------------
def item(basis, confidence="high", status="unverified", label="A"):
    return {"id": f"x-{basis}-{confidence}-{status}", "topic": "Syllogisms", "stem": "s", "options": {"A": "a", "B": "b"},
            "key": {"label": label, "basis": basis, "confidence": confidence, "status": status, "note": ""}}


@pytest.mark.parametrize("it,tier", [
    (item("reviewer", status="verified"), "verified"),
    (item("computed"), "computed"),
    (item("model_draft", "high"), "draft"),
    (item("model_draft", "medium"), "draft"),
    (item("model_draft", "low"), None),
    (item("reviewer", status="unverified"), None),
    (item("something_else", "high"), None),
])
def test_the_key_tiers(it, tier):
    assert serving.key_tier(it) == tier and serving.servable(it) is (tier is not None)


def test_a_missing_key_has_no_tier():
    assert serving.key_tier({"id": "n", "topic": "t", "key": None}) is None
    assert serving.key_tier({"id": "n", "topic": "t", "key": {"label": "", "basis": "computed"}}) is None


@pytest.mark.gate
def test_a_pulled_key_is_not_served_whatever_its_tier(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DATA", tmp_path)
    (tmp_path / "items.json").write_text(json.dumps([item("computed"), item("model_draft", "high")]), encoding="utf-8")
    assert len(bank.pool(allow_sample=False)) == 2
    (tmp_path / "quarantine.json").write_text(json.dumps(["x-computed-high-unverified"]), encoding="utf-8")
    assert list(bank.pool(allow_sample=False)) == ["x-model_draft-high-unverified"]


def test_the_runner_names_the_draft_notice_in_plain_words():
    assert "not reviewed" in runner.DRAFT_NOTICE and "skill profile" in runner.DRAFT_NOTICE


def test_the_draft_switch_locks_verbal_again_and_leaves_logical_open(client, real, monkeypatch):
    monkeypatch.setattr(config, "SERVE_DRAFTS", False)
    got = listing(client)
    assert got["verbal_practice"]["locked"] is True and got["verbal_practice"]["ready"] == 0
    assert got["logical_practice"]["locked"] is False                     # code-computed keys are not drafts
    r = client.post("/v1/oa/attempts", json={"candidate_id": RIYA, "pattern_id": "verbal_practice"}, headers=student())
    assert r.status_code == 423
