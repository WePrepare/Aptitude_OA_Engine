"""Test patterns, and the aptitude areas they belong to. Company patterns (plan 6.x) come later, with the cutoffs M15
reports; none is invented here.

Aptitude is one section of the site with several areas (plan 6.1): quantitative, logical, data interpretation, verbal.
An area is LOCKED until it can run a full section: from the bank's servable questions, from the generator
(``generate/``), or both.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace

from . import config
from .generate import core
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
    calculator_allowed: bool = False
    section_navigation: tuple[str, ...] = ()
    section_patterns: tuple[str, ...] = ()
    rough_sheet_prompt: bool = False
    section_numeric: tuple[int, ...] = ()          # how many typed-answer questions each section asks
    numeric: int = 0
    topic: str | None = None                       # a drill serves one topic
    company: str | None = None
    hidden: bool = False                           # offered from a result, not on the Aptitude page

    def for_section(self, index: int) -> Pattern:
        if not self.section_patterns:
            return self
        base = PATTERNS[self.section_patterns[index]]
        numeric = self.section_numeric[index] if self.section_numeric else 0
        return replace(base, sections=(self.sections[index],), navigation=self.section_navigation[index],
                       numeric=numeric)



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


_FULL_AREAS = ("quant_practice", "logical_practice", "di_practice")
PATTERNS["full_practice"] = Pattern(
    id="full_practice", name="Timed aptitude assessment", area="combined", source="combined",
    sections=tuple(replace(PATTERNS[p].sections[0], marks_wrong=-0.25, cutoff_pct=60) for p in _FULL_AREAS),
    calculator_allowed=True, rough_sheet_prompt=True, section_patterns=_FULL_AREAS,
    section_navigation=("one_way", "free", "mark_review"),
    source_note="Three timed sections. Each has a 60% practice target and a quarter-mark penalty for a wrong answer. "
                "These are practice settings, not employer cutoffs.",
)

def _company(entry: dict) -> Pattern:
    """A company pattern from data/patterns.json. Each needs a source note saying what is known and what is ours."""
    bases = [PATTERNS[s["from"]] for s in entry["sections"]]
    sections = tuple(
        replace(base.sections[0], **{k: s[k] for k in ("name", "question_count", "duration_s", "marks_wrong",
                                                       "cutoff_pct", "cutoff_source") if k in s})
        for base, s in zip(bases, entry["sections"], strict=True))
    return Pattern(
        id=entry["id"], name=entry["name"], area="company", source="combined", sections=sections,
        source_note=entry["source_note"], company=entry["company"],
        calculator_allowed=entry.get("calculator_allowed", False),
        rough_sheet_prompt=entry.get("rough_sheet_prompt", False),
        section_patterns=tuple(s["from"] for s in entry["sections"]),
        section_navigation=tuple(s.get("navigation", "one_way") for s in entry["sections"]),
        section_numeric=tuple(s.get("numeric", 0) for s in entry["sections"]))


for _entry in json.loads((config.ROOT / "data" / "patterns.json").read_text(encoding="utf-8")):
    PATTERNS[_entry["id"]] = _company(_entry)

PATTERNS["skip_drill"] = Pattern(
    id="skip_drill", name="Skip-decision practice", area="quant+logical", source="generated", hidden=True,
    sections=(SectionSpec("Skip-decision practice", question_count=10, duration_s=480, marks_correct=1,
                          marks_wrong=-0.25),),
    source_note="Less time than the questions need and a quarter mark off for a wrong one: choose what to leave.")


def slug(topic: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")


#: Topics that can be drilled: the ones made in code, so there is always a fresh question.
DRILLS: dict[str, tuple[str, str]] = {slug(t.topic): (t.area, t.topic) for t in core.TEMPLATES.values()}


def pattern_of(pattern_id: str) -> Pattern | None:
    if pattern_id in PATTERNS:
        return PATTERNS[pattern_id]
    kind, _, name = pattern_id.partition(":")
    if kind != "drill" or name not in DRILLS:
        return None
    area, topic = DRILLS[name]
    return Pattern(
        id=pattern_id, name=f"Drill: {topic}", area=area, source="generated", topic=topic, hidden=True,
        sections=(SectionSpec(f"Drill: {topic}", question_count=10 if area == "di" else 8, duration_s=720,
                              marks_correct=1, marks_wrong=0.0),),
        source_note="One topic, new questions each time. Nothing is taken off for a wrong answer.")
