# M10 — Aptitude & Online-Assessment Engine

> **Master plan reference:** §36 · **Phase:** 2 · **Owner:** E3 · **Depends on:** M4, M5, M7 (coding OA) · **Feeds:** M4, M16, M19
> **The front-end of every Indian campus drive — and the module every foreign competitor ignores.**

---

## 1. In one paragraph

Most students are eliminated before anyone speaks to them. The aptitude round — quant, logical, data interpretation, verbal, sometimes a Versant-style spoken English test and a timed coding section — is the actual bottleneck of Indian campus placement, and it is a *pattern* problem more than a knowledge problem: sectional cutoffs, negative marking, one-way navigation, and a clock. This module reproduces those patterns faithfully, generates infinite fresh questions from parameterised templates so the bank can never leak or run out, and — the part that matters — tells the student not just what they got wrong but **which questions they should have skipped**.

---

## 2. Reverse-thinking: the user

### 2.1 What actually eliminates students

| Cause | Frequency | Our counter |
|---|---|---|
| Ran out of time (spent 6 min on one puzzle) | Very high | Time-allocation analytics + skip training |
| Negative marking (guessed too much) | High | Guess-vs-skip expected-value coaching |
| Failed a sectional cutoff despite a good total | High | Per-section cutoff simulation |
| Genuinely doesn't know the topic | Medium | Targeted drills |
| Panicked at the format (one-way nav, no back button) | Medium | Faithful format simulation |

**Three of the top five are strategy, not knowledge.** No existing tool coaches strategy. That's the opening.

### 2.2 The experience must be *stressful in the right way*

A practice test that lets you go back, take your time, and see the answer immediately teaches nothing about a real OA. So:

- **Server-authoritative timer.** Client clock is display only. Refreshing does not reset anything.
- **One-way navigation when the real pattern is one-way.** No back button. This is uncomfortable and it is the point.
- **Sectional lock-in.** Finish quant, you cannot return, even with time left.
- **Negative marking shown up front**, exactly as the real pattern specifies.
- **No answers until the section ends.**

But with one humane addition the real thing lacks: **you can abandon a section and still get the analysis.** A student who panics and quits at question 8 still learns why.

### 2.3 The screens

#### Pre-test

```
┌──────────────────────────────────────────────────────────────┐
│  TCS NQT pattern · 90 minutes                                │
│                                                              │
│  Section          Questions   Time    Cutoff*   Marking      │
│  Numerical Ability     20     25 min    60%     +1 / −0.25   │
│  Verbal Ability        25     25 min    55%     +1 / 0       │
│  Reasoning Ability     20     25 min    60%     +1 / −0.25   │
│  Coding                 2     15 min     1/2    partial      │
│                                                              │
│  ⚠ Sections are locked once you move on.                     │
│  ⚠ You cannot go back to a previous question.                │
│                                                              │
│  *Cutoffs are what students reported last season, not        │
│   official. Treat them as a target, not a rule.              │
│                                                              │
│  [ Practice one section ]     [ Take the full test → ]       │
└──────────────────────────────────────────────────────────────┘
```

The cutoff disclaimer is important and honest: we don't have official cutoffs, we have crowd-sourced ones (M15), and saying so protects trust.

**"Practice one section"** exists because 90 minutes is a big commitment. Most students will start with one 25-minute section, and that's a much better first experience than a bounce.

#### During

```
┌──────────────────────────────────────────────────────────────┐
│ Numerical Ability          Q 7 of 20            18:42 ⏱      │
│ ─────────────────────────────────────────────────────────────│
│                                                              │
│  A train 240 m long passes a pole in 12 seconds. How long    │
│  will it take to pass a platform 360 m long?                 │
│                                                              │
│   ○ 20 seconds        ○ 24 seconds                           │
│   ○ 30 seconds        ○ 36 seconds                           │
│                                                              │
│  [ 🚩 Mark & skip ]                        [ Next → ]        │
│                                                              │
│  ●●●●●●○○○○○○○○○○○○○○   6 answered · 1 skipped               │
└──────────────────────────────────────────────────────────────┘
```

