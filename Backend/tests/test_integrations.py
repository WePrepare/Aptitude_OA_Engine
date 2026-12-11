"""M04 and M07 are other modules: here they are stood in for, and what M10 sends and does with the reply is checked."""
import gzip
import json
import uuid

from backend_M10_Aptitude_OA_Engine import config, profile
from backend_M10_Aptitude_OA_Engine.generate import core

CONCEPTS = {"Time and work": "concept:quantitative_aptitude", "quantitative aptitude": "concept:quantitative_aptitude",
            "data interpretation": "concept:data_interpretation"}


def publish(monkeypatch, name, topics):
    sent = []

    def fake(path, headers, body=None):
        if "/consent" in path:
            return [{"active": True, "consent_id": str(uuid.uuid4())}]
        if path.endswith("/resolve"):
            return {"resolved": {label: CONCEPTS.get(label) for label in body["labels"]}}
        if path.endswith(("/artifacts", "/observations")):
            assert headers["X-Service-Secret"] and headers["X-Role"] == "student"
            assert headers["X-Candidate-Id"] in path
        if path.endswith("/artifacts"):
            return {"artifact_id": str(uuid.uuid4()), "checksum": "c"}
        sent.extend(body["observations"])
        return [{"applied": True} for _ in body["observations"]]

    monkeypatch.setattr(profile, "_request", fake)
    questions = [{"id": f"q{n}", "topic": t, "correct": True, "stem": "s", "options": {"A": "x"}, "chosen": "A",
                  "time_spent_ms": 20_000} for n, t in enumerate(topics)]
    written, _ = profile.publish(str(uuid.uuid4()), uuid.uuid4(), {"section": 0, "name": name, "questions": questions},
                                 {})
    return written, [o["concept_id"] for o in sent]


def test_a_topic_without_its_own_concept_is_recorded_under_its_section(monkeypatch):
    written, concepts = publish(monkeypatch, "Quantitative Ability", ["Time and work", "Ratios"])
    assert written and concepts == ["concept:quantitative_aptitude"] * 2
    written, concepts = publish(monkeypatch, "Data Interpretation", ["Data interpretation: sales"])
    assert written and concepts == ["concept:data_interpretation"]


def test_verbal_has_no_concept_so_nothing_is_claimed(monkeypatch):
    assert publish(monkeypatch, "Verbal Ability", ["Error spotting"]) == (False, [])


def test_the_offline_reserve_matches_the_generators():
    with gzip.open(config.ROOT / "data/generated-reserve.json.gz", "rt", encoding="utf-8") as stream:
        reserve = json.load(stream)
    assert len(reserve) >= 5000
    stale = [i for i, item in reserve.items() if json.loads(json.dumps(core.make(i))) != item]
    assert not stale, f"run build_reserve.py: {len(stale)} reserve items no longer match, e.g. {stale[:3]}"


def test_the_reserve_has_questions_for_every_template():
    """The fallback (spec section 10) is no use for a template it holds nothing of."""
    with gzip.open(config.ROOT / "data/generated-reserve.json.gz", "rt", encoding="utf-8") as stream:
        held = {core.template_of(i) for i in json.load(stream)}
    assert held == set(core.TEMPLATES)
