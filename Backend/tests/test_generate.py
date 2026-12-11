"""Generated questions (spec §6.2, 6.3). AC-10.1: 200 instances of every template, each with exactly one option that a
second method, not the answer's own formula, accepts."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from backend_M10_Aptitude_OA_Engine.generate import core

SEEDS = 200
TEMPLATES = sorted(core.TEMPLATES)


@pytest.mark.gate
@pytest.mark.parametrize("template_id", TEMPLATES)
def test_every_instance_has_one_correct_option(template_id):
    stems = set()
    for seed in range(SEEDS):
        for item_id in core.item_ids(template_id, seed):
            draft = core.draft(item_id)
            item = core.make(item_id)
            assert sorted(item["options"]) == ["A", "B", "C", "D"], item_id
            assert len(set(item["options"].values())) == 4, item_id
            passing = [label for label, value in draft.values_by_label.items() if draft.is_correct(value)]
            assert passing == [item["key"]], (item_id, item["stem"], item["options"])
            for text in (item["stem"], item["explanation"]):
                assert text.strip() and "{" not in text and "}" not in text, item_id
            assert set(item["traps"]) == set("ABCD") - {item["key"]}, item_id
            assert item["tier"] == "computed" and not item["sample"] and not item["draft"]
            stems.add((item["stem"], json.dumps(item.get("data"), sort_keys=True)))
    assert len(stems) >= SEEDS * 0.4, f"{template_id} repeats itself: {len(stems)} different questions"


def test_the_key_is_not_always_the_same_letter():
    keys = [core.make(i)["key"] for t in TEMPLATES for s in range(20) for i in core.item_ids(t, s)]
    assert all(keys.count(label) > len(keys) * 0.18 for label in "ABCD")


def test_the_same_id_is_the_same_question_in_another_process():
    ids = [i for t in TEMPLATES for i in core.item_ids(t, 7)]
    code = ("import json,sys; from backend_M10_Aptitude_OA_Engine.generate import core; "
            "print(json.dumps([core.make(i) for i in json.loads(sys.argv[1])], sort_keys=True))")
    other = subprocess.run([sys.executable, "-c", code, json.dumps(ids)], capture_output=True, text=True, check=True,
                           cwd=Path(__file__).resolve().parents[1])
    assert other.stdout.strip() == json.dumps([core.make(i) for i in ids], sort_keys=True)


def fingerprint(template_id: str) -> str:
    items = [core.make(i) for s in range(5) for i in core.item_ids(template_id, s)]
    return hashlib.sha256(json.dumps(items, sort_keys=True).encode()).hexdigest()[:12]


def test_a_template_never_changes_under_its_version():
    """An attempt is reviewed by rebuilding its questions. Changing what a version makes would rewrite old results:
    give the template a new version instead, and pin it here."""
    pinned = json.loads((Path(__file__).parent / "fingerprints.json").read_text(encoding="utf-8"))
    assert {t: fingerprint(t) for t in TEMPLATES} == pinned


@pytest.mark.parametrize("bad", ["gen:", "gen:nope.v1:1", "gen:quant.percent.successive.v1", "v2.I.1",
                                 "gen:quant.percent.successive.v1:01", "gen:quant.percent.successive.v1:١",
                                 "gen:quant.percent.successive.v1:x", "gen:quant.percent.successive.v1:-1",
                                 "gen:quant.percent.successive.v1:1:9", "gen:quant.percent.successive.v1:" + "9" * 40])
def test_a_tampered_id_makes_nothing(bad):
    assert core.make(bad) is None


def test_ids_for_an_area_are_spread_across_templates():
    ids = core.ids_for("quant", 10, "attempt-1:0")
    assert len(ids) == len(set(ids)) == 10 and ids == core.ids_for("quant", 10, "attempt-1:0")
    assert len({core.template_of(i) for i in ids}) == 10
    assert ids != core.ids_for("quant", 10, "attempt-2:0")


@pytest.mark.parametrize("template_id", sorted(core.TEMPLATES))
def test_a_filler_option_is_not_given_away_by_being_next_to_the_answer(template_id):
    """Rs 5001 beside Rs 5000 is not an option anyone weighs."""
    for seed in range(SEEDS):
        for item_id in core.item_ids(template_id, seed):
            item, draft = core.make(item_id), core.draft(item_id)
            answer = draft.values_by_label[item["key"]]
            for label, mistake in item["traps"].items():
                if mistake == core.SLIP and not isinstance(answer, str) and answer >= 100:
                    assert abs(draft.values_by_label[label] - answer) * 100 >= answer, (item_id, item["options"])


@pytest.mark.parametrize("seed", range(SEEDS))
def test_no_head_swallows_a_budget(seed):
    data = core.make(f"gen:di.budget.shares.v1:{seed}:0")["data"]
    assert max(share for _, share in data["rows"]) <= 40


def test_rejects_a_key_the_solver_disagrees_with():
    broken = core.Draft("Two plus two?", 5, [(1, "a"), (2, "b"), (3, "c")],
                        "Count four.", lambda v: v == 4, str)
    assert core._offer(broken) is None


def test_selection_replaces_a_quarantined_instance():
    first = core.ids_for("di", 10, "fixed")
    selected = core.ids_for("di", 10, "fixed", skip={first[2]})
    assert first[2] not in selected
    assert len(set(selected)) == 10
    assert [i.rsplit(":", 1)[1] for i in selected] == list("0123401234")
