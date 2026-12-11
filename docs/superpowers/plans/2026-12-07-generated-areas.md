# Generated aptitude areas and results analysis: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, task by task.

**Goal:** quantitative, logical and data-interpretation practice from code, and an analysis of where marks went.
**Architecture:** `generate/` builds an item from `(template, seed)`; `bank.items_for` serves bank and generated items
alike; `insight.py` is pure analysis over a section's responses.
**Tech stack:** Python 3.12 (stdlib `random`, `fractions`, `itertools`), FastAPI, React 19, inline SVG.
**Spec:** `docs/superpowers/specs/2026-12-07-generated-areas-design.md`

## Global constraints
- No model, no key, no network, no new dependency, no database change.
- 200 instances per template verify (AC-10.1). Four options, exactly one passes `is_correct`.
- A synthetic percentile is always labelled. Cohort percentile only at n >= 100, last 90 days.
- Tests before code. Commit per task. Push only when the user says.

## Review focus
- A key never reaches a question before the section ends (generated items included).
- The same id rebuilds the same question in another process.
- A template pulled in `quarantine.json` leaves both score and maximum.
- A section with no answers, or all one topic, still analyses without a division by zero.
- An unknown or tampered `gen:` id returns nothing, never raises.

## Tasks
1. **Engine and quantitative** — `generate/core.py` (`Template(id, topic, build)`, `Draft(stem, answer, wrong, explain,
   is_correct, data=None)`, `make(item_id) -> dict | None`, `ids_for(area, n, seed) -> list[str]`), `generate/quant.py`.
   Tests `tests/test_generate.py`: 200 seeds per template; one passing option; deterministic across processes;
   pinned fingerprints; bad ids give `None`.
2. **Logical** — `generate/logical.py`: linear seating, ranking order (both solved by enumerating permutations),
   blood relations, direction sense, number series. Tests: exactly one solution by brute force.
3. **Data interpretation** — `generate/di.py`: three dataset kinds, five questions each, `item["data"] =
   {title, unit, columns, rows, chart}`. Tests: every answer recomputed from `data` alone.
4. **Serving** — `patterns.py` (`quant_practice`, `di_practice`; `logical_practice` mixes bank and generated),
   `bank.items_for(ids)`, `bank.banned_among(ids)`; `runner.py` uses them. API tests: start, answer, analyse, quarantine.
5. **Analysis** — `insight.py`: `analyse(spec, questions, prior_accuracy) -> dict` (time sinks, counterfactual, skip
   calls, topic quadrants, guess advice) and `percentile(percent, cohort) -> dict`. Added to each section as `insight`.
6. **Screens** — `DataBlock.tsx` (SVG chart plus table), `OaRunner`, `OaResult`, `types.ts`. Typecheck, tests, build,
   then a real run in the browser.

## Local verification, 2026-12-10

All six tasks have implementations. A Python 3.12 check exercised 200 seeds for each of the 27 templates
(7,800 items including DI subquestions). Each item had four distinct choices and exactly one solver-approved
key. All template fingerprints matched. The generator now checks the proposed key at runtime, rejects
noncanonical item IDs, and replaces a DI set when an individual question in it has been quarantined.

All nine frontend unit tests passed using locally available Vitest and React dependencies. Full API tests,
frontend typecheck, production build and a live browser attempt still need verification with the project's
dependencies installed. The local caches lacked required packages and the package registry was unreachable.

Later on 2026-12-10, with dependencies installed from a local Platform_Core v0.43.1: 429 backend tests passed
(3 skipped), plus ruff, typecheck, 9 frontend tests and the production build. M04 and M07 were run for real, and a
full assessment was clicked through the screens in a simulated DOM. A real-browser pass is still outstanding.
