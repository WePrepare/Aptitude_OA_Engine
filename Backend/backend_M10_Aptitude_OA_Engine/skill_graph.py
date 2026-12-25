"""Write a section's result to the Skill Graph (FR-10.18, plan 6.9).

One observation per ended section: the concept for its area, the share answered
right, weight 0.5 (MCQ evidence is weaker per item than an interview turn).
Speed is not mastery and is not sent. No calibrated item parameters exist for
aptitude questions, so the observation is recorded and counted but does not
move theta (`response_model: none`, M04 EC-4.17); that is the honest claim.

Only what ``scoring.skill_graph_eligibility`` allows is written, and never a
section with sample or unreviewed questions. Verbal has no concept in M04's
ontology yet, so it is never written and says why.

M04 is optional (`required: false`), and a section must score and show its
analysis whether or not M04 is up. A write that cannot complete is recorded as
``pending`` in ``m10_skill_write`` and retried the next time that analysis is
opened, or when a later section of the same student is written. M04's
observation ids are content hashes, so a retry after a half-finished send is a
no-op there, not a second helping of the same evidence.

Stdlib ``urllib``, like M05's client: no new dependency.
"""
from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass
from datetime import datetime

from ai_core.guard import identity_headers
from ai_core.service import headers as service_headers
from ai_core.timeutil import as_utc, utcnow
from sqlmodel import Session

from . import config
from .tables import M10SkillWrite

#: Aptitude area -> M04 concept (ontology `domain: aptitude`). `verbal` and `sample` are absent on purpose.
AREA_CONCEPT = {
    "quant": "concept:quantitative_aptitude",
    "logical": "concept:logical_reasoning",
    "di": "concept:data_interpretation",
}
WEIGHT = 0.5
TIMEOUT_S = 2.0
NO_CONSENT = "no practice consent recorded in the skill profile yet"
PURPOSE = "practice"


def m04_base_url() -> str:
    override = os.environ.get("M04_URL") or os.environ.get("M04_BASE_URL")
    if override:
        return override.rstrip("/")
    try:
        manifest = json.loads(config.MODULE_JSON.read_text(encoding="utf-8"))
        for dep in manifest.get("depends_on", []):
            if dep.get("module") == "M04":
                return str(dep["base_url"]).rstrip("/")
    except (OSError, ValueError, KeyError):
        pass
    return "http://127.0.0.1:8104"


def _request(method: str, url: str, candidate_id: str, body: dict | None = None):
    """The one network call, separate so tests replace it."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(
        url, data=data, method=method,
        headers={"Content-Type": "application/json", **service_headers(), **identity_headers(candidate_id)},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


@dataclass(frozen=True)
class Outcome:
    status: str          # written | pending | ineligible
    detail: str

    @property
    def written(self) -> bool:
        return self.status == "written"


def _summary(name: str, correct: int, wrong: int, blank: int, counted: int, median_ms: float | None) -> str:
    pace = f" Median time per answered question: {median_ms / 1000:.0f} s." if median_ms else ""
    return (f"Aptitude practice, section '{name}': {correct} right, {wrong} wrong, {blank} blank or not reached, "
            f"of {counted} marked questions.{pace}")


def _remember(db: Session, section_id: uuid.UUID, outcome: Outcome) -> None:
    row = db.get(M10SkillWrite, section_id) or M10SkillWrite(section_id=section_id)
    row.status, row.detail, row.attempts = outcome.status, outcome.detail, row.attempts + 1
    row.updated_at = utcnow()
    db.add(row)
    db.commit()


def previous(db: Session, section_id: uuid.UUID) -> M10SkillWrite | None:
    return db.get(M10SkillWrite, section_id)


def deliver(db: Session, *, candidate_id: str, attempt_id: uuid.UUID, section_id: uuid.UUID, area: str,
            section_name: str, correct: int, wrong: int, blank: int, median_ms: float | None,
            observed_at: datetime, blockers: list[str]) -> Outcome:
    """Write one ended section, or say why not. Never raises: a section's analysis does not depend on M04."""
    done = previous(db, section_id)
    if done is not None and done.status in ("written", "ineligible"):
        return Outcome(done.status, done.detail)
    if blockers:
        out = Outcome("ineligible", "; ".join(blockers))
        _remember(db, section_id, out)
        return out
    concept = AREA_CONCEPT.get(area)
    if concept is None:
        out = Outcome("ineligible", f"no skill concept for the {area} area yet")
        _remember(db, section_id, out)
        return out
    try:
        student = str(uuid.UUID(str(candidate_id)))
    except ValueError:
        out = Outcome("ineligible", "this student has no skill profile to write to")
        _remember(db, section_id, out)
        return out
    counted = correct + wrong + blank
    if counted == 0:
        out = Outcome("ineligible", "nothing was marked")
        _remember(db, section_id, out)
        return out

    base = m04_base_url()
    try:
        consents = _request("GET", f"{base}/v1/candidates/{student}/consent?purpose={PURPOSE}", student)
        active = [c for c in consents if c.get("active")]
        if not active:
            out = Outcome("pending", NO_CONSENT)
            _remember(db, section_id, out)
            return out
        content = _summary(section_name, correct, wrong, blank, counted, median_ms)
        artifact = _request("POST", f"{base}/v1/candidates/{student}/artifacts", student, {
            "candidate_id": student, "session_id": str(attempt_id), "turn_id": str(section_id),
            "artifact_type": "oa_section_summary", "content": content})
        observation = {
            "candidate_id": student, "concept_id": concept, "session_id": str(attempt_id),
            "turn_id": str(section_id),
            "evidence": [{"kind": "artifact", "session_id": str(attempt_id), "turn_id": str(section_id),
                          "artifact_id": artifact["artifact_id"],
                          "checksum": artifact.get("checksum") or hashlib.sha256(content.encode()).hexdigest()}],
            "kind": "answer_scored", "response_model": "none",
            "outcome": round(correct / counted, 4), "weight": WEIGHT,
            "consent_id": active[0]["consent_id"],
            # stored times come back from SQLite with no zone; M04 stores only aware ones
            "observed_at": as_utc(observed_at).isoformat(),
        }
        _request("POST", f"{base}/v1/candidates/{student}/observations", student, {"observations": [observation]})
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
        out = Outcome("pending", f"skill profile unavailable ({type(exc).__name__}); will retry")
        _remember(db, section_id, out)
        return out
    out = Outcome("written", f"recorded against {concept}")
    _remember(db, section_id, out)
    return out
