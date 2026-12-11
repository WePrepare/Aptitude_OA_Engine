"""Write eligible, ended sections to M04 with resolvable evidence and stable turn IDs."""
import json
import os
import uuid
from urllib.error import URLError
from urllib.request import Request, urlopen

from ai_core import service

from .generate import core

#: Where a topic with no concept of its own is recorded, by the area its templates belong to (drills mix no sections).
#: Verbal has no matching concept in M04, so it is left out.
AREA_CONCEPTS = {"quant": "quantitative aptitude", "logical": "logical reasoning", "di": "data interpretation"}


def _request(path: str, headers: dict, body: dict | None = None):
    base = os.getenv("M04_BASE_URL", "http://127.0.0.1:8104").rstrip("/")
    request = Request(base + path, headers={**headers, "Content-Type": "application/json"},
                      data=None if body is None else json.dumps(body).encode())
    with urlopen(request, timeout=4) as response:
        return json.load(response)


def publish(candidate: str, attempt: uuid.UUID, section: dict, identity: dict) -> tuple[bool, str]:
    try:
        candidate = str(uuid.UUID(candidate))
    except ValueError:
        return False, "Sign in with a platform student account to save results."
    path = f"/v1/candidates/{candidate}"
    try:
        consent = next((r for r in _request(path + "/consent?purpose=practice", identity) if r["active"]), None)
        if not consent:
            return False, "Practice consent is required to save results."
        answered = [q for q in section["questions"] if q["correct"] is not None]
        topics = sorted({q["topic"] for q in answered})
        fallback = {t.topic: AREA_CONCEPTS[t.area] for t in core.TEMPLATES.values()}
        labels = topics + sorted({fallback[t] for t in topics if t in fallback})
        mapping = _request("/v1/concepts/resolve", identity, {"labels": labels})["resolved"] if labels else {}
        observations = []
        # M04 wants both: the secret says a module is writing, the identity says whose record (as M13 sends).
        headers = {**service.headers(), "X-Role": "student", "X-Candidate-Id": candidate}
        for q in answered:
            concept = mapping.get(q["topic"]) or mapping.get(fallback.get(q["topic"]))
            if not concept:
                continue
            turn = str(uuid.uuid5(attempt, f"{section['section']}:{q['id']}"))
            anchor = {"session_id": str(attempt), "turn_id": turn}
            artifact = _request(path + "/artifacts", headers, {
                **anchor, "candidate_id": candidate, "artifact_type": "oa_response",
                "content": json.dumps({"question": q["stem"], "selected": q["options"][q["chosen"]],
                                       "time_spent_ms": q["time_spent_ms"]}, ensure_ascii=False),
            })
            observations.append({**anchor, "candidate_id": candidate, "concept_id": concept, "kind": "mcq_answered",
                                 "weight": 0.5, "outcome": float(q["correct"]), "response_model": "none",
                                 "consent_id": consent["consent_id"], "evidence": [{**anchor, "kind": "artifact",
                                 "artifact_id": artifact["artifact_id"], "checksum": artifact["checksum"]}]})
        if not observations:
            return False, "The skill graph has no matching concepts for these answers."
        results = _request(path + "/observations", headers, {"observations": observations})
        if len(results) != len(observations) or not all(r.get("applied") or "duplicate" in r.get("reason", "").lower()
                                                        for r in results):
            return False, "The skill graph did not confirm every observation."
        return True, "Saved to your skill profile."
    except (URLError, TimeoutError, OSError, KeyError, TypeError, ValueError):
        return False, "The skill graph is unavailable. Your section results are saved here."
