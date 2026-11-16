"""Who is asking, declared once on the ROUTER. An attempt id in the path is resolved to its student, so knowing an id is
never enough; an unknown id resolves to ``None`` and the handler 404s, so a stranger cannot learn which ids exist."""
from __future__ import annotations

import uuid

from ai_core.guard import candidate_guard
from ai_core.identity import Principal
from fastapi import Depends, Request
from sqlmodel import Session

from .db import get_session
from .tables import M10Attempt


def attempt_owner(db: Session, attempt_id: str) -> str | None:
    try:
        row = db.get(M10Attempt, uuid.UUID(str(attempt_id)))
    except ValueError:
        return None
    return row.candidate_id if row else None


def enforce_access(request: Request, db: Session = Depends(get_session)) -> Principal | None:
    return candidate_guard({"attempt_id": lambda a: attempt_owner(db, a)})(request)


__all__ = ["attempt_owner", "enforce_access"]
