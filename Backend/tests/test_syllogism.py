"""The syllogism checker computes keys; these are cases whose answers are known by hand."""
import pytest

from backend_M10_Aptitude_OA_Engine import syllogism as sy


def v(premises, conclusions):
    ps = [sy.parse_statement(p) for p in premises]
    cs = [sy.parse_statement(c) for c in conclusions]
    return sy.verdict(ps, cs)


def test_the_four_forms_parse_with_articles_dropped_and_plurals_folded():
    assert sy.parse_statement("All the harmoniums are instruments.") == sy.Statement("A", "harmonium", "instrument")
    assert sy.parse_statement("No scooter is cycle.") == sy.Statement("E", "scooter", "cycle")
    assert sy.parse_statement("Some actors are singers.") == sy.Statement("I", "actor", "singer")
    assert sy.parse_statement("Some X are not Y").form == "O"


@pytest.mark.parametrize("text", ["Some tables being sofa is a possibility.", "Some pagers are definitely not mobiles",
                                  "Taxo is a yellow.", "Hello there"])
def test_anything_else_is_refused_not_guessed(text):
    with pytest.raises(sy.Unparseable):
        sy.parse_statement(text)


def test_workbook_item_some_actors_are_singers():
    got, either = v(["Some actors are singers", "All the singers are dancers"],
                    ["Some actors are dancers", "No singer is actor"])
    assert got == {1} and not either


def test_all_a_are_b_all_b_are_c():
    got, _ = v(["All the harmoniums are instruments", "All the instruments are flutes"],
               ["All the flutes are instruments", "All the harmoniums are flutes"])
    assert got == {2}


def test_conversion_of_some_and_no_is_symmetric():
    got, _ = v(["Some cars are scooters", "No scooter is cycle"],
               ["No car is cycle", "No scooter is car", "Some cars are cycles", "Some scooters are cars"])
    assert got == {4}                                  # "Some scooters are cars" is the converse of a statement


def test_a_particular_premise_does_not_give_a_universal_conclusion():
    got, _ = v(["Some pens are books", "Some books are pencils"],
               ["Some pens are pencils", "Some pencils are pens", "All pencils are pens", "All books are pens"])
    assert got == set()


def test_a_chain_of_universals_with_the_reverse_not_following():
    got, _ = v(["All the goats are tigers", "All the tigers are lions"],
               ["All the goats are lions", "All the lions are goats", "Some lions are goats", "Some tigers are goats"])
    assert got == {1, 3, 4}       # "All X" says some X exists, so the reverse "some" conclusions follow


def test_an_either_or_pair_is_recognised():
    got, either = v(["Some mangoes are yellow", "Some taxo are mangoes"],
                    ["Some taxo are yellow", "No taxo is yellow"])
    assert got == set() and either


def test_contradictory_statements_are_refused():
    with pytest.raises(sy.Unparseable):
        v(["Some a are b", "No a is b"], ["Some b are a"])


@pytest.mark.parametrize("text,n,expect", [
    ("Only (1) and (3)", 4, {1, 3}), ("Only (4)", 4, {4}), ("None of the four.", 4, set()),
    ("All the four", 4, {1, 2, 3, 4}),
    ("if only conclusion I is true.", 2, {1}), ("Only I & II follow", 4, {1, 2}), ("D. All follow.", 4, {1, 2, 3, 4}),
    ("Only I, II and III follow", 4, {1, 2, 3}), ("if either conclusion I or conclusion II is true.", 2, "either"),
    ("if neither conclusion I nor conclusion II is true", 2, set()), ("If both (1) and (2) follow.", 2, {1, 2}),
])
def test_what_an_answer_option_says(text, n, expect):
    got = sy.option_meaning(text, n)
    assert got == (expect if isinstance(expect, str) else frozenset(expect))


def test_key_for_picks_the_one_option_that_matches():
    opts = {"A": "Only (1) and (3)", "B": "Only (3)", "C": "None of the four", "D": "All the four"}
    label, why = sy.key_for(["All x are y", "All y are z"], ["All x are z", "Some z are x", "All z are x"], opts)
    assert label is None                                   # {1, 2}: no option says that
    label, why = sy.key_for(["All x are y", "All y are z"], ["All x are z", "All z are x"],
                            {"A": "Only (1)", "B": "Only (2)", "C": "Both", "D": "None"})
    assert label == "A" and "computed" in why
