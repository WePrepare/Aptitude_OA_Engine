"""The attempt flow: create, start a section, answer in order, submit, review. The clock is the server's (plan 6.4).

Rules that live here, not in the screens:
  - the server sets ``started_at`` and the end; the client only displays a countdown and asks again to resync;
  - answers go in order and are locked in: no going back, no jumping ahead, no changing one (one-way navigation);
  - the time a question took is measured here, never reported by the client;
  - a section the student left running is submitted by the timer, and a refresh resumes with the true time left;
  - correct answers are shown only after the section has ended, and never inside a question.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlmodel import Session, col, select

from . import bank, config, insight, skill_graph
from . import scoring as sc
from . import timing as tm
from .patterns import PATTERNS, Pattern
from .tables import M10Attempt, M10Response, M10Section, M10SkillWrite

DRAFT_NOTICE = ("Some answers in this section come from answer keys that a person has not reviewed yet. If you think "
                "one is wrong, trust your own reasoning. Results from this section are not added to your skill "
                "profile.")
HISTORY_ATTEMPTS = 20
COHORT_WINDOW = timedelta(days=90)
COHORT_CAP = 500
#: How many earlier results that never reached the skill profile are tried again after one gets through.
WAITING_AT_ONCE = 5
SAMPLE_NOTICE = ("Some of these are sample questions for trying out the practice. They are not from the real question "
                 "bank and have not been reviewed, so they say nothing about how you will do in a real test.")


class Refused(Exception):
    """Understood but not doable; the message is for the student and the status is the HTTP one."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def _pattern(attempt: M10Attempt) -> Pattern:
    return PATTERNS[attempt.pattern_id]


def create_attempt(db: Session, candidate_id: str, pattern_id: str) -> M10Attempt:
    if pattern_id not in PATTERNS:
        raise Refused(404, "No test pattern with that id.")
    lock = bank.lock_state(PATTERNS[pattern_id])
    if lock["locked"]:
        raise Refused(423, lock["reason"])                       # a locked area cannot even be started
    attempt = M10Attempt(candidate_id=candidate_id, pattern_id=pattern_id)
    db.add(attempt)
    db.flush()
    for i, _ in enumerate(PATTERNS[pattern_id].sections):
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
            "sample": item["sample"], "draft": item.get("draft", False), "data": item.get("data")}


def _view(db: Session, attempt: M10Attempt, sec: M10Section, now: datetime) -> dict[str, Any]:
    pattern = _pattern(attempt)
    spec = pattern.sections[sec.idx]
    out: dict[str, Any] = {"attempt_id": str(attempt.id), "section": sec.idx, "name": spec.name, "status": sec.status,
                           "total": len(sec.item_ids) or spec.question_count, "duration_s": spec.duration_s,
                           "marking": {"correct": spec.marks_correct, "wrong": spec.marks_wrong},
                           "navigation": pattern.navigation, "answered": 0, "next_question": None,
                           "ends_at": None, "remaining_ms": None, "shortened_from": sec.shortened_from,
                           "uses_sample_items": False, "has_unreviewed": False, "notice": None}
    if sec.status == "not_started":
        return out
    clock = _clock(sec, pattern)
    answered = responses_of(db, attempt, sec.idx)
    items = bank.items_for(sec.item_ids)
    out.update(answered=len(answered), ends_at=clock.ends_at.isoformat(), submitted_by=sec.submitted_by,
               remaining_ms=clock.remaining_ms(now) if sec.status == "running" else 0)
    out["uses_sample_items"] = any(items.get(i, {}).get("sample") for i in sec.item_ids)
    out["has_unreviewed"] = any(items.get(i, {}).get("draft") for i in sec.item_ids)
    out["notice"] = SAMPLE_NOTICE if out["uses_sample_items"] else (DRAFT_NOTICE if out["has_unreviewed"] else None)
    if sec.status == "running" and len(answered) < len(sec.item_ids):
        n = len(answered)
        item = items.get(sec.item_ids[n])
        out["next_question"] = _public(item, n) if item else None
    return out


