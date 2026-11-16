"""Scoring, timing and serving: arithmetic checked by hand, and the rules that protect students from a bad key."""
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from backend_M10_Aptitude_OA_Engine import scoring as sc
from backend_M10_Aptitude_OA_Engine import serving as sv
from backend_M10_Aptitude_OA_Engine import timing as tm
from backend_M10_Aptitude_OA_Engine import verbal_bank as vb

SPEC = sc.SectionSpec("Numerical", question_count=10, duration_s=1500, marks_correct=1, marks_wrong=-0.25,
                      cutoff_pct=60, cutoff_source="reported")
KEYS = {f"q{i}": "A" for i in range(1, 11)}


def resp(spec_answers, ms=30_000):
    return [sc.Response(f"q{i}", a, ms) for i, a in enumerate(spec_answers, 1)]


# ---- marking, by hand ------------------------------------------------------------------------------------------------
def test_plus_one_minus_a_quarter_and_blanks_cost_nothing():
    s = sc.score_section(SPEC, resp(["A"] * 6 + ["B", "B", None, None]), KEYS)
    assert (s.correct, s.wrong, s.skipped) == (6, 2, 2)
    assert s.marks == 6 - 0.5 and s.max_marks == 10 and s.percent == 55.0
    assert s.cleared_cutoff is False and s.recorded


def test_questions_never_reached_count_as_skipped_not_wrong():
    s = sc.score_section(SPEC, resp(["A", "A", "A", "A"]), KEYS)
    assert (s.correct, s.wrong, s.skipped) == (4, 0, 6) and s.marks == 4


def test_a_cutoff_is_compared_only_when_there_is_one():
    assert sc.score_section(SPEC, resp(["A"] * 7 + [None] * 3), KEYS).cleared_cutoff is True
    plain = sc.SectionSpec("x", 10, 600, 1, -0.25)
    assert sc.score_section(plain, resp(["A"] * 7 + [None] * 3), KEYS).cleared_cutoff is None


def test_a_repeated_response_is_the_same_answer_not_a_second_one():
    s = sc.score_section(SPEC, [sc.Response("q1", "A"), sc.Response("q1", "A"), sc.Response("q2", "B")], KEYS)
    assert (s.correct, s.wrong) == (1, 1)


def test_the_chosen_letter_is_compared_without_case_or_spaces():
    assert sc.score_section(SPEC, [sc.Response("q1", " a ")], KEYS).correct == 1


def test_a_nonsense_spec_is_refused():
    with pytest.raises(ValueError):
        sc.SectionSpec("x", 10, 600, 1, +0.25)
    with pytest.raises(ValueError):
        sc.SectionSpec("x", 0, 600, 1)


# ---- a bad key never costs a mark ------------------------------------------------------------------------------
@pytest.mark.gate
def test_a_quarantined_or_unkeyed_item_is_out_of_the_score_and_out_of_the_maximum():
    answers = resp(["A"] * 8 + ["B", "B"])
    plain = sc.score_section(SPEC, answers, KEYS)
    out = sc.score_section(SPEC, answers, KEYS, quarantined={"q9"})
    assert plain.wrong == 2 and out.wrong == 1 and out.unscored == ("q9",)
    assert out.max_marks == 9 and out.marks == plain.marks + 0.25
    assert "under review" in out.notes[0]
    missing = sc.score_section(SPEC, answers, {k: v for k, v in KEYS.items() if k != "q10"})
    assert missing.unscored == ("q10",) and missing.max_marks == 9


def test_ec_10_8_a_corrected_key_rescored_every_affected_attempt_and_only_those():
    a1 = sc.Attempt("a1", SPEC, tuple(resp(["A", "A", "B"])))
    a2 = sc.Attempt("a2", SPEC, tuple(resp(["A", "A"])))
    a3 = sc.Attempt("a3", SPEC, tuple(sc.Response(f"q{i}", "A") for i in range(5, 8)))
    new = dict(KEYS, q3="B")                                # q3's key was wrong: "B" was right all along
    out = sc.rescore_after_key_change([a1, a2, a3], KEYS, new)
    assert [r.attempt_id for r in out] == ["a1"]            # a2 and a3 never saw q3
    assert out[0].before.wrong == 1 and out[0].after.wrong == 0 and out[0].after.marks == 3 and out[0].changed


