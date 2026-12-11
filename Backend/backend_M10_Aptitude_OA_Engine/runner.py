"""The attempt flow: create, start a section, answer in order, submit, review. The clock is the server's (plan 6.4).

Rules that live here, not in the screens:
  - the server sets ``started_at`` and the end; the client only displays a countdown and asks again to resync;
  - answers go in order and are locked in: no going back, no jumping ahead, no changing one (one-way navigation);
  - the time a question took is measured here, never reported by the client;
  - a section the student left running is submitted by the timer, and a refresh resumes with the true time left;
  - correct answers are shown only after the section has ended, and never inside a question.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta
from fractions import Fraction
from typing import Any

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from . import bank, coding, config, insight, profile
from . import scoring as sc
from . import timing as tm
from .generate.core import number
from .patterns import Pattern, pattern_of, slug
from .tables import (
    M10Attempt,
    M10Response,
    M10ResponseTrace,
    M10ReviewFlag,
    M10Section,
    M10SectionHealth,
    M10Writer,
)

DRAFT_NOTICE = ("Some answers in this section come from answer keys that a person has not reviewed yet. If you think "
                "one is wrong, trust your own reasoning and tell us. Results from this section are not added to your "
                "skill profile.")
HISTORY_ATTEMPTS = 20
COHORT_WINDOW = timedelta(days=90)
COHORT_CAP = 500
SAMPLE_NOTICE = ("Some of these are sample questions for trying out the practice. They are not from the real question "
                 "bank and have not been reviewed, so they say nothing about how you will do in a real test.")


class Refused(Exception):
    """Understood but not doable; the message is for the student and the status is the HTTP one."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


TYPED = re.compile(r"\d{1,12}(\.\d{1,2})?")


def _pattern(attempt: M10Attempt) -> Pattern:
    pattern = pattern_of(attempt.pattern_id)
    if pattern is None:
        raise Refused(410, "This kind of test is no longer offered.")
    return pattern


def create_attempt(db: Session, candidate_id: str, pattern_id: str, writer: str | None = None,
                   sections: list[int] | None = None) -> M10Attempt:
    pattern = pattern_of(pattern_id)
    if pattern is None:
        raise Refused(404, "No test pattern with that id.")
    wanted = sorted(set(sections)) if sections is not None else list(range(len(pattern.sections)))
    if not wanted or wanted[0] < 0 or wanted[-1] >= len(pattern.sections):
        raise Refused(422, "This test has no such section.")
    lock = bank.lock_state(pattern)
    if lock["locked"]:
        raise Refused(423, lock["reason"])                       # a locked area cannot even be started
    attempt = M10Attempt(candidate_id=candidate_id, pattern_id=pattern_id)
    db.add(attempt)
    db.flush()
    if writer:
        db.add(M10Writer(attempt_id=attempt.id, token_digest=hashlib.sha256(writer.encode()).hexdigest()))
    for i in wanted:
        db.add(M10Section(attempt_id=attempt.id, idx=i))
    db.commit()
    db.refresh(attempt)
    return attempt


def sections_of(db: Session, attempt: M10Attempt) -> list[M10Section]:
    return list(db.exec(select(M10Section).where(M10Section.attempt_id == attempt.id).order_by(col(M10Section.idx))))


def _section(db: Session, attempt: M10Attempt, idx: int) -> M10Section:
    for s in sections_of(db, attempt):
        if s.idx == idx:
            return s
    raise Refused(404, "This test has no such section.")


def responses_of(db: Session, attempt: M10Attempt, idx: int) -> list[M10Response]:
    return list(db.exec(select(M10Response).where(M10Response.attempt_id == attempt.id, M10Response.section_idx == idx)
                        .order_by(col(M10Response.position))))


def _clock(sec: M10Section, pattern: Pattern) -> tm.SectionClock:
    assert sec.started_at is not None
    return tm.SectionClock(sec.started_at, pattern.sections[sec.idx].duration_s)


