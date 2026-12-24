"""Erase one student: every attempt, with its sections, its answers and where its Skill Graph write stood."""
from __future__ import annotations

from sqlalchemy import delete
from sqlmodel import Session, select

from .tables import M10Attempt, M10Response, M10Section, M10SkillWrite


def erase(db: Session, candidate_id: str) -> int:
    """All of it or none of it. Returns how many rows went; erasing nothing is not an error."""
    attempts = select(M10Attempt.id).where(M10Attempt.candidate_id == candidate_id)
    sections = select(M10Section.id).where(M10Section.attempt_id.in_(attempts))
    gone = 0
    for rows in (delete(M10SkillWrite).where(M10SkillWrite.section_id.in_(sections)),
                 delete(M10Response).where(M10Response.attempt_id.in_(attempts)),
                 delete(M10Section).where(M10Section.attempt_id.in_(attempts)),
                 delete(M10Attempt).where(M10Attempt.candidate_id == candidate_id)):
        gone += db.exec(rows).rowcount
    db.commit()
    return gone
