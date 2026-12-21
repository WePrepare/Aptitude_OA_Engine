"""Where the marks went in one section (spec §6.6–6.8). Pure: it reads no clock and no database.

A question is ``{index, topic, outcome, time_ms}``; the outcome is right, wrong, blank (left on purpose), unreached, or
held (pulled for review, and ignored here). ``prior`` is the student's earlier record, topic -> (right, answered).
"""
from __future__ import annotations

from statistics import NormalDist, median

from .scoring import SectionSpec, guess_ev

SINK_TIMES_MEDIAN = 2.5          # a time sink: wrong, after more than this many median times
MOVE_ON_TIMES_MEDIAN = 2.0       # "you should have moved on"
#: A topic is "slow" only when its usual time is more than this many times the section's. Without a band, 7.0 s
#: against a 6.6 s median was "slow" and 6.6 s was "quick", and both read as "7 s" on the screen (20 Dec live run).
SLOW_ABOVE_MEDIAN = 1.25
GOOD_SKIP_BELOW = 0.4
BAD_SKIP_ABOVE = 0.75
COHORT_MIN = 100                 # fewer students than this and a percentile among them says nothing (spec Trap 5)
#: Used only below COHORT_MIN. An assumption, not measured from anyone, and the screen says so.
ASSUMED_SCORES = NormalDist(mu=55, sigma=20)


def _median(values: list[int]) -> float | None:
    return median(values) if values else None


#: Answers on a topic before "you usually get" it can be said: two is the least that is a habit.
USUALLY_AFTER = 2


def _seen(questions: list[dict], prior: dict[str, tuple[int, int]], topic: str) -> int:
    """Answers the student has given on `topic`: this section's and their record's."""
    here = sum(1 for x in questions if x["topic"] == topic and x["outcome"] in ("right", "wrong"))
    return here + prior.get(topic, (0, 0))[1]


def _chance(questions: list[dict], prior: dict[str, tuple[int, int]]):
    """topic -> the chance of getting a question of it right: this section and the student's record, plus one imaginary
    answer at their overall accuracy so that a topic with little behind it is not read as certain either way."""
    answered = [x for x in questions if x["outcome"] in ("right", "wrong")]
    overall = (sum(x["outcome"] == "right" for x in answered) + 1) / (len(answered) + 2)

    def chance(topic: str) -> float:
        mine = [x for x in answered if x["topic"] == topic]
        right, total = prior.get(topic, (0, 0))
        return (sum(x["outcome"] == "right" for x in mine) + right + overall) / (len(mine) + total + 1)
    return chance


def _guessing(spec: SectionSpec, unanswered: int) -> dict:
    blind = guess_ev(spec)
    one_out = guess_ev(spec, spec.options_per_question - 1)
    if spec.marks_wrong == 0:
        advice = f"Nothing is taken off for a wrong answer here, and a blind guess is worth {blind:g} marks on average."
        advice += (f" You had {unanswered} blank or not reached." if unanswered else " Always pick something.")
    elif blind > spec.marks_skipped:
        advice = f"Even with the penalty, a blind guess gains {blind:g} marks on average at this marking."
    else:
        advice = f"A blind guess loses {-blind:g} marks on average here. Guess only once you have ruled an option out."
    return {"blind_ev": blind, "one_ruled_out_ev": one_out, "advice": advice}