def _finalize(db: Session, attempt: M10Attempt, sec: M10Section, now: datetime) -> M10Section:
    """The timer submits at the end whatever the client is doing (EC-10.3)."""
    if sec.status == "running" and _clock(sec, _pattern(attempt)).must_auto_submit(now):
        sec.status, sec.submitted_by = "submitted", "timer"
        sec.submitted_at = _clock(sec, _pattern(attempt)).ends_at
        db.add(sec)
    _close_if_done(db, attempt)
    db.commit()
    return sec


def _close_if_done(db: Session, attempt: M10Attempt) -> None:
    if attempt.status == "open" and all(s.status == "submitted" for s in sections_of(db, attempt)):
        attempt.status = "done"
        db.add(attempt)


def _public(item: dict, index: int) -> dict[str, Any]:
    return {"index": index, "id": item["id"], "stem": item["stem"], "options": item["options"],
            "kind": item.get("kind", "choice"), "unit": item.get("unit", ""),
            "sample": item["sample"], "draft": item.get("draft", False), "data": item.get("data")}


def _view(db: Session, attempt: M10Attempt, sec: M10Section, now: datetime) -> dict[str, Any]:
    pattern = _pattern(attempt)
    spec = pattern.sections[sec.idx]
    out: dict[str, Any] = {"attempt_id": str(attempt.id), "section": sec.idx, "name": spec.name, "status": sec.status,
                           "total": len(sec.item_ids) or spec.question_count, "duration_s": spec.duration_s,
                           "marking": {"correct": spec.marks_correct, "wrong": spec.marks_wrong},
                           "calculator_allowed": pattern.calculator_allowed, "skipped": 0,
                           "rough_sheet_prompt": pattern.rough_sheet_prompt,
                           "navigation": pattern.for_section(sec.idx).navigation, "answered": 0, "next_question": None,
                           "ends_at": None, "remaining_ms": None, "shortened_from": sec.shortened_from,
                           "uses_sample_items": False, "has_unreviewed": False, "notice": None}
    if sec.started_at is None:
        return out
    clock = _clock(sec, pattern)
    answered = responses_of(db, attempt, sec.idx)
    items = bank.items_for(sec.item_ids)
    out.update(rough_sheet_prompt=pattern.rough_sheet_prompt,
               skipped=sum(r.chosen is None for r in answered))
    out.update(answered=len(answered), ends_at=clock.ends_at.isoformat(), submitted_by=sec.submitted_by,
               remaining_ms=clock.remaining_ms(now) if sec.status == "running" else 0)
    out["uses_sample_items"] = any(items.get(i, {}).get("sample") for i in sec.item_ids)
    out["has_unreviewed"] = any(items.get(i, {}).get("draft") for i in sec.item_ids)
    out["notice"] = SAMPLE_NOTICE if out["uses_sample_items"] else (DRAFT_NOTICE if out["has_unreviewed"] else None)

    def question(index: int) -> dict:
        item_id = sec.item_ids[index]
        if item_id in items:
            return _public(items[item_id], index)
        return {"index": index, "id": item_id, "stem": "This question was withdrawn. Leave it blank to continue.",
                "options": {}, "kind": "choice", "unit": "", "draft": False, "sample": False, "data": None}

    if sec.status == "running" and out["navigation"] != "one_way":
        out["questions"] = [question(n) for n in range(len(sec.item_ids))]
        out["saved"] = {r.item_id: {"chosen": r.chosen, "revision": r.answered_at.isoformat(),
                                    "marked": db.get(M10ReviewFlag, r.id) is not None} for r in answered}
    if sec.status == "running" and len(answered) < len(sec.item_ids):
        n = len(answered)
        out["next_question"] = question(n)
    return out


def start_section(db: Session, attempt: M10Attempt, idx: int, now: datetime) -> dict[str, Any]:
    sec = _section(db, attempt, idx)
    sec = _finalize(db, attempt, sec, now)
    if sec.status == "running":
        return _view(db, attempt, sec, now)                      # a refresh resumes with the true time left (EC-10.1)
    if sec.status == "submitted":
        raise Refused(409, "This section has ended. Sections are locked once you have finished them.")
    if any(s.idx < idx and s.status != "submitted" for s in sections_of(db, attempt)):
        raise Refused(409, "Finish the earlier section first.")
    pattern = _pattern(attempt).for_section(idx)
    lock = bank.lock_state(pattern)
    if lock["locked"]:
        raise Refused(423, lock["reason"])                       # a key was pulled after the attempt began
    ids, short = bank.select_for(pattern, f"{attempt.id}:{idx}")
    if not ids:
        raise Refused(409, "There are no verified questions for this section yet, so it cannot start.")
    sec.status, sec.started_at, sec.item_ids, sec.shortened_from = "running", now, ids, short
    db.add(sec)
    db.commit()
    return _view(db, attempt, sec, now)