**"Mark & skip" is deliberately as prominent as "Next".** Skipping is a skill, not a failure, and the UI should say so. In the analysis we tell them whether their skips were good calls.

**Time colour changes at 25% and 10% remaining** — not a red flashing panic, a calm amber then red. And there's a per-question soft target (`~75s`) shown subtly, because most students have no idea what pace they should be at.

#### The analysis (this is the product)

```
  Numerical Ability — 13/20 · 62% · above the reported cutoff ✓

  WHERE YOUR TIME WENT
  Q3  ████████████████████ 4:20   ✗ wrong    ← this cost you 3 questions
  Q7  ███ 0:48                    ✓
  Q11 ██████ 1:30                 ✓
  Q14 ██████████████ 3:10         ✗ wrong
  Q18 —  not reached
  Q19 —  not reached
  Q20 —  not reached

  THE PATTERN
  You spent 7:30 on two questions you got wrong, and never
  reached three you'd very likely have got right (they're on
  percentages — you're 90% on those).

  Skipping Q3 and Q14 would have scored you 15/20 instead of 13.

  YOUR SKIP DECISIONS
  ✓ Q9  skipped — good call, it was a hard P&C
  ✗ Q3  should have skipped after 90 seconds

  ACCURACY vs SPEED BY TOPIC
                    accuracy      avg time
  Percentages         90%          52s      ← your strength, do these first
  Time & Distance     40%         3:10      ← slow AND wrong: skip these
  Ratios              75%          1:20
  P&C                 33%         2:40      ← learn or skip, don't gamble

  [ Drill: Time & Distance (12 min) ]  [ Practise skip decisions (8 min) ]
```

**"Skipping Q3 and Q14 would have scored you 15/20"** is the single most valuable sentence this module produces. It is a counterfactual the student can act on immediately, and no other tool computes it.

The **accuracy × speed quadrant** is the diagnostic: fast-and-right (do first), slow-and-right (do if time), fast-and-wrong (dangerous — you don't know you don't know), slow-and-wrong (skip on sight).

---

## 3. Reverse-thinking: the developer

### 3.1 The six traps

**Trap 1 — Client-side timers.** A student refreshes, opens devtools, or their laptop sleeps. Any of these breaks a client timer, and one of them is cheating. *Counter: server holds `section_started_at`; every response is validated against server time; the client clock is decoration (§6.4).*

**Trap 2 — A fixed question bank.** With 60 students in a batch and WhatsApp, a fixed bank is public by Thursday. *Counter: parameterised templates generating verified-unique instances (§6.2). This is the architectural decision that makes the module durable.*

**Trap 3 — Generated questions with wrong answers.** A template with a bad formula silently teaches the wrong thing to hundreds of students. *Counter: every generated instance is solved by an independent solver at generation time, and the template is only released after 200 instances verify (§6.3).*

**Trap 4 — Losing answers on disconnect.** Campus wifi drops. Losing 18 answers at minute 22 is unforgivable. *Counter: answer on every selection, optimistic local write + server sync, idempotent by `(attempt_id, question_index)` (§6.5).*

**Trap 5 — Percentiles from nothing.** Reporting a percentile with 12 students in the pool is meaningless and misleading. *Counter: a synthetic reference distribution (calibrated from reported real cutoffs) until n ≥ 100, and label which one is in use.*

**Trap 6 — DI charts that aren't accessible.** A bar chart as an image means a screen-reader user cannot take the test at all. *Counter: charts rendered as SVG with a full data table in the DOM (§8).*

### 3.2 The non-obvious hard parts

1. **Template design is the real work.** A good quant template has parameters that keep the answer an integer, keep distractors plausible, and vary the *structure* not just the numbers. Budget 45 minutes per template, not 10.
2. **Distractors must be principled.** Good MCQ distractors correspond to specific mistakes (forgot to convert units, used the wrong formula, off-by-one). Random wrong numbers make the question easier and teach nothing.
3. **Logical puzzles need a solver.** Seating arrangement / blood relations must be generated *with* a uniqueness guarantee — a CSP that produces the puzzle and proves exactly one solution exists.
4. **Sectional timing under disconnect.** If a student drops for 4 minutes, do they get the time back? Policy decision with fairness implications (see §15).
5. **The Versant-style spoken section** needs M12's speech pipeline and is the hardest to score fairly across accents. It ships last.

