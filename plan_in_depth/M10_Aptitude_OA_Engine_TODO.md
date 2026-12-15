# M10 — TODO · Aptitude & Online-Assessment Engine

> **Completion: not re-measured** — the 0% and "No repository" below predate the build. `main` now runs the practice flow end to end: server-authoritative section timers and resume (FR-10.1, 10.2, 10.12), negative marking and cutoffs (10.5), generated quantitative, logical and data-interpretation questions with computed keys (10.6, 10.7, 10.9), the time and accuracy analysis, percentile and guess-versus-skip coaching (10.13, 10.15), quarantine with re-scoring (EC-10.8), and, since 2026-12-15, **the write to the Skill Graph (FR-10.18)**. Not built: the coding section (10.10), the spoken section (10.11), the company pattern library (10.16, no cutoffs invented), and verbal has no concept in M04's ontology. The per-requirement rows below have not been walked against the code, so the figure is not restated here.
>
> _Method: `(met + ½ × partial) ÷ total`, counted from the spec, 2026-08-28. One measure applied the same way to all nineteen modules so they compare; it counts requirements, not screens or gates._

Task list for taking **M10 — Aptitude & Online-Assessment Engine** to 100% of [M10_Aptitude_OA_Engine.md](M10_Aptitude_OA_Engine.md).

> **This is the branch that holds the plan.** The `todo` branch carries the
> spec and this list and nothing else, so the module's own history stays
> about its code. Sync it here when something lands.

> **Read this first when starting a session on M10.** It is the running state of
> the module: what is done, what is next, and what is deliberately deferred.
> Update it as things land — a stale list is worse than no list, because the
> next session trusts it.

- **Repo:** `Aptitude_OA_Engine`

Legend: ✅ done · 🟡 partly done · ⬜ not started

---

## 0. Ideas and scouting

Things worth building that did not come from the spec — usually from reading
somebody else's implementation. **New ideas go at the top of this section.**

The rule we keep arriving at: borrow a **technique**, not a **component**. The
platform's contracts — character offsets, per-fact provenance, permanent
evidence — are more demanding than general-purpose tools assume, so integration
usually costs more than reimplementing the one idea we actually wanted.

_Nothing scouted for this module yet._

---

## 1. Where the module stands

| | |
|---|---|
| Status | **Update 2026-12-07:** quantitative, data-interpretation and wider logical practice are generated in code (`generate/`), and results show time use, the skip counterfactual, topics by accuracy and speed, guess-or-skip and a labelled percentile. The 2026-11-16 note below is out of date where it says these are not built. Still not built: company patterns, Skill Graph writes, coding and spoken sections, review of the draft verbal keys. **Earlier (2026-11-16): started, verbal content only.** Built: a reader for the ASE verbal workbook (`verbal_import.py`), an exact syllogism checker whose keys are computed (`syllogism.py`), and a bank + review sheet (`verbal_bank.py`, `data/verbal/`). 115 backend tests (17 gates) and 3 frontend tests pass, ruff and typecheck clean. 134 of 135 parsed items have a DRAFT key; none is verified or servable until a person confirms it in `REVIEW_verbal_keys.xlsx`. **Also built, as pure logic: section scoring with negative marking, quarantine and re-score (EC-10.8), zero-answer and random-clicking rules, a server-authoritative section clock, and a rule that only verified keys are served or scored (`scoring.py`, `timing.py`, `serving.py`). **A first vertical slice now exists end to end:** a FastAPI server (`/v1/oa`, port 8110, `m10_` tables) with the attempt flow (server clock, in-order locked-in answers, timer submit, resume, abandon, review), and React screens (`/oa`, `/oa/attempt/:id`, `/oa/attempt/:id/result`; `m10Routes`). The Aptitude page lists its areas. **Only areas with data are usable.** Logical (27 syllogisms, keys computed exactly by code) and Verbal (94 model-drafted keys of high or medium confidence, shown tagged "answer key not reviewed yet", never written to the skill profile) are open; Quant and Data interpretation have no questions and stay locked as "coming later". The 13 low-confidence drafts and the one unkeyed item are never served. `M10_SERVE_DRAFTS=0` serves only reviewed and computed keys (Verbal locks again); `M10_UNLOCK_AT` changes how many questions an area needs (default a full section, 10). A reviewer confirming a key in `REVIEW_verbal_keys.xlsx` makes it `verified` and removes its tag. The 10 SAMPLE questions (`data/verbal/sample_items.json`, `M10_ALLOW_SAMPLE=0` turns them off) are now a separate "Try it with sample questions" pattern, never mixed with real questions. Run and checked by hand in a browser: a full 10-question section scored 7/10 as expected, and a refresh resumed on the right question with the right time. Wired into Platform_Shell (tables, theme, routes, nav, module list), uncommitted there. The shell as a whole could not be loaded here: M06 imports `@ai/m07`, which the shell does not alias (not ours). **Not built:** quant, logical and data-interpretation content, company patterns, percentiles, the counterfactual analysis, Skill Graph writes (M04), question bank in M05, review of the 134 draft keys. Run: `cd Backend && .venv/Scripts/python -m uvicorn backend_M10_Aptitude_OA_Engine.app:app --port 8110`, and `cd Frontend/frontend_M10_Aptitude_OA_Engine && npx vite --port 5210`. **Plan error found:** section 6.7 says a blind guess at +1/-0.25 with four options has EV -0.0625; the arithmetic is +0.0625 (break-even is -1/3), so the "you lost 1.5 marks guessing" coaching line is wrong and the code does not say it. Verbal modules not yet imported: sentence completion, rewriting, ordering, reading comprehension, critical reasoning, idioms, phrasal verbs, punctuation, email (see `data/verbal/report.json`). |
| Spec | Written, and the source of every row below. |
| Scope | 19 functional requirements (13 of them P0), 8 acceptance metrics (4 release-blocking), 14 edge cases. |