def state(db: Session, attempt: M10Attempt, now: datetime) -> dict[str, Any]:
    """The reconnect view: the server is the record, and it wins over anything the client held (plan 6.5)."""
    secs = [_finalize(db, attempt, s, now) for s in sections_of(db, attempt)]
    return {"attempt_id": str(attempt.id), "pattern_id": attempt.pattern_id,
            "writer_required": db.get(M10Writer, attempt.id) is not None,
            "pattern": _pattern(attempt).name, "status": attempt.status,
            "sections": [_view(db, attempt, s, now) for s in secs]}


def record_response(db: Session, attempt: M10Attempt, idx: int, item_id: str, chosen: str | None,
                    now: datetime, marked: bool = False, revision: str | None = None) -> tuple[dict[str, Any], bool]:
    """Returns (view, created). Answering a question already answered is a no-op: the first answer is locked in."""
    sec = _section(db, attempt, idx)
    sec = _finalize(db, attempt, sec, now)
    if sec.status == "not_started":
        raise Refused(409, "This section has not started.")
    mine = responses_of(db, attempt, idx)
    nav = _pattern(attempt).for_section(idx).navigation
    existing = next((r for r in mine if r.item_id == item_id), None)
    flag = db.get(M10ReviewFlag, existing.id) if existing and nav == "mark_review" else None
    if marked and nav != "mark_review":
        raise Refused(422, "This section does not allow review flags.")
    if existing and (nav == "one_way" or (existing.chosen == chosen and bool(flag) == marked)):
        return _view(db, attempt, sec, now), False
    # The timer submits at the end, but an answer within the two-second grace still counts (EC-10.14). A section the
    # student finished themselves, or abandoned, is closed for good.
    closed = sec.status == "submitted" and sec.submitted_by != "timer"
    if closed or not _clock(sec, _pattern(attempt)).accepts_response(now):
        raise Refused(409, "Time is up for this section, so this answer was not counted.")   # EC-10.14
    if item_id not in sec.item_ids:
        raise Refused(404, "That question is not in this section.")
    if existing and existing.answered_at.isoformat() != revision:
        raise Refused(409, "This answer changed. Refresh the section before editing it.")
    if nav == "one_way" and sec.item_ids[len(mine)] != item_id:
        raise Refused(409, "Questions are answered in order, and you cannot go back or jump ahead.")
    items = bank.items_for([item_id])
    if chosen is not None:
        chosen = chosen.strip().upper()
        item = items.get(item_id, {})
        if item.get("kind") == "numeric":
            if not TYPED.fullmatch(chosen) or number(Fraction(chosen)) is None:
                raise Refused(422, "Type a number above zero, with at most two decimal places.")
            chosen = number(Fraction(chosen))                  # 05.50 and 5.5 are the same answer
        elif chosen not in item.get("options", {}):
            raise Refused(422, "That is not one of this question's options.")
    started = max(r.answered_at for r in mine) if mine else sec.started_at
    spent = max(int((now - tm.aware(started)).total_seconds() * 1000), 0)    # type: ignore[arg-type]
    try:
        if existing:
            if existing.chosen != chosen:
                trace = db.get(M10ResponseTrace, existing.id) or M10ResponseTrace(response_id=existing.id,
                                                                                first_chosen=existing.chosen)
                trace.changes += 1
                db.add(trace)
            changed = db.execute(update(M10Response).where(
                M10Response.id == existing.id, M10Response.answered_at == existing.answered_at
            ).values(chosen=chosen, time_spent_ms=existing.time_spent_ms + spent,
                     answered_at=max(now, tm.aware(existing.answered_at) + timedelta(microseconds=1))))
            if changed.rowcount != 1:
                db.rollback()
                raise Refused(409, "This answer changed. Refresh before saving again.")
            row = existing
        else:
            row = M10Response(attempt_id=attempt.id, section_idx=idx, item_id=item_id,
                              position=sec.item_ids.index(item_id), chosen=chosen, time_spent_ms=spent, answered_at=now)
            db.add(row)
            db.flush()
        if marked and not flag:
            db.add(M10ReviewFlag(response_id=row.id))
        elif flag and not marked:
            db.delete(flag)
        db.commit()
    except IntegrityError:
        db.rollback()
        saved = next((r for r in responses_of(db, attempt, idx) if r.item_id == item_id), None)
        # The same save arriving twice at once is one save, not a conflict (FR-10.12).
        if saved and (nav == "one_way" or (saved.chosen == chosen
                                           and (db.get(M10ReviewFlag, saved.id) is not None) == marked)):
            return _view(db, attempt, sec, now), False
        raise Refused(409, "This answer changed. Refresh before saving again.") from None
    return _view(db, attempt, sec, now), existing is None