---

## 4. Functional requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-10.1 | Section-based tests with per-section timing, marking, and cutoffs | P0 |
| FR-10.2 | Server-authoritative timers; client clock advisory only | P0 |
| FR-10.3 | Configurable navigation: one-way, free, or mark-and-review | P0 |
| FR-10.4 | Sectional lock-in when the pattern requires it | P0 |
| FR-10.5 | Negative marking per pattern | P0 |
| FR-10.6 | Parameterised template generation with verified-unique answers | P0 |
| FR-10.7 | Every generated instance solved by an independent solver | P0 |
| FR-10.8 | CSP-based logical puzzle generation with uniqueness proof | P1 |
| FR-10.9 | Synthetic DI datasets → SVG charts + auto-derived questions | P1 |
| FR-10.10 | Coding section reusing M7 | P1 |
| FR-10.11 | Versant-style spoken English section | P2 |
| FR-10.12 | Autosave every answer; resume after disconnect | P0 |
| FR-10.13 | Time-allocation analysis with the skip counterfactual | P0 |
| FR-10.14 | Accuracy × speed quadrant per topic | P0 |
| FR-10.15 | Percentile vs cohort, or vs synthetic reference when n < 100, labelled | P1 |
| FR-10.16 | Company pattern library | P1 |
| FR-10.17 | Single-section practice mode | P0 |
| FR-10.18 | Write results to the Skill Graph as observations | P0 |
| FR-10.19 | Timer drift < 200 ms over 60 minutes | P0 |

---

## 5. Data contracts

```python
class SectionSpec(BaseModel):
    name: str
    topics: list[str]
    question_count: int
    duration_s: int
    marks_correct: float
    marks_wrong: float          # negative
    marks_skipped: float        # usually 0
    cutoff_pct: float | None
    cutoff_source: Literal["reported","official","estimated"]
    navigation: Literal["one_way","free","mark_review"]
    adaptive: bool

class TestPattern(BaseModel):
    id: str
    name: str                   # "TCS NQT 2025", "AMCAT standard"
    company_ids: list[UUID]
    sections: list[SectionSpec]
    total_duration_s: int
    calculator_allowed: bool
    rough_sheet_prompt: bool
    source_note: str            # provenance for the disclaimer

class QuestionTemplate(BaseModel):
    id: str
    topic: str
    difficulty_band: Literal["easy","medium","hard"]
    stem_template: str          # "A train {L} m long passes a pole in {t} s..."
    params: dict[str, ParamSpec]
    constraints: list[str]      # "answer must be integer", "L % 12 == 0"
    solver: str                 # python expression or a named function
    distractor_rules: list[DistractorRule]   # each maps to a specific error
    explanation_template: str
    verified_instances: int
    verification_passed: bool

class DistractorRule(BaseModel):
    name: str                   # "forgot_platform_length"
    expression: str
    teaches: str                # the misconception it represents

class TestAttempt(BaseModel):
    id: UUID
    candidate_id: UUID
    pattern_id: str
    started_at: datetime
    section_states: list[SectionState]
    status: Literal["in_progress","completed","abandoned","expired"]

class SectionState(BaseModel):
    section_index: int
    started_at: datetime | None
    ends_at: datetime | None    # SERVER computed
    locked: bool
    questions: list[UUID]       # generated instances, fixed at section start
    responses: list[Response]

class Response(BaseModel):
    question_index: int
    selected: str | None
    marked_for_review: bool
    first_seen_at_ms: int
    answered_at_ms: int | None
    time_spent_ms: int
    revisits: int
    changed_answer: bool

class SectionAnalysis(BaseModel):
    score: float; max_score: float; percent: float
    cutoff_met: bool | None
    time_waterfall: list[QuestionTime]
    skip_quality: list[SkipJudgement]
    counterfactual_score: float          # THE number
    counterfactual_explanation: str
    topic_quadrants: list[TopicQuadrant] # accuracy × speed
    unreached: int
    percentile: float | None
    percentile_basis: Literal["cohort","synthetic"]
```

