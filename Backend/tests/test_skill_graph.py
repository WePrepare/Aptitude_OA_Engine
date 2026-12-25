"""FR-10.18: an eligible section is written to the Skill Graph once, and never when it must not be."""
import urllib.error
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend_M10_Aptitude_OA_Engine import bank, config, skill_graph
from backend_M10_Aptitude_OA_Engine.app import app
from backend_M10_Aptitude_OA_Engine.router import get_now

REAL = Path(__file__).resolve().parents[2] / "data" / "verbal"
T0 = datetime(2026, 11, 16, 10, 0, 0, tzinfo=UTC)
STUDENT = str(uuid.uuid4())
CONSENT = str(uuid.uuid4())


def hdr(cid=STUDENT):
    return {"X-Role": "student", "X-Candidate-Id": cid}


@pytest.fixture()
def clock():
    now = {"t": T0}
    app.dependency_overrides[get_now] = lambda: now["t"]
    yield now
    app.dependency_overrides.pop(get_now, None)


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(config, "DATA", REAL)
    monkeypatch.setattr(config, "ALLOW_SAMPLE", True)
    monkeypatch.setattr(config, "UNLOCK_AT", None)
    with TestClient(app) as c:
        yield c


class FakeM04:
    def __init__(self, consent=True):
        self.calls, self.consent, self.up = [], consent, True

    def __call__(self, method, url, candidate_id, body=None):
        if not self.up:
            raise urllib.error.URLError("down")
        self.calls.append((method, url.split("8104")[-1], body))
        if "/consent" in url:
            return [{"consent_id": CONSENT, "active": True}] if self.consent else []
        if "/artifacts" in url:
            return {"artifact_id": str(uuid.uuid4()), "checksum": "c" * 64, "created": True}
        return [{"applied": True}]

    def observations(self):
        return [c for c in self.calls if c[1].endswith("/observations")]


def run(client, clock, pattern="quant_practice", cid=STUDENT, step=20, right_count=10):
    aid = client.post("/v1/oa/attempts", json={"candidate_id": cid, "pattern_id": pattern}, headers=hdr(cid)).json()["attempt_id"]
    view = client.post(f"/v1/oa/attempts/{aid}/sections/0/start", headers=hdr(cid)).json()
    t, n = 0, 0
    while view["next_question"]:
        q = view["next_question"]
        t, n = t + step, n + 1
        clock["t"] = T0 + timedelta(seconds=t)
        key = bank.items_for([q["id"]])[q["id"]]["key"]
        letter = key if n <= right_count else next(o for o in q["options"] if o != key)
        view = client.post(f"/v1/oa/attempts/{aid}/responses", headers=hdr(cid),
                           json={"section": 0, "item_id": q["id"], "chosen": letter}).json()
    client.post(f"/v1/oa/attempts/{aid}/sections/0/submit", headers=hdr(cid))
    return aid


def sg(client, aid, cid=STUDENT):
    return client.get(f"/v1/oa/attempts/{aid}/analysis", headers=hdr(cid)).json()["sections"][0]["skill_graph"]


def test_an_eligible_section_is_written_once_with_the_spec_shape(client, clock, monkeypatch):
    m04 = FakeM04()
    monkeypatch.setattr(skill_graph, "_request", m04)
    aid = run(client, clock)
    first = sg(client, aid)
    assert first["written"] is True and first["status"] == "written"
    [(_, _, body)] = m04.observations()
    [obs] = body["observations"]
    assert obs["concept_id"] == "concept:quantitative_aptitude" and obs["weight"] == 0.5
    assert obs["outcome"] == 1.0 and obs["response_model"] == "none" and obs["consent_id"] == CONSENT
    assert obs["candidate_id"] == STUDENT and obs["evidence"][0]["kind"] == "artifact"
    sg(client, aid)
    assert len(m04.observations()) == 1, "reopening the analysis must not write again"


def test_the_observed_time_carries_its_zone(client, clock, monkeypatch):
    """SQLite hands submitted_at back naive; M04 on sqlmodel 0.0.51 refused it (e2e 2026-12-20)."""
    m04 = FakeM04()
    monkeypatch.setattr(skill_graph, "_request", m04)
    aid = run(client, clock)
    sg(client, aid)
    [obs] = m04.observations()[0][2]["observations"]
    sent = datetime.fromisoformat(obs["observed_at"])
    assert sent.tzinfo is not None and sent.utcoffset() == timedelta(0)


def test_the_outcome_is_the_share_right(client, clock, monkeypatch):
    m04 = FakeM04()
    monkeypatch.setattr(skill_graph, "_request", m04)
    aid = run(client, clock, right_count=6)         # six right, four wrong
    sg(client, aid)
    [obs] = m04.observations()[0][2]["observations"]
    assert obs["outcome"] == 0.6