def test_quarantining_an_item_rescores_the_attempts_that_met_it():
    a = sc.Attempt("a1", SPEC, tuple(resp(["A", "B"])))
    out = sc.rescore_after_key_change([a], KEYS, KEYS, new_quarantine=frozenset({"q2"}))
    assert out[0].before.wrong == 1 and out[0].after.wrong == 0 and out[0].after.unscored == ("q2",)


# ---- zero answers, random clicking, disconnects ---------------------------------------------------------------
def test_ec_10_6_no_answers_explains_the_format_and_records_nothing():
    s = sc.score_section(SPEC, resp([None, None, None]), KEYS)
    assert not s.recorded and "no score to record" in s.not_recorded_reason and s.percent is None
    assert not sc.skill_graph_eligibility(s, resp([None])).skill_graph


def test_ec_10_5_answering_everything_in_seconds_is_not_written_to_the_skill_graph():
    fast = resp(["A"] * 10, ms=1500)
    s = sc.score_section(SPEC, fast, KEYS)
    e = sc.skill_graph_eligibility(s, fast)
    assert not e.skill_graph and "random" in e.reasons[0]
    slow = resp(["A"] * 10, ms=40_000)
    assert sc.skill_graph_eligibility(sc.score_section(SPEC, slow, KEYS), slow).skill_graph


def test_a_few_quick_answers_are_not_random_clicking():
    assert not sc.looks_random(resp(["A"] * 5, ms=1000))                      # too few to say
    mixed = resp(["A"] * 10, ms=40_000)
    mixed[:3] = resp(["A"] * 3, ms=500)
    assert not sc.looks_random(mixed)


def test_ec_10_2_a_long_disconnect_keeps_the_score_out_of_the_skill_graph_but_still_scores_it():
    s = sc.score_section(SPEC, resp(["A"] * 8), KEYS)
    assert s.recorded
    e = sc.skill_graph_eligibility(s, resp(["A"] * 8), disconnect_s=240)
    assert not e.skill_graph and "network_affected" in e.reasons[0]
    assert sc.skill_graph_eligibility(s, resp(["A"] * 8), disconnect_s=30).skill_graph


# ---- guess versus skip (plan 6.7) ------------------------------------------------------------------------------------
def test_the_expected_value_of_a_guess_worked_by_hand():
    """The plan (6.7) writes EV = -0.0625 for four options at +1/-0.25, but 0.25*1 + 0.75*(-0.25) is +0.0625: a blind
    guess at that marking is slightly POSITIVE. The break-even is -1/3. The code follows the arithmetic."""
    assert sc.guess_ev(SPEC) == 0.0625                       # four options, none ruled out
    assert sc.guess_ev(SPEC, options_left=3) == 0.1667       # one ruled out, as the plan says
    five = sc.SectionSpec("Verbal", 25, 1500, 1, -0.25, options_per_question=5)
    assert sc.guess_ev(five) == 0.0 and not sc.should_guess(five)       # five options at -0.25: exactly break-even
    harsh = sc.SectionSpec("x", 10, 600, 1, -0.5)
    assert sc.guess_ev(harsh) == -0.125 and not sc.should_guess(harsh) and sc.should_guess(harsh, 2)


def test_with_no_negative_marking_guessing_always_pays_and_says_nothing():
    plain = sc.SectionSpec("Verbal", 25, 1500, 1, 0.0)
    assert sc.should_guess(plain) and sc.guess_report(plain, 6) == ""


def test_the_report_uses_the_students_own_count_and_only_speaks_when_guessing_really_costs():
    harsh = sc.SectionSpec("x", 10, 600, 1, -0.5)
    assert "6 question(s)" in sc.guess_report(harsh, 6) and "0.75 marks" in sc.guess_report(harsh, 6)
    assert sc.guess_report(harsh, 0) == ""
    assert sc.guess_report(SPEC, 6) == ""                    # at +1/-0.25 a blind guess does not lose marks on average


# ---- the clock ------------------------------------------------------------------------------------------------------
T0 = datetime(2026, 11, 16, 10, 0, 0, tzinfo=UTC)


def test_remaining_time_is_derived_from_the_absolute_end_however_often_it_is_asked():
    clock = tm.SectionClock(T0, 1500)
    assert clock.ends_at == T0 + timedelta(seconds=1500)
    assert clock.remaining_ms(T0 + timedelta(seconds=600)) == 900_000
    for _ in range(1000):                                   # asking many times changes nothing: no accumulated drift
        clock.remaining_ms(T0 + timedelta(seconds=600))
    assert clock.remaining_ms(T0 + timedelta(seconds=600)) == 900_000
    assert clock.remaining_ms(T0 + timedelta(hours=3)) == 0