---

## 6. The pipeline in minute detail

### 6.1 Content inventory (Phase 2 target)

| Section | Templates | Static items | Notes |
|---|---|---|---|
| Quantitative | 120 templates × ~50 variants each | 200 | Covers the standard 14 topics |
| Logical | 40 CSP generators + 60 templates | 150 | Seating/puzzles are CSP; series/coding are templates |
| Data interpretation | 25 dataset generators | 60 | Each generates chart + 3–5 questions |
| Verbal | 40 templates | 400 | RC passages are curated (generation quality is poor here) |
| Coding OA | — | 80 problems | Reuses M7 |
| Spoken English | 6 task types | 40 prompts | Phase 3 |

**Verbal is deliberately mostly static.** Generated reading-comprehension passages and vocabulary questions are noticeably worse than curated ones, and students notice. Be honest about where generation works.

### 6.2 Template generation

```python
# Example template
QuestionTemplate(
  id="quant.tsd.train_platform.v1",
  topic="time_speed_distance",
  stem_template=("A train {L} m long passes a pole in {t} seconds. "
                 "How long will it take to pass a platform {P} m long?"),
  params={
    "L": ParamSpec(kind="int", range=(120, 400), step=20),
    "t": ParamSpec(kind="int", range=(6, 20)),
    "P": ParamSpec(kind="int", range=(100, 600), step=20),
  },
  constraints=[
    "(L + P) * t % L == 0",        # keeps the answer an integer
    "P != L",                       # avoids a degenerate case
  ],
  solver="(L + P) * t / L",
  distractor_rules=[
    DistractorRule(name="used_platform_only", expression="P * t / L",
                   teaches="forgot the train's own length"),
    DistractorRule(name="added_times", expression="t + P * t / L",
                   teaches="added instead of using total distance"),
    DistractorRule(name="ratio_inverted", expression="L * t / (L + P)",
                   teaches="inverted the ratio"),
  ],
  explanation_template=("Speed = {L}/{t} = {speed} m/s. To pass the platform the "
                        "train covers {L}+{P} = {total} m. Time = {total}/{speed} = {ans} s."),
)
```

**Distractors that map to real misconceptions are what make the analysis useful** — when a student picks `used_platform_only`, we know exactly what they misunderstand, and the drill targets that specifically. This is worth the extra authoring effort.

### 6.3 Instance verification
At template-authoring time, generate 200 instances and assert for every one:
- all constraints satisfied,
- the solver produces a value of the expected type (integer where required),
- all distractors differ from the answer and from each other,
- no distractor is "more correct" under a plausible reading,
- the explanation renders without missing variables.

Only then `verification_passed = True`. Instances generated at test time are additionally spot-checked (constraints re-asserted) before serving.

### 6.4 Timing (server-authoritative)
```
POST /sections/{i}/start → server sets started_at, ends_at = started_at + duration
                           returns questions + ends_at (absolute UTC)
client renders a countdown from ends_at, resyncing every 15 s
every response POST validated: reject if server_now > ends_at + 2s grace
section auto-submits server-side at ends_at regardless of client state
```
Drift target < 200 ms over 60 minutes, achieved by absolute-time countdown rather than an interval accumulator (`setInterval` drifts badly on a throttled background tab — this is a real bug and a common one).

**Disconnect policy (see §15 for the open question):** default is *the clock keeps running*, matching reality, with a logged `disconnect_duration`. If a disconnect exceeded 60 s, the analysis notes it and the score is flagged `network_affected` so it doesn't pollute the Skill Graph.