Everything below is ⬜ because nothing is built. That is the honest state and
it is worth writing down rather than leaving three sections saying
_To fill in._ — the point of this list is that the next session can start from
it instead of re-reading a six-hundred-line spec.

---

## 2. Functional requirements

Spec §4, verbatim. This is the authoritative list.

| FR | | Priority |
|---|---|---|
| FR-10.1 | ⬜ Section-based tests with per-section timing, marking, and cutoffs | P0 |
| FR-10.2 | ⬜ Server-authoritative timers; client clock advisory only | P0 |
| FR-10.3 | ⬜ Configurable navigation: one-way, free, or mark-and-review | P0 |
| FR-10.4 | ⬜ Sectional lock-in when the pattern requires it | P0 |
| FR-10.5 | ⬜ Negative marking per pattern | P0 |
| FR-10.6 | ⬜ Parameterised template generation with verified-unique answers | P0 |
| FR-10.7 | ⬜ Every generated instance solved by an independent solver | P0 |
| FR-10.8 | ⬜ CSP-based logical puzzle generation with uniqueness proof | P1 |
| FR-10.9 | ⬜ Synthetic DI datasets → SVG charts + auto-derived questions | P1 |
| FR-10.10 | ⬜ Coding section reusing M7 | P1 |
| FR-10.11 | ⬜ Versant-style spoken English section | P2 |
| FR-10.12 | ⬜ Autosave every answer; resume after disconnect | P0 |
| FR-10.13 | ⬜ Time-allocation analysis with the skip counterfactual | P0 |
| FR-10.14 | ⬜ Accuracy × speed quadrant per topic | P0 |
| FR-10.15 | ⬜ Percentile vs cohort, or vs synthetic reference when n < 100, labelled | P1 |
| FR-10.16 | ⬜ Company pattern library | P1 |
| FR-10.17 | ⬜ Single-section practice mode | P0 |
| FR-10.18 | ✅ Write results to the Skill Graph as observations — `skill_graph.py`, 2026-12-15: one observation per eligible section (area concept, share right, weight 0.5, `response_model: none`), consent and evidence artifact registered first, `pending` and retried when the analysis is reopened if M04 is down; never for random clicking, network-affected, sample or unreviewed sections, or verbal | P0 |
| FR-10.19 | ⬜ Timer drift < 200 ms over 60 minutes | P0 |

---

## 3. Acceptance gates

Spec §13. A **[GATE]** is release-blocking; the rest are tracked.

