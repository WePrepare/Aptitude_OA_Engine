"""M10's tables, all ``m10_``. The answer key is never stored on a row: it is looked up at scoring time from the bank,
so a corrected or quarantined key changes the score on the next read (EC-10.8) with nothing to migrate."""
from __future__ import annotations

import uuid
from datetime import datetime

from ai_core.timeutil import utcnow
from sqlalchemy import JSON, Column, UniqueConstraint
from sqlmodel import Field, SQLModel


class M10Attempt(SQLModel, table=True):
    __tablename__ = "m10_attempt"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    candidate_id: str = Field(index=True)
    pattern_id: str
    status: str = "open"                              # open | done | abandoned
    created_at: datetime = Field(default_factory=utcnow, index=True)


class M10Section(SQLModel, table=True):
    __tablename__ = "m10_section"
    __table_args__ = (UniqueConstraint("attempt_id", "idx", name="uq_m10_section"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    attempt_id: uuid.UUID = Field(index=True, foreign_key="m10_attempt.id")
    idx: int
    status: str = "not_started"                       # not_started | running | submitted
    started_at: datetime | None = None
    submitted_at: datetime | None = None
    submitted_by: str | None = None                   # student | timer | abandoned
    item_ids: list = Field(default_factory=list, sa_column=Column(JSON))
    shortened_from: int | None = None                 # EC-10.9: the section had fewer verified questions than planned


class M10Response(SQLModel, table=True):
    __tablename__ = "m10_response"
    __table_args__ = (UniqueConstraint("attempt_id", "section_idx", "item_id", name="uq_m10_response"),)

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    attempt_id: uuid.UUID = Field(index=True, foreign_key="m10_attempt.id")
    section_idx: int
    item_id: str
    position: int                                     # 0-based order the student answered in
    chosen: str | None = None                         # None: the student chose to leave it blank
    time_spent_ms: int = 0                            # measured by the server, never reported by the client
    answered_at: datetime = Field(default_factory=utcnow)


class M10SkillWrite(SQLModel, table=True):
    """Where a section's Skill Graph write stands (FR-10.18). A new table rather than a column on `m10_section`, so
    an existing database needs no migration. `pending` is retried when that analysis is opened
    again, and when a later one of the same student's gets through."""

    __tablename__ = "m10_skill_write"

    section_id: uuid.UUID = Field(primary_key=True, foreign_key="m10_section.id")
    status: str = "pending"                           # written | pending | ineligible
    detail: str = ""
    attempts: int = 0
    updated_at: datetime = Field(default_factory=utcnow)
