"""Test patterns. One so far: a short verbal practice section. Company patterns (plan 6.x) come later, with the cutoffs
M15 reports; none is invented here."""
from __future__ import annotations

from dataclasses import dataclass

from .scoring import SectionSpec


@dataclass(frozen=True)
class Pattern:
    id: str
    name: str
    sections: tuple[SectionSpec, ...]
    source_note: str
    navigation: str = "one_way"


PATTERNS: dict[str, Pattern] = {
    "verbal_practice": Pattern(
        id="verbal_practice",
        name="Verbal practice",
        sections=(SectionSpec("Verbal Ability", question_count=10, duration_s=600, marks_correct=1, marks_wrong=0.0),),
        source_note="A short practice section, not a company's real pattern. One mark for each right answer, nothing "
                    "taken off for a wrong one or a blank.",
    ),
}
