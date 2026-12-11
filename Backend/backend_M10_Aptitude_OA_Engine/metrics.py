"""The tracked acceptance metrics (spec section 13): counts from the module's own tables, no student named."""
from __future__ import annotations

from sqlmodel import Session, col, select

from . import bank
from .tables import M10Attempt, M10Response, M10Section


def measure(db: Session) -> dict:
    sections = db.exec(select(M10Section)).all()
    started = [s for s in sections if s.started_at is not None]
    finished = sum(s.submitted_by in ("student", "timer") for s in started)
    served = sum(len(s.item_ids) for s in started)

    longest: dict = {}
    for r in db.exec(select(M10Response)):
        longest[r.attempt_id] = max(longest.get(r.attempt_id, 0), r.time_spent_ms)
    history: dict[tuple[str, str], list[int]] = {}
    for a in db.exec(select(M10Attempt).order_by(col(M10Attempt.created_at))):
        if a.id in longest:
            history.setdefault((a.candidate_id, a.pattern_id), []).append(longest[a.id])
    # AC-10.7: of students with two or more attempts at a test, how many spent less on their longest question.
    repeats = [times for times in history.values() if len(times) >= 2]

    def share(part: int, whole: int) -> float | None:
        return round(part / whole, 4) if whole else None

    return {
        "section_completion_rate": share(finished, len(started)), "sections_started": len(started),
        "time_behaviour_changed": share(sum(t[-1] < t[0] for t in repeats), len(repeats)),
        "students_repeating": len(repeats),
        "reported_key_rate": share(len(bank.reports()), served), "questions_served": served,
    }