def analyse(spec: SectionSpec, questions: list[dict], prior: dict[str, tuple[int, int]]) -> dict:
    counted = [x for x in questions if x["outcome"] != "held"]
    answered = [x for x in counted if x["outcome"] in ("right", "wrong")]
    unreached = [x for x in counted if x["outcome"] == "unreached"]
    times = [x["time_ms"] for x in counted if x["time_ms"] is not None]
    middle = _median(times)
    chance = _chance(counted, prior)

    def over(x: dict, times_median: float) -> bool:
        return middle is not None and x["time_ms"] is not None and x["time_ms"] > times_median * middle

    sinks = [x for x in answered if x["outcome"] == "wrong" and over(x, SINK_TIMES_MEDIAN)]

    calls = []
    for x in counted:
        call = None
        if x["outcome"] == "wrong" and over(x, MOVE_ON_TIMES_MEDIAN):
            call = "should_skip"
        elif x["outcome"] == "right" and not over(x, 1):
            call = "good_solve"
        elif x["outcome"] == "blank" and chance(x["topic"]) < GOOD_SKIP_BELOW:
            call = "good_skip"
        elif (
            x["outcome"] == "blank"
            and chance(x["topic"]) > BAD_SKIP_ABOVE
            and _seen(counted, prior, x["topic"]) >= USUALLY_AFTER
        ):
            # "A topic you usually get" needs answers on that topic: with none, the chance is only the
            # student's accuracy elsewhere, and a first session's blank was called a usual (#93).
            call = "bad_skip"
        if call:
            calls.append({"index": x["index"], "call": call})

    topics = []
    for topic in dict.fromkeys(x["topic"] for x in answered):
        mine = [x for x in answered if x["topic"] == topic]
        right = sum(x["outcome"] == "right" for x in mine)
        mid = _median([x["time_ms"] for x in mine if x["time_ms"] is not None])
        speed = "fast" if mid is None or middle is None or mid <= middle * SLOW_ABOVE_MEDIAN else "slow"
        accuracy = "right" if 2 * right >= len(mine) else "wrong"
        topics.append({"topic": topic, "right": right, "answered": len(mine), "median_ms": mid,
                       "quadrant": f"{speed}_{accuracy}"})

    counterfactual = None
    if sinks:
        recovered = sum(x["time_ms"] for x in sinks)
        marks = sum({"right": spec.marks_correct, "wrong": spec.marks_wrong}.get(x["outcome"], spec.marks_skipped)
                    for x in counted)
        gained, spent, extra = 0.0, 0.0, 0
        for x in sorted(unreached, key=lambda x: -chance(x["topic"])):
            usual = _median([y["time_ms"] for y in answered
                             if y["topic"] == x["topic"] and y not in sinks and y["time_ms"] is not None]) or middle
            if spent + usual > recovered:
                break
            p = chance(x["topic"])
            gained += p * spec.marks_correct + (1 - p) * spec.marks_wrong - spec.marks_skipped
            spent, extra = spent + usual, extra + 1
        saved = len(sinks) * (spec.marks_skipped - spec.marks_wrong)
        if saved + gained > 0:
            expected = min(marks + saved + gained, len(counted) * spec.marks_correct)
            counterfactual = {"recovered_ms": recovered, "extra_questions": extra, "marks": round(marks, 2),
                              "expected_marks": round(expected, 1)}

    return {
        "time": {"spent_ms": sum(times), "allowed_ms": spec.duration_s * 1000,
                 "on_wrong_ms": sum(x["time_ms"] or 0 for x in answered if x["outcome"] == "wrong"),
                 "median_ms": middle, "unreached": len(unreached)},
        "time_sinks": [x["index"] for x in sinks],
        "counterfactual": counterfactual,
        "skip_calls": calls,
        "topics": topics,
        "guessing": _guessing(spec, sum(x["outcome"] in ("blank", "unreached") for x in counted)),
    }


def _band(value: int) -> str:
    """An estimate is a rough place, not a number: "99" on a first attempt, from a made-up spread of scores,
    read as a ranking (20 Dec live run, row 24)."""
    if value >= 90:
        return "in the top tenth"
    if value >= 75:
        return "in the top quarter"
    if value >= 50:
        return "in the upper half"
    if value >= 25:
        return "in the lower half"
    return "in the bottom quarter"


def percentile(percent: float, cohort: list[float]) -> dict:
    """Where a score stands: among the other students once there are enough, and otherwise an estimate that says so."""
    n = len(cohort)
    if n >= COHORT_MIN:
        share = (sum(c < percent for c in cohort) + sum(c == percent for c in cohort) / 2) / n
        basis, note = "cohort", f"Compared with {n} other students who took this practice in the last 90 days."
    else:
        share = ASSUMED_SCORES.cdf(percent)
        basis = "estimate"
        note = ("A rough estimate: compared with an assumed spread of scores, not with real students. "
                f"It is measured once {COHORT_MIN} students have taken this practice.")
    value = min(99, max(1, round(100 * share)))
    out = {"value": value, "basis": basis, "n": n, "note": note}
    if basis == "estimate":
        # The number stays for anything that reads it; the page shows the place, not the number.
        out["band"] = _band(value)
    return out