| AC | | Target |
|---|---|---|
| AC-10.1 **[GATE]** | ⬜ Generated instances with verified-correct answers | 100% (200-instance verification per template) |
| AC-10.2 **[GATE]** | ⬜ Timer drift over 60 min | < 200 ms |
| AC-10.3 **[GATE]** | ⬜ Answers never lost on disconnect | 100% recovery |
| AC-10.4 **[GATE]** | ⬜ DI sections completable via screen reader | verified manually |
| AC-10.5 | ⬜ Manual answer-key audit mismatches | 0 in 200 |
| AC-10.6 | ⬜ Section completion rate | ≥ 70% |
| AC-10.7 | ⬜ Students who change time-allocation behaviour after 2 attempts | ≥ 40% (measured as reduced max-time-per-question) |
| AC-10.8 | ⬜ Reported wrong-key rate | < 0.5% of served questions |

---

## 4. Edge cases

Spec §12. Listed in full, because several are one afternoon each and are the
difference between a demo and a product.

| EC | | Expected behaviour |
|---|---|---|
| EC-10.1 | ⬜ Refresh mid-section | Resume with correct remaining time (server-derived) |
| EC-10.2 | ⬜ Disconnect 4 minutes | Clock ran; flagged `network_affected`; excluded from Skill Graph |
| EC-10.3 | ⬜ Laptop sleeps 20 min | Section auto-submitted server-side; on wake, shows the analysis |
| EC-10.4 | ⬜ Two tabs open | Second tab is read-only with a warning; responses only accepted from the session that started it |
| EC-10.5 | ⬜ Answers all in 3 minutes (random clicking) | Detected via response-time distribution; analysis says "this looks like random guessing"; not written to Skill Graph |
| EC-10.6 | ⬜ Zero answers | Analysis explains the format instead; no score recorded |
| EC-10.7 | ⬜ Template constraint fails at runtime | Instance discarded, regenerate; if it fails 3×, fall back to a static item and alert |
| EC-10.8 | ⬜ Student reports a wrong answer key | Flag → template quarantined pending review; **all affected attempts re-scored** |
| EC-10.9 | ⬜ Section has fewer verified templates than questions needed | Repeat topics with different templates; if still short, shorten the section and say so |
| EC-10.10 | ⬜ Cohort too small for percentile | Synthetic, labelled |
| EC-10.11 | ⬜ Coding section but device is mobile | Section skipped at start with an explanation |
| EC-10.12 | ⬜ Student takes the same pattern twice | Different instances guaranteed (params reseeded); improvement tracked |
| EC-10.13 | ⬜ Calculator-allowed pattern | On-screen basic calculator provided |
| EC-10.14 | ⬜ Time expires mid-answer | Answer accepted within a 2-second grace, then hard stop |

---

## 5. Data model

Spec §5 declares 8 types. None exist.

| Type | | |
|---|---|---|
| `SectionSpec` | ⬜ | Not written |
| `TestPattern` | ⬜ | Not written |
| `QuestionTemplate` | ⬜ | Not written |
| `DistractorRule` | ⬜ | Not written |
| `TestAttempt` | ⬜ | Not written |
| `SectionState` | ⬜ | Not written |
| `Response` | ⬜ | Not written |
| `SectionAnalysis` | ⬜ | Not written |

---

## 6. Deferred — inter-module

Not gaps in this module. Each needs a module that is not built or not wired
yet, and each is listed so it is not mistaken for an oversight.

The spec names **M12, M15, M16, M19**. Until those are wired, anything
depending on them is blocked rather than unstarted, and the distinction
matters: one is work waiting to be done and the other is work that cannot
begin.

---

## 7. First moves

When work begins, the order that has worked on M01 and M02:

1. **The manifest and the ports.** `module.json` with `depends_on` declaring
   every upstream as OPTIONAL, each with an `on_missing` sentence a student
   can act on. Rule 2: a missing dependency narrows scope, never quality, and
   never silently.
2. **Identity before endpoints.** Router-level `enforce_access` on
   `ai_core.identity`, so no route can be written without it. A per-route
   check is the one somebody omits on the sixteenth endpoint, and the
   sixteenth endpoint is the one that leaks.
3. **The P0 that carries the module's name**, not the easiest one.
4. **Contract gates from the first commit** — every route has a client, every
   hook has a screen, every response field is declared on the frontend. M01
   shipped ten routes nobody could reach before these existed.
5. **A golden corpus before the third extraction fix**, not after. On M02 it
   found four real bugs within an hour of existing.