def submit_section(db: Session, attempt: M10Attempt, idx: int, now: datetime, by: str = "student") -> dict[str, Any]:
    sec = _finalize(db, attempt, _section(db, attempt, idx), now)
    if sec.status == "running":
        sec.status, sec.submitted_by, sec.submitted_at = "submitted", by, now
        db.add(sec)
        _close_if_done(db, attempt)
        db.commit()
    elif sec.status == "not_started":
        raise Refused(409, "This section has not started.")
    return _view(db, attempt, sec, now)


def abandon(db: Session, attempt: M10Attempt, now: datetime) -> dict[str, Any]:
    """Leaving still produces the analysis: a student who quits at question 8 still learns why (plan 2.2)."""
    for sec in sections_of(db, attempt):
        _finalize(db, attempt, sec, now)
        if sec.status == "running":
            sec.status, sec.submitted_by, sec.submitted_at = "submitted", "abandoned", now
            db.add(sec)
        elif sec.status == "not_started":
            sec.status, sec.submitted_by = "submitted", "abandoned"
            db.add(sec)
    if attempt.status == "open":                      # a finished test stays finished
        attempt.status = "abandoned"
        db.add(attempt)
    db.commit()
    return state(db, attempt, now)


def _responses(db: Session, attempt: M10Attempt, sec: M10Section) -> list[sc.Response]:
    """One response for every question served, answered or not, in the order served."""
    given = {r.item_id: r for r in responses_of(db, attempt, sec.idx)}
    return [sc.Response(i, given[i].chosen if i in given else None, given[i].time_spent_ms if i in given else None)
            for i in sec.item_ids]


def _history(db: Session, attempt: M10Attempt) -> dict[str, tuple[int, int]]:
    """topic -> (right, answered) over the student's earlier attempts: ended sections only, so that nothing about a
    section still running shows through."""
    earlier = db.exec(select(M10Attempt).where(M10Attempt.candidate_id == attempt.candidate_id,
                                               M10Attempt.created_at < attempt.created_at)
                      .order_by(col(M10Attempt.created_at).desc()).limit(HISTORY_ATTEMPTS)).all()
    out: dict[str, tuple[int, int]] = {}
    for a in earlier:
        for sec in sections_of(db, a):
            if sec.status != "submitted":
                continue
            items = bank.items_for(sec.item_ids)
            for r in responses_of(db, a, sec.idx):
                item = items.get(r.item_id)
                if item and r.chosen is not None:
                    right, total = out.get(item["topic"], (0, 0))
                    out[item["topic"]] = (right + (r.chosen == item["key"]), total + 1)
    return out