### 6.5 Answer persistence
```
On selection: optimistic local write → POST /responses (idempotent on
              (attempt_id, section_index, question_index))
              retry queue with exponential backoff
On reconnect: GET /attempts/{id}/state → reconcile, server wins on conflict
              (server is the record; the client may have unsent tail)
```

### 6.6 The counterfactual analysis (the differentiator)

```python
def skip_counterfactual(section: SectionState) -> tuple[float, str]:
    """What if they'd skipped their time sinks?"""
    time_sinks = [r for r in responses if r.time_spent_ms > 2.5 * median_time
                                       and r.is_wrong]
    recovered_ms = sum(r.time_spent_ms for r in time_sinks)

    # Which unreached questions would they likely have got right?
    # Use topic-level accuracy from THIS attempt + their Skill Graph prior
    unreached = [q for q in questions if not seen]
    expected = sorted(unreached, key=lambda q: -p_correct(q, candidate))
    gained, spent = 0.0, 0
    for q in expected:
        if spent + median_time_for(q.topic) > recovered_ms: break
        gained += p_correct(q, candidate) * marks_correct
        spent  += median_time_for(q.topic)

    new_score = score - sum(marks_wrong_penalty(r) for r in time_sinks) + gained
    return new_score, explain(time_sinks, expected[:len(...)])
```

**Skip judgement per question:**
```
good_skip  : skipped, and p_correct(topic) < 0.4        → "right call"
bad_skip   : skipped, and p_correct(topic) > 0.75       → "you'd probably have got this"
should_skip: answered wrong after > 2× median time      → "should have moved on at 90s"
good_solve : answered right within median time          → ✓
```

### 6.7 Guess-vs-skip expected value (negative marking coaching)
```
EV(guess) = p·(+1) + (1-p)·(-0.25)      with 4 options and no elimination, p = 0.25 → EV = -0.0625
EV(guess | 1 option eliminated)         p = 0.333 → EV = +0.167   → GUESS
```
The report teaches this explicitly with the student's own numbers: *"You guessed on 6 questions with no elimination and lost 1.5 marks. Guessing is only worth it once you've ruled out one option."*

### 6.8 Percentiles
```
n_cohort ≥ 100  → empirical percentile within (institute, pattern, 90-day window)
n_cohort < 100  → synthetic reference distribution, LABELLED as such:
                  "estimated percentile — based on reported score distributions,
                   not your batch"
```
The synthetic distribution is fitted per section from reported cutoffs and typical pass rates in the M15 corpus. Never present a synthetic percentile as if it were cohort-based.

### 6.9 Skill Graph writes
Each section produces observations: `(concept, outcome, difficulty, weight=0.5)` — weight is lower than an interview turn because MCQ evidence is weaker per item, but volume compensates. Speed is recorded separately as a `pace` fact, not as mastery.

---

## 7. API surface

```
GET  /v1/oa/patterns                     library + company mapping
POST /v1/oa/attempts                     {pattern_id, sections?} → attempt
POST /v1/oa/attempts/{id}/sections/{i}/start   → questions + ends_at
POST /v1/oa/attempts/{id}/responses      idempotent
GET  /v1/oa/attempts/{id}/state          reconnect reconciliation
POST /v1/oa/attempts/{id}/sections/{i}/submit
POST /v1/oa/attempts/{id}/abandon        still produces analysis
GET  /v1/oa/attempts/{id}/analysis
GET  /v1/oa/templates/{id}/preview       internal: authoring
POST /v1/oa/templates/{id}/verify        internal: 200-instance verification
```

---

## 8. UI specification

**Components:** `PatternCard` · `SectionIntro` · `QuestionView` (MCQ / numeric / DI-with-chart) · `Timer` (absolute-time based) · `ProgressStrip` · `MarkSkipButton` · `SectionSubmitDialog` · `TimeWaterfall` · `QuadrantChart` · `CounterfactualCard` · `SkipJudgementList`

**States:**

