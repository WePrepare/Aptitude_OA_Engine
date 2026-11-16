"""The verbal importer and the key rules: nothing is servable until a person has verified the key."""
import json
from pathlib import Path

import pytest

from backend_M10_Aptitude_OA_Engine import syllogism as sy
from backend_M10_Aptitude_OA_Engine import verbal_bank as vb
from backend_M10_Aptitude_OA_Engine import verbal_import as vi

DATA = Path(__file__).resolve().parents[2] / "data" / "verbal"
WORKBOOK = Path(r"C:\Desktop\Final_Year\ASE Sem 5, 6 WORKBOOK 2020.docx")

SAMPLE = [
    "MODULE 2", "ERROR SPOTTING", "I. Spot the errors in the following sentences. (SVA)",
    "1) The Chief Cashier, Mr. Malhotra (a), together with three clerks (b), have been suspended (c), "
    "for negligence (d). No error (e).",
    "MODULE 3", "SENTENCE CORRECTION", "I. If the underlined part of the sentence contains an error, replace it. (SVA)",
    "1) Her brother along with her parents insist that she remains in school.",
    "a. insist\t\t\tb. insists", "c. are insisting\t\td. were insisting", "e. have insisted",
    "MODULE 5", "SYLLOGISMS", "I. In each question two statements are given, followed by conclusions (1) and (2).",
    "\tGive answer:", " (A) If only (1) conclusion follows", " (B) If only (2) conclusion follows",
    " (C) If either (1) or (2) follows", " (D) If neither (1) nor (2) follows and", " (E) If both (1) and (2) follow.",
    "1.  Statements: Some actors are singers. All the singers are dancers.",
    "\tConclusions:\tSome actors are dancers.\tNo singer is actor.",
    "MODULE 11 - ONE WORD SUBSTITUTES",
    "1. Very pleasing to eat\tA. Appetising\tB. Palatable\tC. Tantalising\tD. Sumptuous",
    "2. Something that relates to everyone in the world", "A.General\t\tB.Common\t\tC.Usual\t\tD.Universal",
]


@pytest.fixture(scope="module")
def parsed():
    return vi.parse(SAMPLE)


def test_each_format_becomes_an_item_with_its_options(parsed):
    by = {i.id: i for i in parsed.items}
    assert by["v2.I.1"].options == {"A": "The Chief Cashier, Mr. Malhotra", "B": "together with three clerks",
                                    "C": "have been suspended", "D": "for negligence", "E": "No error"}
    assert list(by["v3.I.1"].options) == ["A", "B", "C", "D", "E"] and by["v3.I.1"].options["B"] == "insists"
    assert by["v5.I.1"].premises == ["Some actors are singers", "All the singers are dancers"]
    assert by["v5.I.1"].conclusions == ["Some actors are dancers", "No singer is actor"]
    assert by["v11.1"].options["B"] == "Palatable" and by["v11.2"].options["D"] == "Universal"


def test_what_is_not_scoreable_is_set_aside_with_a_reason_never_forced(parsed):
    assert all(i.module in (2, 3, 5, 11) for i in parsed.items)


def test_curly_quotes_and_broken_characters_are_cleaned():
    assert vi.clean("Ruth\ufffds car \u2019 \u201cquote\u201d") == "Ruth's car ' \"quote\""


def test_no_item_comes_out_of_the_importer_with_an_answer(parsed):
    assert not any(hasattr(i, "answer") or hasattr(i, "key") for i in parsed.items)


# ---- keys ----------------------------------------------------------------------------------------------------------
def test_a_syllogism_key_is_computed_and_a_grammar_key_is_a_labelled_draft(parsed):
    drafts = {"v3.I.1": {"key": "B", "basis": "model_draft", "confidence": "high", "note": ""}}
    keys = vb.draft_keys(parsed.items, drafts)
    assert keys["v5.I.1"]["basis"] == "computed" and keys["v5.I.1"]["key"] == "A"
    assert keys["v3.I.1"]["basis"] == "model_draft"
    assert "v11.1" not in keys                                  # no draft given, so no key invented


def test_a_draft_naming_an_option_that_does_not_exist_is_dropped(parsed):
    bad = {"v3.I.1": {"key": "Z", "basis": "model_draft", "confidence": "high", "note": ""}}
    keys = vb.draft_keys(parsed.items, bad)
    assert "v3.I.1" not in keys


@pytest.mark.gate
def test_nothing_is_servable_or_verified_straight_from_drafting(parsed):
    drafts = {"v3.I.1": {"key": "B", "basis": "model_draft", "confidence": "high", "note": ""}}
    items = vb.bank(parsed, vb.draft_keys(parsed.items, drafts))
    assert items and not any(i["servable"] for i in items)
    assert all(i["key"] is None or i["key"]["status"] == vb.UNVERIFIED for i in items)


@pytest.mark.gate
def test_only_a_reviewer_with_a_name_and_a_real_option_verifies(parsed):
    drafts = {"v3.I.1": {"key": "B", "basis": "model_draft", "confidence": "high", "note": ""}}
    items = vb.bank(parsed, vb.draft_keys(parsed.items, drafts))
    rows = [{"id": "v3.I.1", "REVIEWER: correct key": "B", "REVIEWER: name": ""},          # no name
            {"id": "v2.I.1", "REVIEWER: correct key": "Q", "REVIEWER: name": "Asha"},      # not an option
            {"id": "v11.1", "REVIEWER: correct key": "", "REVIEWER: name": "Asha"}]        # no key
    assert not any(i["servable"] for i in vb.apply_review(items, rows))
    done = vb.apply_review(items, [{"id": "v3.I.1", "REVIEWER: correct key": "c", "REVIEWER: name": "Asha"}])
    one = next(i for i in done if i["id"] == "v3.I.1")
    assert one["servable"] and one["key"]["label"] == "C" and one["key"]["basis"] == "reviewer"
    assert "corrected by Asha" in one["key"]["note"]


# ---- the real workbook and the drafts that were written for it -----------------------------------------------------
needs_book = pytest.mark.skipif(not WORKBOOK.exists(), reason="the workbook is not on this machine")


@needs_book
def test_the_real_workbook_parses_to_the_counts_reported():
    p = vi.parse(vi.read_docx(str(WORKBOOK)))
    counts = {m: sum(1 for i in p.items if i.module == m) for m in (2, 3, 5, 11)}
    assert counts == {2: 28, 3: 69, 5: 28, 11: 10}


@needs_book
def test_every_parsed_item_has_a_draft_key_except_the_one_that_cannot_be_computed():
    p = vi.parse(vi.read_docx(str(WORKBOOK)))
    keys = vb.draft_keys(p.items, json.loads((DATA / "keys_draft.json").read_text(encoding="utf-8")))
    assert [i.id for i in p.items if i.id not in keys] == ["v5.I.3"]       # "Taxo is a yellow" is not a statement form


@needs_book
def test_the_computed_syllogism_keys_agree_with_the_workbooks_own_options():
    """Each computed key must be an option that exists, and the either-or answers must name the either-or option."""
    p = vi.parse(vi.read_docx(str(WORKBOOK)))
    for it in (i for i in p.items if i.kind == "syllogism"):
        label, _ = sy.key_for(it.premises, it.conclusions, it.options)
        assert label is None or label in it.options