def test_a_section_of_only_wrong_answers_is_a_real_attempt_written_as_zero(client, clock, monkeypatch):
    m04 = FakeM04()
    monkeypatch.setattr(skill_graph, "_request", m04)
    aid = run(client, clock, right_count=0)
    sg(client, aid)
    assert len(m04.observations()) == 1
    assert m04.observations()[0][2]["observations"][0]["outcome"] == 0.0


def test_m04_down_leaves_it_pending_and_the_analysis_still_works(client, clock, monkeypatch):
    m04 = FakeM04()
    m04.up = False
    monkeypatch.setattr(skill_graph, "_request", m04)
    aid = run(client, clock)
    got = client.get(f"/v1/oa/attempts/{aid}/analysis", headers=hdr()).json()["sections"][0]
    assert got["score"]["correct"] == 10
    assert got["skill_graph"]["status"] == "pending" and got["skill_graph"]["written"] is False
    m04.up = True
    again = sg(client, aid)
    assert again["written"] is True and len(m04.observations()) == 1


def test_no_consent_means_pending_and_nothing_is_written(client, clock, monkeypatch):
    m04 = FakeM04(consent=False)
    monkeypatch.setattr(skill_graph, "_request", m04)
    aid = run(client, clock)
    out = sg(client, aid)
    assert out["status"] == "pending" and "consent" in out["detail"]
    assert m04.observations() == []


@pytest.mark.gate
def test_random_clicking_is_never_written(client, clock, monkeypatch):
    m04 = FakeM04()
    monkeypatch.setattr(skill_graph, "_request", m04)
    aid = run(client, clock, step=1)                # ten answers a second apart
    out = sg(client, aid)
    assert out["status"] == "ineligible" and any("random" in r for r in out["reasons"])
    assert m04.calls == []


@pytest.mark.gate
def test_unreviewed_verbal_answers_are_never_written(client, clock, monkeypatch):
    m04 = FakeM04()
    monkeypatch.setattr(skill_graph, "_request", m04)
    aid = run(client, clock, pattern="verbal_practice")
    assert sg(client, aid)["written"] is False
    assert m04.calls == []


def test_a_student_with_no_profile_id_is_not_written(client, clock, monkeypatch):
    m04 = FakeM04()
    monkeypatch.setattr(skill_graph, "_request", m04)
    aid = run(client, clock, cid="riya-0001")
    assert sg(client, aid, "riya-0001")["status"] == "ineligible"
    assert m04.calls == []


def test_every_written_area_has_a_concept_and_verbal_has_none():
    assert set(skill_graph.AREA_CONCEPT) == {"quant", "logical", "di"}
    assert "verbal" not in skill_graph.AREA_CONCEPT


def test_the_concepts_exist_in_m04s_ontology():
    onto = Path(__file__).resolve().parents[3] / "Memory" / "packages" / "knowledge" / "ontology" / "concepts.yaml"
    if not onto.exists():
        pytest.skip("Memory repo not checked out beside this one")
    text = onto.read_text(encoding="utf-8")
    for concept in skill_graph.AREA_CONCEPT.values():
        assert f"id: {concept}" in text


def test_no_consent_is_said_as_that_and_not_as_an_outage(client, clock, monkeypatch):
    monkeypatch.setattr(skill_graph, "_request", FakeM04(consent=False))
    note = sg(client, run(client, clock))["note"]
    assert "agree in Settings" in note and "could not be reached" not in note


def test_an_outage_is_said_as_an_outage(client, clock):
    assert "could not be reached" in sg(client, run(client, clock))["note"]


def test_an_earlier_result_that_never_got_through_is_sent_with_the_next_one(client, clock, monkeypatch):
    m04, cid = FakeM04(), str(uuid.uuid4())
    m04.up = False
    monkeypatch.setattr(skill_graph, "_request", m04)
    first = run(client, clock, cid=cid, right_count=4)
    assert sg(client, first, cid)["status"] == "pending"
    m04.up = True
    second = run(client, clock, cid=cid, right_count=9)
    assert sg(client, second, cid)["written"] is True
    sent = [body["observations"][0] for _, _, body in m04.observations()]
    assert [(o["session_id"], o["outcome"]) for o in sent] == [(second, 0.9), (first, 0.4)]
    sg(client, second, cid)
    assert len(m04.observations()) == 2, "and only once"


def test_another_students_waiting_result_is_left_alone(client, clock, monkeypatch):
    m04, other, cid = FakeM04(), str(uuid.uuid4()), str(uuid.uuid4())
    m04.up = False
    monkeypatch.setattr(skill_graph, "_request", m04)
    sg(client, run(client, clock, cid=other), other)
    m04.up = True
    sg(client, run(client, clock, cid=cid), cid)
    assert {body["observations"][0]["candidate_id"] for _, _, body in m04.observations()} == {cid}


def test_the_servers_name_for_m04s_address_is_read(monkeypatch):
    monkeypatch.delenv("M04_URL", raising=False)
    monkeypatch.setenv("M04_BASE_URL", "http://memory.internal:9000/")
    assert skill_graph.m04_base_url() == "http://memory.internal:9000"
