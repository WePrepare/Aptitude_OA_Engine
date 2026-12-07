"""Test patterns, and the aptitude areas they belong to. Company patterns (plan 6.x) come later, with the cutoffs M15
reports; none is invented here.

Aptitude is one section of the site with several areas (plan 6.1): quantitative, logical, data interpretation, verbal.
An area is LOCKED until it can run a full section: from the bank's servable questions, from the generator
(``generate/``), or both.
"""
from __future__ import annotations

from dataclasses import dataclass

from .scoring import SectionSpec


@dataclass(frozen=True)
class Pattern:
    id: str
    name: str
    area: str                       # verbal | quant | logical | di | sample
    source: str                     # bank | generated | mixed (both) | sample: labelled sample questions only
    sections: tuple[SectionSpec, ...]
    source_note: str
    navigation: str = "one_way"



PATTERNS: dict[str, Pattern] = {
    "verbal_practice": Pattern(
        id="verbal_practice",
        name="Verbal ability",
        area="verbal",
        source="bank",
        sections=(SectionSpec("Verbal Ability", question_count=10, duration_s=600, marks_correct=1, marks_wrong=0.0),),
        source_note="A short practice section, not a company's real pattern. One mark for each right answer, nothing "
                    "taken off for a wrong one or a blank.",
    ),
    "logical_practice": Pattern(
        id="logical_practice",
        name="Logical reasoning",
        area="logical",
        source="mixed",
        sections=(SectionSpec("Logical Reasoning", question_count=10, duration_s=600, marks_correct=1,
                              marks_wrong=0.0),),
        source_note="Syllogisms, seating, ranking, relations, directions and number series. One mark for "
                    "each right answer, nothing taken off for a wrong one or a blank.",
    ),
    "quant_practice": Pattern(
        id="quant_practice",
        name="Quantitative ability",
        area="quant",
        source="generated",
        sections=(SectionSpec("Quantitative Ability", question_count=10, duration_s=600, marks_correct=1,
                              marks_wrong=0.0),),
        source_note="Percentages, ratios, time and work, speed, counting and more, with new numbers each time. "
                    "One mark for each right answer, nothing "
                    "taken off for a wrong one or a blank.",
    ),
    "di_practice": Pattern(
        id="di_practice",
        name="Data interpretation",
        area="di",
        source="generated",
        sections=(SectionSpec("Data Interpretation", question_count=10, duration_s=600, marks_correct=1,
                              marks_wrong=0.0),),
        source_note="Two sets of made-up figures, each with a chart, a table and five questions. "
                    "One mark for each right answer, nothing "
                    "taken off for a wrong one or a blank.",
    ),
    "sample_try": Pattern(
        id="sample_try",
        name="Try it with sample questions",
        area="sample",
        source="sample",
        sections=(SectionSpec("Sample section", question_count=10, duration_s=600, marks_correct=1, marks_wrong=0.0),),
        source_note="Sample questions only, to try the timer, the one-way flow and the results. They are not from the "
                    "real question bank and say nothing about how you would do in a real test.",
    ),
}
