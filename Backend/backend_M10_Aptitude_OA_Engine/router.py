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
"""
from __future__ import annotations

import hashlib
import hmac
import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from ai_core.guard import require_candidate
from ai_core.identity import Principal
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlmodel import Session

from . import bank, coding, db, runner
from .access import enforce_access
from .patterns import PATTERNS
from .tables import M10Attempt, M10Writer

router = APIRouter(prefix="/v1/oa", tags=["oa"], dependencies=[Depends(enforce_access)])
SessionDep = Annotated[Session, Depends(db.get_session)]
PrincipalDep = Annotated[Principal | None, Depends(enforce_access)]


def get_now() -> datetime:
    """The server's clock. A dependency so tests can move time without sleeping."""
    return datetime.now(UTC)


NowDep = Annotated[datetime, Depends(get_now)]


class WriterIn(BaseModel):
    writer: str | None = Field(default=None, min_length=32, max_length=100)


class AttemptIn(WriterIn):
    candidate_id: str
    pattern_id: str = Field(max_length=100)
    sections: list[int] | None = Field(default=None, max_length=10, description="practise only these sections")


class ResponseIn(WriterIn):
    section: int = Field(ge=0)
    marked: bool = False
    revision: str | None = None
    item_id: str = Field(min_length=1, max_length=100)
    chosen: str | None = Field(default=None, max_length=16, description="a letter or a typed number; null is blank")


def _attempt(db_: Session, attempt_id: str) -> M10Attempt:
    try:
        row = db_.get(M10Attempt, uuid.UUID(attempt_id))
    except ValueError:
        row = None
    if row is None:
        raise HTTPException(status_code=404, detail="No attempt with that id.")
    return row


def _writable(session: Session, attempt_id: str, body: WriterIn | None) -> M10Attempt:
    row = _attempt(session, attempt_id)
    owner = session.get(M10Writer, row.id)
    token = body.writer if body else None
    if owner and (not token or not hmac.compare_digest(owner.token_digest, hashlib.sha256(token.encode()).hexdigest())):
        raise HTTPException(status_code=403, detail="This tab is read-only. Continue in the tab that started the test.")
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
        if p.hidden:
            continue
        lock = bank.lock_state(p)
        out.append({"id": p.id, "name": p.name, "area": p.area, "built": True, "source_note": p.source_note,
                    "navigation": p.navigation, "locked": lock["locked"], "locked_reason": lock["reason"],
                    "ready": lock["ready"], "needed": lock["needed"], "draft_keys": lock["draft_keys"],
                    "sections": [{"name": s.name, "question_count": s.question_count, "duration_s": s.duration_s,
                                  "marks_correct": s.marks_correct, "marks_wrong": s.marks_wrong,
                                  "cutoff_pct": s.cutoff_pct, "navigation": p.for_section(i).navigation,
                                  "cutoff_source": s.cutoff_source if s.cutoff_pct else None}
                                 for i, s in enumerate(p.sections)]})
    return out


@router.get("/candidates/{candidate_id}/attempts")
def recent(candidate_id: str, session: SessionDep) -> list[dict]:
    return runner.attempts_of(session, candidate_id)


@router.post("/attempts", status_code=201)
def create(body: AttemptIn, session: SessionDep, principal: PrincipalDep, now: NowDep) -> dict:
    require_candidate(principal, body.candidate_id)
    attempt = _call(runner.create_attempt, session, body.candidate_id, body.pattern_id, body.writer, body.sections)
    return runner.state(session, attempt, now)


@router.get("/attempts/{attempt_id}/state")
def state(attempt_id: str, session: SessionDep, now: NowDep) -> dict:
    return runner.state(session, _attempt(session, attempt_id), now)


@router.post("/attempts/{attempt_id}/sections/{index}/start")
def start(attempt_id: str, index: int, session: SessionDep, now: NowDep, body: WriterIn | None = None) -> dict:
    return _call(runner.start_section, session, _writable(session, attempt_id, body), index, now)


@router.post("/attempts/{attempt_id}/responses")
def respond(attempt_id: str, body: ResponseIn, session: SessionDep, now: NowDep, response: Response) -> dict:
    attempt = _writable(session, attempt_id, body)
    view, created = _call(runner.record_response, session, attempt, body.section, body.item_id, body.chosen, now,
                          body.marked, body.revision)
    response.status_code = 201 if created else 200
    return {**view, "locked": view["navigation"] == "one_way", "created": created}


@router.post("/attempts/{attempt_id}/sections/{index}/submit")
def submit(attempt_id: str, index: int, session: SessionDep, now: NowDep, body: WriterIn | None = None) -> dict:
    return _call(runner.submit_section, session, _writable(session, attempt_id, body), index, now)


@router.post("/attempts/{attempt_id}/abandon")
def abandon(attempt_id: str, session: SessionDep, now: NowDep, body: WriterIn | None = None) -> dict:
    return runner.abandon(session, _writable(session, attempt_id, body), now)


@router.get("/attempts/{attempt_id}/analysis")
def analysis(attempt_id: str, session: SessionDep, now: NowDep) -> dict:
    return _call(runner.analysis, session, _attempt(session, attempt_id), now)


class ReportIn(BaseModel):
    item_id: str = Field(min_length=1, max_length=100)


@router.post("/attempts/{attempt_id}/sections/{index}/reports")
def report(attempt_id: str, index: int, body: ReportIn, session: SessionDep, now: NowDep) -> dict:
    return _call(runner.report_key, session, _attempt(session, attempt_id), index, body.item_id, now)


class DisconnectIn(WriterIn):
    began: datetime


@router.post("/attempts/{attempt_id}/sections/{index}/disconnect")
def disconnect(attempt_id: str, index: int, body: DisconnectIn, session: SessionDep, now: NowDep) -> dict:
    return _call(runner.disconnect, session, _writable(session, attempt_id, body), index, body.began, now)


@router.post("/attempts/{attempt_id}/sections/{index}/profile")
def save_profile(attempt_id: str, index: int, request: Request, session: SessionDep, now: NowDep) -> dict:
    identity = {k: v for k, v in request.headers.items() if k in {"authorization", "x-role", "x-candidate-id"}}
    return _call(runner.save_profile, session, _attempt(session, attempt_id), index, now, identity)


class CodingIn(WriterIn):
    problem: int = Field(ge=0, le=1)
    source: str = Field(min_length=1, max_length=20000)


@router.post("/attempts/{attempt_id}/coding/start")
def start_coding(attempt_id: str, session: SessionDep, now: NowDep, body: WriterIn | None = None) -> dict:
    return coding.start(session, _writable(session, attempt_id, body), now)


@router.post("/attempts/{attempt_id}/coding/submit")
def submit_coding(attempt_id: str, body: CodingIn, session: SessionDep, now: NowDep) -> dict:
    return coding.submit(session, _writable(session, attempt_id, body), body.problem, body.source, now)