def _cohort(db: Session, attempt: M10Attempt, idx: int, now: datetime) -> list[float]:
    """Other students' percentages on this section: each one's latest ended attempt in the last 90 days. Empty until
    there are enough of them to compare with, so nothing is scored for a comparison that cannot be shown."""
    rows = db.exec(select(M10Attempt).where(M10Attempt.pattern_id == attempt.pattern_id,
                                            M10Attempt.candidate_id != attempt.candidate_id,
                                            M10Attempt.status != "open",
                                            M10Attempt.created_at >= now - COHORT_WINDOW)
                   .order_by(col(M10Attempt.created_at).desc())).all()
    latest: dict[str, M10Attempt] = {}
    for a in rows:
        latest.setdefault(a.candidate_id, a)
    if len(latest) < insight.COHORT_MIN:
        return []
    out = []
    for a in list(latest.values())[:COHORT_CAP]:
        sec = next((s for s in sections_of(db, a) if s.idx == idx), None)
        if sec is None:
            continue
        health = db.get(M10SectionHealth, sec.id)
        if not sec.item_ids or (health and health.longest_disconnect_s > sc.NETWORK_AFFECTED_S):
            continue
        keys = {i: it["key"] for i, it in bank.items_for(sec.item_ids).items()}
        spec = _pattern(a).sections[idx]
        scored = sc.SectionSpec(spec.name, len(sec.item_ids), spec.duration_s, spec.marks_correct, spec.marks_wrong)
        score = sc.score_section(scored, _responses(db, a, sec), keys, bank.banned_among(sec.item_ids))
        if score.percent is not None:
            out.append(score.percent)
    return out


def _previous(db: Session, attempt: M10Attempt, idx: int) -> dict | None:
    """The same section the last time this student took it (EC-10.12, AC-10.7)."""
    earlier = db.exec(select(M10Attempt).where(M10Attempt.candidate_id == attempt.candidate_id,
                                               M10Attempt.pattern_id == attempt.pattern_id,
                                               M10Attempt.created_at < attempt.created_at)
                      .order_by(col(M10Attempt.created_at).desc()).limit(HISTORY_ATTEMPTS)).all()
    for a in earlier:
        sec = next((s for s in sections_of(db, a) if s.idx == idx and s.status == "submitted" and s.item_ids), None)
        if sec is None:
            continue
        spec = _pattern(a).sections[idx]
        scored = sc.SectionSpec(spec.name, len(sec.item_ids), spec.duration_s, spec.marks_correct, spec.marks_wrong)
        keys = {i: it["key"] for i, it in bank.items_for(sec.item_ids).items()}
        responses = _responses(db, a, sec)
        score = sc.score_section(scored, responses, keys, bank.banned_among(sec.item_ids))
        if score.percent is not None:
            times = [r.time_spent_ms for r in responses if r.time_spent_ms is not None]
            return {"percent": score.percent, "longest_ms": max(times, default=None)}
    return None


def _changes(db: Session, given: dict, keys: dict[str, str]) -> dict:
    out = {"answers": 0, "right_to_wrong": 0, "wrong_to_right": 0}
    for item_id, r in given.items():
        trace = db.get(M10ResponseTrace, r.id)
        if trace is None or trace.first_chosen is None or trace.first_chosen == r.chosen:
            continue
        out["answers"] += 1
        before, after = trace.first_chosen == keys.get(item_id), r.chosen == keys.get(item_id)
        out["right_to_wrong"] += before and not after
        out["wrong_to_right"] += after and not before
    return out


def _notes(spec: sc.SectionSpec, score: sc.SectionScore, responses: list[sc.Response], disconnect: float) -> list[str]:
    notes = list(score.notes)
    if not score.recorded:                                           # EC-10.6: explain the format instead
        penalty = f"{-spec.marks_wrong:g} off for a wrong one" if spec.marks_wrong else "nothing off for a wrong one"
        notes.append(f"This section is {spec.question_count} questions in {spec.duration_s // 60} minutes: "
                     f"{spec.marks_correct:g} for a right answer, {penalty}. Answer even a few to get an analysis.")
    if sc.looks_random(responses):                                   # EC-10.5
        notes.append("This looks like random guessing: most answers came faster than the question can be read. "
                     "It is not added to your skill profile.")
    if disconnect > sc.NETWORK_AFFECTED_S:                           # EC-10.2
        notes.append("Your connection dropped for more than a minute, so this is left out of your skill profile and "
                     "percentile. Retake it whenever you like.")
    return notes


