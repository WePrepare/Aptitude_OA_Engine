"""M10 routes. Every route sits behind ``enforce_access`` on the ROUTER (access.py). The noun is ``oa``.

    GET  /v1/oa/patterns                                    the test patterns on offer
    GET  /v1/oa/candidates/{candidate_id}/attempts          a student's recent attempts
    POST /v1/oa/attempts                                    start an attempt {candidate_id, pattern_id}
    GET  /v1/oa/attempts/{attempt_id}/state                 where it stands, with the true time left (reconnect)
    POST /v1/oa/attempts/{attempt_id}/sections/{i}/start    start (or resume) a section: its first question and end time
    POST /v1/oa/attempts/{attempt_id}/responses             one answer, in order and locked in; idempotent
    POST /v1/oa/attempts/{attempt_id}/sections/{i}/submit   finish a section now
    POST /v1/oa/attempts/{attempt_id}/abandon               leave; the analysis is still produced
    GET  /v1/oa/attempts/{attempt_id}/analysis              score and review, once a section has ended
    DELETE /v1/oa/candidate/{candidate_id}                  erase every attempt this student made (Settings)
"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from ai_core.guard import require_candidate
from ai_core.identity import Principal, Role
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlmodel import Session

from . import bank, db, rights, runner
from .access import enforce_access
from .patterns import PATTERNS
from .tables import M10Attempt

router = APIRouter(prefix="/v1/oa", tags=["oa"], dependencies=[Depends(enforce_access)])
SessionDep = Annotated[Session, Depends(db.get_session)]
PrincipalDep = Annotated[Principal | None, Depends(enforce_access)]


def get_now() -> datetime:
    """The server's clock. A dependency so tests can move time without sleeping."""
    return datetime.now(UTC)


NowDep = Annotated[datetime, Depends(get_now)]


class AttemptIn(BaseModel):
    candidate_id: str
    pattern_id: str


class ResponseIn(BaseModel):
    section: int = Field(ge=0)
    item_id: str = Field(min_length=1, max_length=100)
    chosen: str | None = Field(default=None, max_length=4, description="an option letter, or null to leave it blank")


def _attempt(db_: Session, attempt_id: str) -> M10Attempt:
    try:
        row = db_.get(M10Attempt, uuid.UUID(attempt_id))
    except ValueError:
        row = None
    if row is None:
        raise HTTPException(status_code=404, detail="No attempt with that id.")
    return row


def _call(fn, *args) -> Any:
    try:
        return fn(*args)
    except runner.Refused as e:
        raise HTTPException(status_code=e.status, detail=e.message) from None


@router.get("/patterns")
def patterns() -> list[dict]:
    """Everything on the Aptitude page, in the order shown: the areas, then the sample try-out. A locked entry says why,
    so the page never looks broken."""
    out: list[dict] = []
    for p in PATTERNS.values():
        lock = bank.lock_state(p)
        out.append({"id": p.id, "name": p.name, "area": p.area, "built": True, "source_note": p.source_note,
                    "navigation": p.navigation, "locked": lock["locked"], "locked_reason": lock["reason"],
                    "ready": lock["ready"], "needed": lock["needed"], "draft_keys": lock["draft_keys"],
                    "sections": [{"name": s.name, "question_count": s.question_count, "duration_s": s.duration_s,
                                  "marks_correct": s.marks_correct, "marks_wrong": s.marks_wrong,
                                  "cutoff_pct": s.cutoff_pct,
                                  "cutoff_source": s.cutoff_source if s.cutoff_pct else None}
                                 for s in p.sections]})
    return out


@router.get("/candidates/{candidate_id}/attempts")
def recent(candidate_id: str, session: SessionDep, limit: Annotated[int, Query(ge=1, le=500)] = 10) -> list[dict]:
    """Newest first. The page shows ten; the count of what a student has practised asks for all."""
    return runner.attempts_of(session, candidate_id, limit)


@router.post("/attempts", status_code=201)
def create(body: AttemptIn, session: SessionDep, principal: PrincipalDep, now: NowDep) -> dict:
    require_candidate(principal, body.candidate_id)
    attempt = _call(runner.create_attempt, session, body.candidate_id, body.pattern_id)
    return runner.state(session, attempt, now)


@router.get("/attempts/{attempt_id}/state")
def state(attempt_id: str, session: SessionDep, now: NowDep) -> dict:
    return runner.state(session, _attempt(session, attempt_id), now)


@router.post("/attempts/{attempt_id}/sections/{index}/start")
def start(attempt_id: str, index: int, session: SessionDep, now: NowDep) -> dict:
    return _call(runner.start_section, session, _attempt(session, attempt_id), index, now)


@router.post("/attempts/{attempt_id}/responses")
def respond(attempt_id: str, body: ResponseIn, session: SessionDep, now: NowDep, response: Response) -> dict:
    view, created = _call(runner.record_response, session, _attempt(session, attempt_id), body.section, body.item_id,
                          body.chosen, now)
    response.status_code = 201 if created else 200
    return {**view, "locked": True, "created": created}


@router.post("/attempts/{attempt_id}/sections/{index}/submit")
def submit(attempt_id: str, index: int, session: SessionDep, now: NowDep) -> dict:
    return _call(runner.submit_section, session, _attempt(session, attempt_id), index, now)


@router.post("/attempts/{attempt_id}/abandon")
def abandon(attempt_id: str, session: SessionDep, now: NowDep) -> dict:
    return runner.abandon(session, _attempt(session, attempt_id), now)


@router.get("/attempts/{attempt_id}/analysis")
def analysis(attempt_id: str, session: SessionDep, now: NowDep) -> dict:
    return _call(runner.analysis, session, _attempt(session, attempt_id), now)


# ── Erase a student (the platform's erase convention) ────────────────────────


@router.delete("/candidate/{candidate_id}", tags=["rights"])
def erase_candidate(candidate_id: str, session: SessionDep, principal: PrincipalDep) -> dict:
    """Settings, "Delete everything": the student's attempts and answers go. The question bank is not theirs."""
    if principal is None or not (principal.is_self(candidate_id) or principal.role is Role.admin):
        raise HTTPException(status_code=403, detail="You can only erase your own data.")
    return {"erased": candidate_id, "removed": rights.erase(session, candidate_id)}