| Component | Loading | Error | Edge |
|---|---|---|---|
| QuestionView | skeleton (rare — questions are pre-fetched at section start) | "Couldn't load — retrying" with the timer paused during a genuine outage | image-based DI has an SVG fallback |
| Timer | — | on desync > 3 s, resync silently from server | tab backgrounded → recompute from absolute time on focus |
| Analysis | skeleton | "Analysis is still computing" | abandoned attempt → partial analysis, clearly labelled |

**Accessibility [important for this module specifically]:**
- All DI charts are **SVG with an adjacent `<table>`** carrying the same data. A blind student can take the DI section.
- Timer announced at 10/5/2/1 minutes via ARIA live (`polite`, so it doesn't interrupt reading).
- Full keyboard: `1-4` select options, `Space` mark & skip, `Enter` next.
- No colour-only signalling anywhere (the timer uses shape + text as well as colour).
- Font scaling to 200% without layout breakage — students with visual impairment routinely use this.

**Mobile:** fully supported. Aptitude on a phone is realistic (many students practise on phones), the layout is single-column, and the option targets are ≥48 px.

---

## 9. Edge cases

| ID | Case | Behaviour |
|---|---|---|
| EC-10.1 | Refresh mid-section | Resume with correct remaining time (server-derived) |
| EC-10.2 | Disconnect 4 minutes | Clock ran; flagged `network_affected`; excluded from Skill Graph |
| EC-10.3 | Laptop sleeps 20 min | Section auto-submitted server-side; on wake, shows the analysis |
| EC-10.4 | Two tabs open | Second tab is read-only with a warning; responses only accepted from the session that started it |
| EC-10.5 | Answers all in 3 minutes (random clicking) | Detected via response-time distribution; analysis says "this looks like random guessing"; not written to Skill Graph |
| EC-10.6 | Zero answers | Analysis explains the format instead; no score recorded |
| EC-10.7 | Template constraint fails at runtime | Instance discarded, regenerate; if it fails 3×, fall back to a static item and alert |
| EC-10.8 | Student reports a wrong answer key | Flag → template quarantined pending review; **all affected attempts re-scored** |
| EC-10.9 | Section has fewer verified templates than questions needed | Repeat topics with different templates; if still short, shorten the section and say so |
| EC-10.10 | Cohort too small for percentile | Synthetic, labelled |
| EC-10.11 | Coding section but device is mobile | Section skipped at start with an explanation |
| EC-10.12 | Student takes the same pattern twice | Different instances guaranteed (params reseeded); improvement tracked |
| EC-10.13 | Calculator-allowed pattern | On-screen basic calculator provided |
| EC-10.14 | Time expires mid-answer | Answer accepted within a 2-second grace, then hard stop |

**EC-10.8 is a P0 correctness path.** A wrong answer key that goes unfixed teaches hundreds of students a wrong method. Build the quarantine + re-score flow in Phase 2, not later.

---

## 10. Failure modes & fallbacks

| Failure | Fallback | User sees |
|---|---|---|
| Generation service down | Serve from a pre-generated instance pool (kept at 5,000 instances) | Nothing |
| Response POST fails | Retry queue; local state authoritative until synced | Small "saving…" indicator |
| Server timer unreachable | Client continues from the last known `ends_at`; reconcile on reconnect | Nothing |
| Analysis job fails | Raw score shown immediately; analysis retried and emailed | "Detailed analysis coming shortly" |
| Chart rendering fails | Data table only | Fully usable |

**Keep a pre-generated instance pool.** It costs a nightly job and removes generation from the critical path entirely.

---

## 11. Performance & cost budget

| Operation | p95 | Cost |
|---|---|---|
| Section start (25 instances) | 700 ms | ~0 (pool) |
| Response POST | 90 ms | — |
| Section analysis | 3 s | ~0 (deterministic) |
| Full-test analysis | 6 s | ₹0.4 (only the narrative summary uses a model) |
| Nightly pool generation (5,000 instances) | 6 min | ~0 (templates are code) |

**Near-zero marginal cost per attempt.** This is the cheapest module in the platform to operate and one of the highest-value — worth remembering when the budget conversation happens.

---

## 12. Test plan

**Unit** — every template × 200 instances: constraints hold, answer type correct, distractors distinct · CSP puzzle uniqueness · negative-marking arithmetic · counterfactual calculation on 20 hand-constructed attempts.

**Timing** — automated: start a section, sleep, assert server auto-submit at exactly `ends_at` · background the tab for 5 minutes, assert drift < 200 ms · refresh 10 times, assert time is monotonic and correct.

**Integration** — 20 simulated attempts with scripted behaviour (fast-and-accurate, slow-and-accurate, panicker, random-guesser); assert the analysis correctly characterises each.

**Answer-key audit [do this manually, it matters]** — a team member solves 200 randomly generated instances by hand across all templates. Any mismatch is a P0.

**Accessibility** — full screen-reader run through a DI section; keyboard-only completion of a full section.

**Manual QA** (15 min): take a full 90-minute pattern in fast-forward (shortened durations in a test config) → verify lock-in, one-way nav, negative marking, auto-submit, analysis correctness, and the counterfactual sentence.

---

## 13. Metrics & acceptance gates

| ID | Metric | Target |
|---|---|---|
| AC-10.1 **[GATE]** | Generated instances with verified-correct answers | 100% (200-instance verification per template) |
| AC-10.2 **[GATE]** | Timer drift over 60 min | < 200 ms |
| AC-10.3 **[GATE]** | Answers never lost on disconnect | 100% recovery |
| AC-10.4 **[GATE]** | DI sections completable via screen reader | verified manually |
| AC-10.5 | Manual answer-key audit mismatches | 0 in 200 |
| AC-10.6 | Section completion rate | ≥ 70% |
| AC-10.7 | Students who change time-allocation behaviour after 2 attempts | ≥ 40% (measured as reduced max-time-per-question) |
| AC-10.8 | Reported wrong-key rate | < 0.5% of served questions |

**AC-10.7 is the real KPI.** Score improvement is nice; behaviour change is the product.

---

## 14. Build order

| Day | Task |
|---|---|
| 1 | Attempt/section/response tables, server timer, idempotent responses |
| 2 | Section runner UI: question view, timer, progress, one-way nav |
| 3 | Lock-in, auto-submit, disconnect/resume reconciliation |
| 4 | Template engine + ParamSpec + constraint solver |
| 5 | 30 quant templates + verification harness |
| 6 | Distractor rules + explanation rendering |
| 7 | 40 more quant + 20 logical templates |
| 8 | CSP puzzle generators (seating, blood relations) |
| 9 | DI dataset generators + SVG charts + data tables |
| 10 | Verbal (curated import + 40 templates) |
| 11 | Scoring, negative marking, cutoffs, pattern library |
| 12 | Time waterfall + skip judgement + counterfactual |
| 13 | Quadrant analysis + guess/skip EV coaching + Skill Graph writes |
| 14 | Percentiles, pre-generated pool job, answer-key audit, a11y pass |

---

## 15. Open decisions

1. **Disconnect policy — does the clock keep running?** Reality says yes. Fairness says a 4-minute campus-wifi drop shouldn't cost a section. **Proposal: clock runs, but any disconnect > 60 s flags the attempt `network_affected`, excludes it from Skill Graph writes and percentiles, and offers a free retake.** Needs a decision before the pilot.
2. **Do we show official-looking cutoffs?** They're crowd-sourced. Current design labels them clearly. Recommendation: keep the label prominent — a student who skips a drive because our cutoff was wrong is a serious harm.
3. **Adaptive aptitude sections?** Some real patterns (AMCAT) are adaptive. Proposal: implement in Phase 4 using M5's CAT, but keep the fixed-form default since most campus patterns are fixed.
4. **Who authors the 225 templates?** Realistically ~170 hours. Proposal: E3 builds the engine and 60 templates; recruit 2–3 junior students as paid/credited content authors with the verification harness as the quality gate. This is a good delegation and a good way to grow the team.
5. **Versant-style spoken section fairness** — needs the M12 accent-fairness gates before it can be scored at all. Ships as coaching-only in Phase 3, scored only after validation.
