"""Settings, "Delete everything", reaches this module (25 December 2026). It kept a student's rows and had no route."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, func
from sqlmodel import Session, SQLModel, create_engine, select

from backend_M10_Aptitude_OA_Engine import rights
from backend_M10_Aptitude_OA_Engine import tables as t
from backend_M10_Aptitude_OA_Engine.app import app

RIYA, ASHA = "erase-riya", "erase-asha"


def headers(role, cid):
    return {"X-Role": role, "X-Candidate-Id": cid}


@pytest.fixture()
def db():
    """A database of its own that checks references, as Postgres does, so a wrong order fails here."""
    engine = create_engine("sqlite://")
    event.listen(engine, "connect", lambda c, _: c.execute("PRAGMA foreign_keys=ON"))
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s


def counts(db):
    return {name: db.exec(select(func.count()).select_from(table)).one()
            for name, table in SQLModel.metadata.tables.items() if name.startswith("m10_")}


def seed(db, cid):
    """One row in every table for this student."""
    attempt = t.M10Attempt(candidate_id=cid, pattern_id="p")
    db.add(attempt)
    db.commit()
    section = t.M10Section(attempt_id=attempt.id, idx=0)
    db.add(section)
    db.commit()
    db.add_all([t.M10Response(attempt_id=attempt.id, section_idx=0, item_id="i", position=0),
                t.M10SkillWrite(section_id=section.id)])
    db.commit()


@pytest.mark.gate
def test_every_table_loses_this_students_rows_and_nobody_elses(db):
    seed(db, RIYA)
    seed(db, ASHA)
    assert set(counts(db).values()) == {2}, "a table was added: seed it here and erase it"

    rights.erase(db, RIYA)

    assert set(counts(db).values()) == {1}
    assert rights.erase(db, RIYA) == 0


@pytest.mark.gate
def test_only_the_student_or_an_administrator_may_ask():
    with TestClient(app) as client:
        ask = lambda role, cid: client.delete(f"/v1/oa/candidate/{RIYA}", headers=headers(role, cid)).status_code  # noqa: E731
        assert ask("student", ASHA) == 403
        assert ask("tpo", ASHA) == 403
        assert ask("student", RIYA) == 200
        assert ask("admin", ASHA) == 200
        assert client.delete(f"/v1/oa/candidate/{RIYA}").status_code in (401, 403)
