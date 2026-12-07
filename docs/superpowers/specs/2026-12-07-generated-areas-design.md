# M10: generated quantitative, logical and data-interpretation areas, and results analysis

Approved 2026-12-07. Spec: `plan_in_depth/M10_Aptitude_OA_Engine.md` (§6.2, 6.3, 6.6–6.8, 13).

## Intent
Students can practise only verbal and syllogisms today. Make quantitative and data interpretation usable, widen
logical, and tell the student where the marks went.

## Goals
- Questions made in code, every one checked by a second, independent method (FR-10.6, 10.7, AC-10.1).
- Logical puzzles with exactly one solution, proved by search (FR-10.8).
- Data-interpretation sets drawn as a chart with the full table beside it (FR-10.9).
- Time use, the skip counterfactual, accuracy × speed by topic, guess-or-skip, a percentile (FR-10.13–10.15).

## Not goals
Coding and spoken sections, company patterns, writing to the Skill Graph, free or mark-and-review navigation.
No model and no API key anywhere.

## Approaches considered
1. **Generate on demand from `(template, seed)` (chosen).** No storage, no schema change, endless variants. A
   changed template changes old reviews, so a template is never edited in place: it gets a new version.
2. Pre-generate a pool into JSON. Easy to audit, but finite (public by the end of the week, spec Trap 2).
3. Generate and store each instance in the database. Robust to edits, but needs new tables and there are no
   migrations on the platform.

## Design
- Item id `gen:<template-id>:<seed>` (data interpretation adds `:<question>`). `bank.items_for(ids)` returns bank
  and generated items alike. Key tier is `computed`.
- A template gives: parameters, the answer, named wrong answers (one per real mistake), an explanation, and
  `is_correct(params, value)` that does not use the answer's formula. Exactly one of the four options must pass it.
- A pinned fingerprint per template version fails the tests if its questions change without a new version.
- `quarantine.json` takes a template id as well as an item id.
- The percentile is against the batch only with 100 or more students; otherwise an assumed distribution, labelled
  as not based on real students.

- One difference from spec 6.6: with negative marking, the questions the saved time would reach are counted with the
  chance of getting them wrong, not only of getting them right.

## Left to the builder
Which templates (about 16 quantitative, 5 logical, 3 dataset kinds), chart styling, wording.
