"""Section scoring with negative marking, the guess-vs-skip rule, and re-scoring after a key is corrected. Pure.

Plan references: section 5 (`SectionSpec`), 6.7 (guess-vs-skip), EC-10.5 (random clicking), EC-10.6 (zero answers),
EC-10.8 (a wrong key: quarantine and re-score, a P0 correctness path). Nothing here reads a clock or a database.

Two rules protect the student from our mistakes: an item with no usable key, or one in quarantine, is taken out of
the score AND out of the maximum, so a bad key never costs a mark; and a section is only worth recording when it was
a real attempt.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from statistics import median


@dataclass(frozen=True)
class SectionSpec:
    name: str
    question_count: int
    duration_s: int
    marks_correct: float
    marks_wrong: float = 0.0               # zero or negative
    marks_skipped: float = 0.0
    cutoff_pct: float | None = None
    cutoff_source: str = "estimated"       # reported | official | estimated; never shown as official unless it is
    options_per_question: int = 4

    def __post_init__(self) -> None:
        if self.marks_wrong > 0 or self.marks_correct <= 0 or self.question_count <= 0:
            raise ValueError("marks_correct must be > 0, marks_wrong <= 0, and there must be questions")


@dataclass(frozen=True)
class Response:
    item_id: str
    chosen: str | None                     # None: the student left it blank
    time_spent_ms: int | None = None


@dataclass(frozen=True)
class SectionScore:
    marks: float
    max_marks: float
    correct: int
    wrong: int
    skipped: int                           # blank, or never reached
    unscored: tuple[str, ...]              # taken out: no usable key, or in quarantine
    percent: float | None
    cleared_cutoff: bool | None            # None when there is no cutoff to compare with
    recorded: bool
    not_recorded_reason: str | None = None
    notes: tuple[str, ...] = field(default_factory=tuple)


#: [chosen] Random clicking (EC-10.5): at least this many answers, and most of them faster than a read could be.
RANDOM_MIN_ANSWERS = 10
RANDOM_FAST_MS = 5_000
RANDOM_FAST_SHARE = 0.8
#: Plan 6.4: a disconnect longer than this marks the attempt `network_affected`.
NETWORK_AFFECTED_S = 60


def looks_random(responses: list[Response]) -> bool:
    answered = [r for r in responses if r.chosen is not None and r.time_spent_ms is not None]
    if len(answered) < RANDOM_MIN_ANSWERS:
        return False
    fast = sum(1 for r in answered if (r.time_spent_ms or 0) < RANDOM_FAST_MS)
    return fast / len(answered) >= RANDOM_FAST_SHARE


def score_section(spec: SectionSpec, responses: list[Response], keys: dict[str, str],
                  quarantined: frozenset[str] | set[str] = frozenset()) -> SectionScore:
    seen: set[str] = set()
    marks, correct, wrong, skipped = 0.0, 0, 0, 0
    unscored: list[str] = []
    for r in responses:
        if r.item_id in seen:                         # a repeated response is the same answer, not a second one
            continue
        seen.add(r.item_id)
        key = keys.get(r.item_id)
        if r.item_id in quarantined or not key:
            unscored.append(r.item_id)
        elif r.chosen is None:
            skipped += 1
            marks += spec.marks_skipped
        elif r.chosen.strip().upper() == key.strip().upper():
            correct += 1
            marks += spec.marks_correct
        else:
            wrong += 1
            marks += spec.marks_wrong
    reached = len(seen)
    never_reached = max(spec.question_count - reached, 0)
    skipped += never_reached
    marks += never_reached * spec.marks_skipped
    scored_questions = max(spec.question_count - len(unscored), 0)
    max_marks = scored_questions * spec.marks_correct
    percent = round(100 * marks / max_marks, 2) if max_marks else None
    answered = correct + wrong
    notes = [f"{len(unscored)} question(s) were taken out of your score because their answer key is under review."] \
        if unscored else []
    if answered == 0:                                 # EC-10.6: explain the format, record nothing
        return SectionScore(marks, max_marks, 0, 0, skipped, tuple(unscored), None, None, False,
                            "No questions were answered, so there is no score to record.", tuple(notes))
    cleared = None if spec.cutoff_pct is None or percent is None else percent >= spec.cutoff_pct
    return SectionScore(round(marks, 4), max_marks, correct, wrong, skipped, tuple(unscored), percent, cleared, True,
                        None, tuple(notes))


@dataclass(frozen=True)
class Eligibility:
    skill_graph: bool
    reasons: tuple[str, ...]


def skill_graph_eligibility(score: SectionScore, responses: list[Response], disconnect_s: float = 0) -> Eligibility:
    """Whether a section may write observations (plan 6.9, EC-10.2, EC-10.5, EC-10.6). Each exclusion says why."""
    reasons = []
    if not score.recorded:
        reasons.append("not a real attempt: no answers")
    if looks_random(responses):
        reasons.append("answers look like random clicking")
    if disconnect_s > NETWORK_AFFECTED_S:
        reasons.append("network_affected: a disconnect longer than a minute")
    return Eligibility(not reasons, tuple(reasons))


# ---- guess versus skip (plan 6.7) -----------------------------------------------------------------------------
def guess_ev(spec: SectionSpec, options_left: int | None = None) -> float:
    """Expected marks from guessing among `options_left` options (all of them when none has been ruled out)."""
    n = options_left or spec.options_per_question
    if not 1 <= n <= spec.options_per_question:
        raise ValueError("options_left must be between 1 and the number of options")
    p = 1 / n
    return round(p * spec.marks_correct + (1 - p) * spec.marks_wrong, 4)


def should_guess(spec: SectionSpec, options_left: int | None = None) -> bool:
    return guess_ev(spec, options_left) > spec.marks_skipped


def guess_report(spec: SectionSpec, guesses_without_elimination: int) -> str:
    """The student's own numbers, said plainly. Silent unless a blind guess loses marks on average at this marking."""
    if spec.marks_wrong >= 0 or guesses_without_elimination <= 0:
        return ""
    cost = round(-guess_ev(spec) * guesses_without_elimination, 2)
    if cost <= 0:
        return ""
    return (f"You guessed on {guesses_without_elimination} question(s) with no option ruled out and could expect "
            f"to lose {cost:g} marks. Guessing only pays once you have ruled out an option.")


