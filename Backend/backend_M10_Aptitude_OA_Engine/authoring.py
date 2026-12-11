"""Internal template-authoring endpoints. Preview includes answer keys, so require platform service credentials."""
from typing import Annotated

from ai_core.service import require_service
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from . import bank, db, metrics
from .generate import core

router = APIRouter(prefix="/v1/oa/templates", dependencies=[Depends(require_service)], tags=["authoring"])


def known(template_id: str) -> str:
    if template_id not in core.TEMPLATES:
        raise HTTPException(404, "Unknown template.")
    return template_id


@router.get("/{template_id}/preview")
def preview(template_id: str, seed: Annotated[int, Query(ge=0, le=999_999_999_999)] = 0) -> list[dict]:
    return [core.make(i) for i in core.item_ids(known(template_id), seed)]


@router.post("/{template_id}/verify")
def verify(template_id: str) -> dict:
    name = known(template_id)
    count = 0
    for seed in range(200):
        for item_id in core.item_ids(name, seed):
            question, draft = core.make(item_id), core.draft(item_id)
            passing = [k for k, v in draft.values_by_label.items() if draft.is_correct(v)]
            if passing != [question["key"]] or len(set(question["options"].values())) != 4:
                raise HTTPException(422, f"Verification failed for {item_id}.")
            count += 1
    return {"template_id": name, "verified_seeds": 200, "verified_items": count}


internal = APIRouter(prefix="/v1/oa/internal", dependencies=[Depends(require_service)], tags=["authoring"])


@internal.get("/reports")
def reports() -> list[str]:
    return bank.reports()


@internal.delete("/reports/{target}")
def release(target: str) -> dict:
    if not bank.release(target):
        raise HTTPException(404, "Nothing with that id is reported.")
    return {"released": target}


@internal.get("/metrics")
def measures(session: Annotated[Session, Depends(db.get_session)]) -> dict:
    return metrics.measure(session)