def start_section(db: Session, attempt: M10Attempt, idx: int, now: datetime) -> dict[str, Any]:
    sec = _section(db, attempt, idx)
    sec = _finalize(db, attempt, sec, now)
    if sec.status == "running":
        return _view(db, attempt, sec, now)                      # a refresh resumes with the true time left (EC-10.1)
    if sec.status == "submitted":
        raise Refused(409, "This section has ended. Sections are locked once you have finished them.")
    if idx > 0 and _section(db, attempt, idx - 1).status != "submitted":
        raise Refused(409, "Finish the earlier section first.")
    pattern = _pattern(attempt)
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
            "pattern": PATTERNS[attempt.pattern_id].name, "status": attempt.status,
            "sections": [_view(db, attempt, s, now) for s in secs]}


def record_response(db: Session, attempt: M10Attempt, idx: int, item_id: str, chosen: str | None,
                    now: datetime) -> tuple[dict[str, Any], bool]:
    """Returns (view, created). Answering a question already answered is a no-op: the first answer is locked in."""
    sec = _section(db, attempt, idx)
    sec = _finalize(db, attempt, sec, now)
    if sec.status == "not_started":
        raise Refused(409, "This section has not started.")
    mine = responses_of(db, attempt, idx)
    if item_id in {r.item_id for r in mine}:
        return _view(db, attempt, sec, now), False
    # The timer submits at the end, but an answer within the two-second grace still counts (EC-10.14). A section the
    # student finished themselves, or abandoned, is closed for good.
    closed = sec.status == "submitted" and sec.submitted_by != "timer"
    if closed or not _clock(sec, _pattern(attempt)).accepts_response(now):
        raise Refused(409, "Time is up for this section, so this answer was not counted.")   # EC-10.14
    if item_id not in sec.item_ids:
        raise Refused(404, "That question is not in this section.")
    if sec.item_ids[len(mine)] != item_id:
        raise Refused(409, "Questions are answered in order, and you cannot go back or jump ahead.")
    items = bank.items_for([item_id])
    if chosen is not None:
        chosen = chosen.strip().upper()
        if chosen not in items.get(item_id, {}).get("options", {}):
            raise Refused(422, "That is not one of this question's options.")
    started = mine[-1].answered_at if mine else sec.started_at
    spent = max(int((now - tm.aware(started)).total_seconds() * 1000), 0)    # type: ignore[arg-type]
    db.add(M10Response(attempt_id=attempt.id, section_idx=idx, item_id=item_id, position=len(mine), chosen=chosen,
                       time_spent_ms=spent, answered_at=now))
    db.commit()
    return _view(db, attempt, sec, now), True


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
    """Leaving still produces the analysis: a student who quits at question 8 still learns why (plan 2.2). Leaving a
    test that has already ended changes nothing: it was finished, not left."""
    secs = [_finalize(db, attempt, sec, now) for sec in sections_of(db, attempt)]
    if attempt.status != "open":
        return state(db, attempt, now)
    for sec in secs:
        if sec.status == "running":
            sec.status, sec.submitted_by, sec.submitted_at = "submitted", "abandoned", now
            db.add(sec)
        elif sec.status == "not_started":
            sec.status, sec.submitted_by = "submitted", "abandoned"
            db.add(sec)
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


#: (section, what was pulled from it, the bank's version) -> its percentage. An ended section's answers never change,
#: so only a pulled question or a corrected key can move it.
_PERCENT: dict[tuple[uuid.UUID, frozenset[str], tuple[int, int]], float | None] = {}
_PERCENT_MAX = 50_000


