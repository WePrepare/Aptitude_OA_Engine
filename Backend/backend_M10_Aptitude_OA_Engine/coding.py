"""Optional M07 round following the combined assessment: two problems, one 15-minute clock, one needed to pass.
Only M07 holds the problems, runs the code and grades it."""
import json
import os
import random
from datetime import datetime, timedelta
from urllib.request import Request, urlopen

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from .tables import M10Attempt, M10CodingRound, M10Section
from .timing import GRACE_S, aware


def request(path: str, body: dict | None = None, token: str = "") -> dict:
    base = os.getenv("M07_BASE_URL", "http://127.0.0.1:8107").rstrip("/")
    req = Request(f"{base}/v1/coding/{path}", data=json.dumps(body).encode() if body is not None else None,
                  headers={"Content-Type": "application/json", "X-Turn-Token": token})
    try:
        with urlopen(req, timeout=45) as response:
            return json.load(response)
    except (OSError, ValueError) as e:
        raise HTTPException(503, "The coding judge is unavailable. Your aptitude results are saved.") from e


PROBLEMS = 2
NEEDED = 1


def rows_of(db: Session, attempt: M10Attempt) -> list[M10CodingRound]:
    return list(db.exec(select(M10CodingRound).where(M10CodingRound.attempt_id == attempt.id)
                        .order_by(col(M10CodingRound.number))))


def view(rows: list[M10CodingRound], now: datetime) -> dict:
    ends = aware(rows[0].ends_at)
    return {"ends_at": ends.isoformat(), "remaining_ms": max(0, int(1000 * (ends - aware(now)).total_seconds())),
            "needed": NEEDED, "solved": sum(r.solved for r in rows),
            "problems": [{"number": r.number, "prompt": r.prompt, "score": r.score, "solved": r.solved} for r in rows]}


def _choose(attempt: M10Attempt) -> list[str]:
    listed = request("problems")
    rng = random.Random(str(attempt.id))
    easy = [p["id"] for p in listed if p.get("difficulty") == "Easy"]
    rest = [p["id"] for p in listed if p.get("difficulty") != "Easy"]
    picked = [rng.choice(group) for group in (easy, rest) if group]
    if len(picked) < PROBLEMS:
        picked = rng.sample([p["id"] for p in listed], min(PROBLEMS, len(listed)))
    if not picked:
        raise HTTPException(503, "The coding judge has no problems to offer.")
    return picked


def start(db: Session, attempt: M10Attempt, now: datetime) -> dict:
    sections = db.exec(select(M10Section).where(M10Section.attempt_id == attempt.id)).all()
    if attempt.pattern_id != "full_practice" or attempt.status != "done" or len(sections) < 3:
        raise HTTPException(409, "Complete the combined aptitude assessment first.")
    rows = rows_of(db, attempt)
    if not rows:
        for number, question_id in enumerate(_choose(attempt)):
            turn = request("turns", {"question_id": question_id, "mode": "mock", "language": "python"})
            if not turn.get("executed"):
                raise HTTPException(503, "The coding judge needs a working Python runner.")
            problem = turn["problem"]
            db.add(M10CodingRound(attempt_id=attempt.id, number=number, turn_id=turn["turn_id"], token=turn["token"],
                                  prompt={k: problem[k] for k in ("title", "statement", "starter_code", "examples")},
                                  ends_at=now + timedelta(minutes=15)))
        try:
            db.commit()
        except IntegrityError:                  # started twice at once: the first one stands
            db.rollback()
        rows = rows_of(db, attempt)
    return view(rows, now)


def _solved(report: dict) -> bool:
    """Every graded test passed."""
    tiers = [t for name, t in (report.get("tiers") or {}).items() if name in ("visible", "hidden", "adversarial")]
    total = sum(t.get("total", 0) for t in tiers)
    return total > 0 and sum(t.get("passed", 0) for t in tiers) == total


def submit(db: Session, attempt: M10Attempt, number: int, source: str, now: datetime) -> dict:
    rows = rows_of(db, attempt)
    row = next((r for r in rows if r.number == number), None)
    if row is None:
        raise HTTPException(409, "Start the coding round first.")
    if row.score is None:
        # Recover a score even when M07 accepted a previous submit but its reply was lost.
        remote = request(row.turn_id, token=row.token)
        result = remote.get("report") if remote.get("submitted") else None
        if result is None:
            if aware(now) > aware(row.ends_at) + timedelta(seconds=GRACE_S):
                raise HTTPException(409, "Time is up for this coding section.")
            reply = request(f"{row.turn_id}/submit", {"language": "python", "source": source}, row.token)
            if reply.get("status") != "submitted":
                raise HTTPException(422, "The judge could not grade this submission. Check the code and try again.")
            result = reply["report"]
        row.score, row.solved = float(result["total"]), _solved(result)
        db.add(row)
        db.commit()
    return view(rows_of(db, attempt), now)