def analysis(db: Session, attempt: M10Attempt, now: datetime) -> dict[str, Any]:
    pattern = _pattern(attempt)
    secs = [_finalize(db, attempt, s, now) for s in sections_of(db, attempt)]
    if not any(s.status == "submitted" for s in secs):
        raise Refused(409, "The answers are shown once a section has ended.")
    if any(s.submitted_by == "timer" and _clock(s, pattern).accepts_response(now) for s in secs):
        raise Refused(409, "Final answers are being saved. Results will be ready in two seconds.")
    out_sections, sample_used, draft_used = [], False, False
    prior = _history(db, attempt)
    for sec in secs:
        if sec.status != "submitted" or not sec.item_ids:
            continue
        spec = pattern.sections[sec.idx]
        shown, banned = bank.shown_for(sec.item_ids), bank.banned_among(sec.item_ids)
        keys = {i: it["key"] for i, it in bank.items_for(sec.item_ids).items()}   # only servable keys decide marks
        given = {r.item_id: r for r in responses_of(db, attempt, sec.idx)}
        responses = _responses(db, attempt, sec)
        # What was served is what is scored: a section shortened to fewer questions is marked out of those.
        scored_spec = sc.SectionSpec(spec.name, len(sec.item_ids), spec.duration_s, spec.marks_correct,
                                     spec.marks_wrong, spec.marks_skipped, spec.cutoff_pct, spec.cutoff_source)
        score = sc.score_section(scored_spec, responses, keys, banned)
        health = db.get(M10SectionHealth, sec.id)
        disconnect = health.longest_disconnect_s if health else 0
        elig = sc.skill_graph_eligibility(score, responses, disconnect)
        has_draft = any(shown.get(i, {}).get("draft") for i in sec.item_ids)
        has_sample = any(shown.get(i, {}).get("sample") for i in sec.item_ids)
        reasons = list(elig.reasons) + (["some answer keys have not been reviewed yet"] if has_draft else []) + (
            ["sample questions"] if has_sample else [])
        qs = []
        for n, i in enumerate(sec.item_ids):
            it, r = shown.get(i), given.get(i)
            sample_used = sample_used or bool(it and it["sample"])
            draft_used = draft_used or bool(it and it.get("draft"))
            held = i in banned                                      # pulled for review: no key is shown, none counted
            qs.append({"index": n, "id": i, "stem": it["stem"] if it else None, "options": it["options"] if it else {},
                       "chosen": r.chosen if r else None, "answered": r is not None,
                       "correct_key": None if held or not it else it["key"], "under_review": held,
                       "correct": (None if held or not it or not r or r.chosen is None else r.chosen == it["key"]),
                       "time_spent_ms": r.time_spent_ms if r else None, "sample": bool(it and it["sample"]),
                       "draft": bool(it and it.get("draft")), "topic": it["topic"] if it else None,
                       "data": it.get("data") if it else None,
                       "kind": it.get("kind", "choice") if it else "choice",
                       "explanation": None if held or not it else it.get("explanation"),
                       "mistake": (None if held or not it or not r else it.get("traps", {}).get(r.chosen))})
        facts = [{"index": x["index"], "topic": x["topic"], "time_ms": x["time_spent_ms"],
                  "outcome": ("held" if x["under_review"] or x["correct_key"] is None else
                              "unreached" if not x["answered"] else
                              "blank" if x["chosen"] is None else "right" if x["correct"] else "wrong")}
                 for x in qs]
        standing = None
        if score.percent is not None and not has_sample and disconnect <= sc.NETWORK_AFFECTED_S:
            standing = insight.percentile(score.percent, _cohort(db, attempt, sec.idx, now))
        told = insight.analyse(scored_spec, facts, prior)
        weak = [t["topic"] for t in told["topics"] if t["quadrant"] != "fast_right" and t["topic"]]
        drills = [{"id": f"drill:{slug(t)}", "name": f"Drill: {t}"} for t in weak if pattern_of(f"drill:{slug(t)}")]
        out_sections.append({
            "insight": told, "percentile": standing, "drills": drills[:3],
            "previous": _previous(db, attempt, sec.idx), "changes": _changes(db, given, keys),
            "section": sec.idx, "name": spec.name, "submitted_by": sec.submitted_by,
            "shortened_from": sec.shortened_from,
            "score": {"marks": score.marks, "max_marks": score.max_marks, "correct": score.correct,
                      "wrong": score.wrong, "skipped": score.skipped, "percent": score.percent,
                      "recorded": score.recorded, "not_recorded_reason": score.not_recorded_reason,
                      "notes": _notes(scored_spec, score, responses, disconnect),
                      "cleared_cutoff": score.cleared_cutoff},
            "median_time_ms": sc.median_time_ms(responses), "questions": qs,
            "skill_graph": {"written": bool(health and health.profile_written),
                            "eligible": elig.skill_graph and not reasons, "reasons": reasons,
                            "note": ("Saved to your skill profile." if health and health.profile_written else
                                     "; ".join(reasons) if reasons else "Ready to save to your skill profile.")},
        })
    coding_ready = pattern.id == "full_practice" and attempt.status == "done" and len(secs) == len(pattern.sections)
    rounds = coding.rows_of(db, attempt) if pattern.id == "full_practice" else []
    return {"attempt_id": str(attempt.id), "pattern": pattern.name, "status": attempt.status,
            "coding_available": coding_ready, "coding": coding.view(rounds, now) if rounds else None,
            "sections": out_sections, "uses_sample_items": sample_used,
            "has_unreviewed": draft_used,
            "notice": SAMPLE_NOTICE if sample_used else (DRAFT_NOTICE if draft_used else None),
            "allow_sample": config.ALLOW_SAMPLE, "source_note": pattern.source_note}