# ---- a key is corrected: quarantine and re-score (EC-10.8) -----------------------------------------------------------
@dataclass(frozen=True)
class Attempt:
    attempt_id: str
    spec: SectionSpec
    responses: tuple[Response, ...]


@dataclass(frozen=True)
class Rescored:
    attempt_id: str
    before: SectionScore
    after: SectionScore

    @property
    def changed(self) -> bool:
        return (self.before.marks, self.before.max_marks) != (self.after.marks, self.after.max_marks)


def rescore_after_key_change(attempts: list[Attempt], old_keys: dict[str, str], new_keys: dict[str, str],
                             old_quarantine: frozenset[str] = frozenset(),
                             new_quarantine: frozenset[str] = frozenset()) -> list[Rescored]:
    """Every attempt that contained an item whose key or quarantine status changed, scored before and after."""
    changed = {i for i in set(old_keys) | set(new_keys) if old_keys.get(i) != new_keys.get(i)} | \
        (set(old_quarantine) ^ set(new_quarantine))
    out = []
    for a in attempts:
        if not changed & {r.item_id for r in a.responses}:
            continue
        out.append(Rescored(a.attempt_id, score_section(a.spec, list(a.responses), old_keys, old_quarantine),
                            score_section(a.spec, list(a.responses), new_keys, new_quarantine)))
    return out


def median_time_ms(responses: list[Response]) -> float | None:
    """The time an ANSWER took. Blanks and questions never reached were counted too, so 51 s on three
    answers read "about 5 s a question" (21 Dec live run, #93)."""
    times = [r.time_spent_ms for r in responses if r.time_spent_ms is not None and r.chosen is not None]
    return median(times) if times else None