def _percent(db: Session, attempt: M10Attempt, sec: M10Section) -> float | None:
    key = (sec.id, bank.banned_among(sec.item_ids), bank.keys_version())
    if key not in _PERCENT:
        if len(_PERCENT) >= _PERCENT_MAX:
            _PERCENT.clear()
        _PERCENT[key] = _marked(db, attempt, sec).score.percent
    return _PERCENT[key]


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
    kept = {a.id: a for a in list(latest.values())[:COHORT_CAP]}
    secs = db.exec(select(M10Section).where(col(M10Section.attempt_id).in_(list(kept)), M10Section.idx == idx)).all()
    percents = (_percent(db, kept[sec.attempt_id], sec) for sec in secs if sec.item_ids)
    return [p for p in percents if p is not None]


@dataclass(frozen=True)
class Marked:
    """One ended section, marked: what was served is what is scored, so a shortened section is marked out of that."""
    spec: sc.SectionSpec
    responses: list[sc.Response]
    score: sc.SectionScore
    has_draft: bool
    has_sample: bool
    reasons: list[str]                                # why it may not go to the skill profile


def _usual_options(shown: dict[str, dict]) -> int:
    """How many options a question here usually has: most verbal ones have five, so a blind guess is one in five."""
    counts = [len(it["options"]) for it in shown.values()]
    return round(sum(counts) / len(counts)) if counts else 4


def _marked(db: Session, attempt: M10Attempt, sec: M10Section) -> Marked:
    spec = _pattern(attempt).sections[sec.idx]
    shown = bank.shown_for(sec.item_ids)
    keys = {i: it["key"] for i, it in bank.items_for(sec.item_ids).items()}   # only servable keys decide marks
    responses = _responses(db, attempt, sec)
    scored = sc.SectionSpec(spec.name, len(sec.item_ids), spec.duration_s, spec.marks_correct, spec.marks_wrong,
                            spec.marks_skipped, spec.cutoff_pct, spec.cutoff_source, _usual_options(shown))
    score = sc.score_section(scored, responses, keys, bank.banned_among(sec.item_ids))
    has_draft = any(shown.get(i, {}).get("draft") for i in sec.item_ids)
    has_sample = any(shown.get(i, {}).get("sample") for i in sec.item_ids)
    reasons = list(sc.skill_graph_eligibility(score, responses).reasons) + (
        ["some answer keys have not been reviewed yet"] if has_draft else []) + (
        ["sample questions"] if has_sample else [])
    return Marked(scored, responses, score, has_draft, has_sample, reasons)


def _deliver(db: Session, attempt: M10Attempt, sec: M10Section, marked: Marked) -> skill_graph.Outcome:
    pattern, score, reasons = _pattern(attempt), marked.score, marked.reasons
    counted = score.correct + score.wrong + score.skipped
    return skill_graph.deliver(
        db, candidate_id=attempt.candidate_id, attempt_id=attempt.id, section_id=sec.id, area=pattern.area,
        section_name=pattern.sections[sec.idx].name, correct=score.correct, wrong=score.wrong, blank=score.skipped,
        median_ms=sc.median_time_ms(marked.responses), observed_at=sec.submitted_at or attempt.created_at,
        blockers=reasons if counted else reasons + ["nothing was marked"])


def _skill_graph(db: Session, attempt: M10Attempt, sec: M10Section, marked: Marked) -> dict[str, Any]:
    """FR-10.18: write an eligible section to the Skill Graph, or say why it was not written."""
    out = _deliver(db, attempt, sec, marked)
    note = {"written": "This section was added to your skill profile.",
            "pending": "Your skill profile could not be reached; this section will be added when it can.",
            "ineligible": "This section was not added to your skill profile: " + out.detail + "."}[out.status]
    if out.detail == skill_graph.NO_CONSENT:                    # reached, and it said no: do not blame the connection
        note = ("This section is not in your skill profile, because you have not agreed to your practice being "
                "remembered. You can agree in Settings, then open this page again.")
    return {"written": out.written, "status": out.status, "eligible": out.status != "ineligible",
            "reasons": marked.reasons, "detail": out.detail, "note": note}