def attempts_of(db: Session, candidate_id: str, limit: int = 10) -> list[dict[str, Any]]:
    rows = db.exec(select(M10Attempt).where(M10Attempt.candidate_id == candidate_id)
                   .order_by(col(M10Attempt.created_at).desc()).limit(limit)).all()
    names = {a.pattern_id: p.name if (p := pattern_of(a.pattern_id)) else a.pattern_id for a in rows}
    return [{"attempt_id": str(a.id), "pattern": names[a.pattern_id], "status": a.status,
             "created_at": tm.aware(a.created_at).isoformat()} for a in rows]


def report_key(db: Session, attempt: M10Attempt, idx: int, item_id: str, now: datetime) -> dict:
    sec = _finalize(db, attempt, _section(db, attempt, idx), now)
    if sec.status != "submitted" or item_id not in sec.item_ids:
        raise Refused(409, "Only a question from your completed section can be reported.")
    bank.report_key(item_id)
    return {"under_review": True}


def disconnect(db: Session, attempt: M10Attempt, idx: int, began: datetime, now: datetime) -> dict:
    sec = _section(db, attempt, idx)
    if not sec.started_at:
        raise Refused(409, "This section has not started.")
    end = min(tm.aware(now), tm.aware(sec.submitted_at)) if sec.submitted_at else now
    duration = tm.disconnect_seconds([(began, end)], _clock(sec, _pattern(attempt)))
    health = db.get(M10SectionHealth, sec.id) or M10SectionHealth(section_id=sec.id)
    health.longest_disconnect_s = max(health.longest_disconnect_s, duration)
    db.add(health)
    db.commit()
    return {"network_affected": health.longest_disconnect_s > sc.NETWORK_AFFECTED_S}


def save_profile(db: Session, attempt: M10Attempt, idx: int, now: datetime, identity: dict) -> dict:
    sec = _section(db, attempt, idx)
    section = next((s for s in analysis(db, attempt, now)["sections"] if s["section"] == idx), None)
    if not section or not section["skill_graph"]["eligible"]:
        raise Refused(409, "Only eligible results from a completed section can be saved.")
    health = db.get(M10SectionHealth, sec.id) or M10SectionHealth(section_id=sec.id)
    if not health.profile_written:
        written, note = profile.publish(attempt.candidate_id, attempt.id, section, identity)
        if not written:
            return {"written": False, "note": note}
        health.profile_written = True
        db.add(health)
        db.commit()
    return {"written": True, "note": "Saved to your skill profile."}