@pytest.mark.gate
def test_fr_10_19_over_an_hour_the_clock_is_exact_to_the_millisecond():
    clock = tm.SectionClock(T0, 3600)
    now = T0 + timedelta(minutes=59, seconds=59, milliseconds=900)
    assert clock.remaining_ms(now) == 100


def test_ec_10_14_a_response_is_accepted_two_seconds_after_the_end_and_not_after():
    clock = tm.SectionClock(T0, 60)
    assert clock.accepts_response(clock.ends_at + timedelta(seconds=2))
    assert not clock.accepts_response(clock.ends_at + timedelta(seconds=2, milliseconds=1))


def test_ec_10_3_a_sleeping_laptop_finds_the_section_already_submitted():
    clock = tm.SectionClock(T0, 1500)
    assert not clock.must_auto_submit(T0 + timedelta(seconds=1499))
    assert clock.must_auto_submit(T0 + timedelta(minutes=45))
    assert not clock.accepts_response(T0 + timedelta(minutes=45))


def test_naive_database_times_are_read_as_utc():
    naive = datetime(2026, 11, 16, 10, 0, 0)
    assert tm.SectionClock(naive, 60).ends_at == T0 + timedelta(seconds=60)


def test_offline_time_is_counted_inside_the_section_only():
    clock = tm.SectionClock(T0, 600)
    drops = [(T0 + timedelta(seconds=100), T0 + timedelta(seconds=160)),          # 60 s inside
             (T0 - timedelta(seconds=30), T0 + timedelta(seconds=10)),            # 10 s inside
             (T0 + timedelta(seconds=590), T0 + timedelta(seconds=700))]          # 10 s inside
    assert tm.disconnect_seconds(drops, clock) == 80


def test_a_section_needs_a_duration():
    with pytest.raises(ValueError):
        tm.SectionClock(T0, 0)


# ---- serving: an unverified key never decides marks -----------------------------------------------------------
BANK_ITEMS = [{"id": "v3.I.1", "topic": "Sentence correction", "options": {"A": "x", "B": "y"},
               "key": {"label": "B", "status": "unverified"}, "servable": False},
              {"id": "v3.I.2", "topic": "Sentence correction", "options": {"A": "x", "B": "y"},
               "key": {"label": "A", "status": "unverified"}, "servable": False}]


@pytest.mark.gate
def test_nothing_is_served_or_scored_until_a_reviewer_verifies_it():
    assert sv.servable_items(BANK_ITEMS) == [] and sv.scoring_keys(BANK_ITEMS) == {}
    done = vb.apply_review(json.loads(json.dumps(BANK_ITEMS)),
                           [{"id": "v3.I.1", "REVIEWER: correct key": "B", "REVIEWER: name": "Asha"}])
    assert [i["id"] for i in sv.servable_items(done)] == ["v3.I.1"]
    assert sv.scoring_keys(done) == {"v3.I.1": "B"}
    assert sv.servable_items(done, quarantined={"v3.I.1"}) == []          # quarantine pulls it again


def test_a_flag_set_by_hand_without_a_verified_key_does_not_make_an_item_servable():
    forged = [dict(BANK_ITEMS[0], servable=True)]                           # flagged servable, but the key is a draft
    assert sv.servable_items(forged) == []


def test_a_short_section_says_how_many_verified_items_it_lacks():
    done = vb.apply_review(json.loads(json.dumps(BANK_ITEMS)),
                           [{"id": "v3.I.1", "REVIEWER: correct key": "B", "REVIEWER: name": "Asha"}])
    assert sv.shortfall(done, "Sentence correction", 5) == 4 and sv.shortfall(done, "Sentence correction", 1) == 0


def test_the_committed_bank_serves_only_trusted_tiers_and_never_a_low_confidence_draft():
    path = Path(__file__).resolve().parents[2] / "data" / "verbal" / "items.json"
    bank = json.loads(path.read_text(encoding="utf-8"))
    served = sv.servable_items(bank)
    assert len(bank) > 100 and 0 < len(served) < len(bank)
    tiers = {sv.key_tier(i) for i in served}
    assert tiers <= {"verified", "computed", "draft"}
    assert not any(i["key"]["basis"] == "model_draft" and i["key"]["confidence"] == "low" for i in served)
    assert all(i["key"] is not None for i in served)                       # an unkeyed item is never served
    assert all(sv.key_tier(i) == "computed" for i in served if i["topic"] == "Syllogisms")   # code-worked, not guessed