def _send_waiting(db: Session, attempt: M10Attempt) -> None:
    """This student's earlier results that never reached the skill profile. Tried when one has just got through, and
    stopped at the first that does not, so an outage costs one wait and not five."""
    waiting = db.exec(select(M10Section, M10Attempt).join(M10SkillWrite, col(M10SkillWrite.section_id) == M10Section.id)
                      .join(M10Attempt, col(M10Attempt.id) == M10Section.attempt_id)
                      .where(M10Attempt.candidate_id == attempt.candidate_id, M10Attempt.id != attempt.id,
                             M10SkillWrite.status == "pending")
                      .order_by(col(M10Attempt.created_at)).limit(WAITING_AT_ONCE)).all()
    for sec, earlier in waiting:
        if _deliver(db, earlier, sec, _marked(db, earlier, sec)).status == "pending":
            return


def analysis(db: Session, attempt: M10Attempt, now: datetime) -> dict[str, Any]:
    pattern = _pattern(attempt)
    secs = [_finalize(db, attempt, s, now) for s in sections_of(db, attempt)]
    if not any(s.status == "submitted" for s in secs):
        raise Refused(409, "The answers are shown once a section has ended.")
    out_sections, sample_used, draft_used = [], False, False
    prior = _history(db, attempt)
    for sec in secs:
        if sec.status != "submitted" or not sec.item_ids:
            continue
        spec = pattern.sections[sec.idx]
        shown, banned = bank.shown_for(sec.item_ids), bank.banned_among(sec.item_ids)
        given = {r.item_id: r for r in responses_of(db, attempt, sec.idx)}
        marked = _marked(db, attempt, sec)
        score = marked.score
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
                       "explanation": None if held or not it else it.get("explanation"),
                       "mistake": (None if held or not it or not r else it.get("traps", {}).get(r.chosen))})
        facts = [{"index": x["index"], "topic": x["topic"], "time_ms": x["time_spent_ms"],
                  "outcome": ("held" if x["under_review"] or x["correct_key"] is None else
                              "unreached" if not x["answered"] else
                              "blank" if x["chosen"] is None else "right" if x["correct"] else "wrong")}
                 for x in qs]
        standing = None
        if score.percent is not None and not marked.has_sample:
            standing = insight.percentile(score.percent, _cohort(db, attempt, sec.idx, now))
        out_sections.append({
            "insight": insight.analyse(marked.spec, facts, prior), "percentile": standing,
            "section": sec.idx, "name": spec.name, "submitted_by": sec.submitted_by,
            "shortened_from": sec.shortened_from,
            "score": {"marks": score.marks, "max_marks": score.max_marks, "correct": score.correct,
                      "wrong": score.wrong, "skipped": score.skipped, "percent": score.percent,
                      "recorded": score.recorded, "not_recorded_reason": score.not_recorded_reason,
                      "notes": list(score.notes), "cleared_cutoff": score.cleared_cutoff},
            "median_time_ms": sc.median_time_ms(marked.responses), "questions": qs,
            "skill_graph": _skill_graph(db, attempt, sec, marked),
        })
    if any(s["skill_graph"]["written"] for s in out_sections):
        _send_waiting(db, attempt)
    return {"attempt_id": str(attempt.id), "pattern": pattern.name, "status": attempt.status,
            "sections": out_sections, "uses_sample_items": sample_used,
            "has_unreviewed": draft_used,
            "notice": SAMPLE_NOTICE if sample_used else (DRAFT_NOTICE if draft_used else None),
            "allow_sample": config.ALLOW_SAMPLE, "source_note": pattern.source_note}


def attempts_of(db: Session, candidate_id: str, limit: int = 10) -> list[dict[str, Any]]:
    rows = db.exec(select(M10Attempt).where(M10Attempt.candidate_id == candidate_id)
                   .order_by(col(M10Attempt.created_at).desc()).limit(limit)).all()
    return [{"attempt_id": str(a.id), "pattern": PATTERNS[a.pattern_id].name, "status": a.status,
             "created_at": tm.aware(a.created_at).isoformat()} for a in rows]

