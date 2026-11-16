"""Test patterns, and the aptitude areas they belong to. Company patterns (plan 6.x) come later, with the cutoffs M15
reports; none is invented here.

Aptitude is one section of the site with several areas (plan 6.1): quantitative, logical, data interpretation, verbal.
An area is LOCKED until it has enough servable questions to run a full section, so it unlocks by itself as content
arrives. Only an area with data is usable; one with none is listed as not built, so a student can see what is coming.
"""
from __future__ import annotations

from dataclasses import dataclass

from .scoring import SectionSpec


@dataclass(frozen=True)
class Pattern:
    id: str
    name: str
    area: str                       # verbal | logical | sample
    source: str                     # bank: verified questions only | sample: labelled sample questions only
    sections: tuple[SectionSpec, ...]
    source_note: str
    navigation: str = "one_way"


@dataclass(frozen=True)
class Area:
    """An aptitude area with nothing to practise yet. Shown, locked, so the page reads as the whole aptitude section."""
    id: str
    name: str
    blurb: str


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
        source="bank",
        sections=(SectionSpec("Logical Reasoning", question_count=10, duration_s=600, marks_correct=1,
                              marks_wrong=0.0),),
        source_note="Syllogisms: which conclusions follow from the statements. One mark for each right answer, nothing "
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

#: Areas the plan lists that have no questions yet. Listed in the order a student would expect them.
UNBUILT: tuple[Area, ...] = (
    Area("quant", "Quantitative ability", "Numbers, percentages, time and work, speed and distance."),
    Area("di", "Data interpretation", "Tables and charts, with questions on them."),
)
