/** M10 — Aptitude / OA Engine · shapes the backend returns. No answer key is ever in a question. */

export interface DataSet {
  title: string;
  unit: string;
  chart: "bar" | "pie";
  columns: string[];
  rows: (string | number)[][];
}

export interface Insight {
  time: { spent_ms: number; allowed_ms: number; on_wrong_ms: number; median_ms: number | null; unreached: number };
  time_sinks: number[];
  counterfactual: { recovered_ms: number; extra_questions: number; marks: number; expected_marks: number } | null;
  skip_calls: { index: number; call: "good_solve" | "should_skip" | "good_skip" | "bad_skip" }[];
  topics: {
    topic: string;
    right: number;
    answered: number;
    median_ms: number | null;
    quadrant: "fast_right" | "slow_right" | "fast_wrong" | "slow_wrong";
  }[];
  guessing: { blind_ev: number; one_ruled_out_ev: number; advice: string };
}

export interface Percentile {
  value: number;
  basis: "cohort" | "estimate";
  n: number;
  note: string;
}

export interface Question {
  index: number;
  id: string;
  stem: string;
  options: Record<string, string>;
  sample: boolean;
  /** The answer key for this question was drafted and has not been reviewed by a person yet. */
  draft: boolean;
  /** The figures the question is about, for data interpretation. */
  data: DataSet | null;
  /** "numeric": the student types the number; there are no options. */
  kind: "choice" | "numeric";
  unit: string;
}

export interface SectionView {
  attempt_id: string;
  section: number;
  name: string;
  status: "not_started" | "running" | "submitted";
  total: number;
  duration_s: number;
  calculator_allowed: boolean;
  rough_sheet_prompt: boolean;
  /** Questions passed over without an answer. */
  skipped: number;
  marking: { correct: number; wrong: number };
  navigation: string;
  answered: number;
  next_question: Question | null;
  questions?: Question[];
  saved?: Record<string, { chosen: string | null; marked: boolean; revision: string }>;
  ends_at: string | null;
  remaining_ms: number | null;
  shortened_from: number | null;
  uses_sample_items: boolean;
  has_unreviewed: boolean;
  notice: string | null;
  submitted_by?: "student" | "timer" | "abandoned" | null;
}

export interface AttemptState {
  writer_required?: boolean;
  attempt_id: string;
  pattern_id: string;
  pattern: string;
  status: "open" | "done" | "abandoned";
  sections: SectionView[];
}

export interface Pattern {
  id: string;
  name: string;
  /** verbal | quant | logical | di | sample */
  area: string;
  /** false for an area with no questions at all yet: shown, always locked. */
  built: boolean;
  locked: boolean;
  locked_reason: string | null;
  /** Questions ready, and how many a full section needs. */
  ready: number;
  needed: number;
  /** Some of its answer keys are drafts a person has not reviewed yet. */
  draft_keys: boolean;
  source_note: string;
  navigation: string;
  sections: {
    name: string;
    question_count: number;
    duration_s: number;
    marks_correct: number;
    marks_wrong: number;
    cutoff_pct: number | null;
    cutoff_source: string | null;
    navigation: string;
  }[];
}

export interface RecentAttempt {
  attempt_id: string;
  pattern: string;
  status: string;
  created_at: string;
}

export interface ReviewQuestion {
  index: number;
  id: string;
  stem: string | null;
  options: Record<string, string>;
  chosen: string | null;
  answered: boolean;
  correct_key: string | null;
  under_review: boolean;
  correct: boolean | null;
  time_spent_ms: number | null;
  sample: boolean;
  draft: boolean;
  topic: string | null;
  data: DataSet | null;
  /** How the right answer is reached, for questions made in code. */
  explanation: string | null;
  /** The slip that leads to the option the student chose. */
  mistake: string | null;
  kind: "choice" | "numeric";
}

export interface SectionAnalysis {
  section: number;
  name: string;
  submitted_by: string | null;
  shortened_from: number | null;
  score: {
    marks: number;
    max_marks: number;
    correct: number;
    wrong: number;
    skipped: number;
    percent: number | null;
    recorded: boolean;
    not_recorded_reason: string | null;
    notes: string[];
    cleared_cutoff: boolean | null;
  };
  median_time_ms: number | null;
  insight: Insight;
  percentile: Percentile | null;
  questions: ReviewQuestion[];
  skill_graph: { written: boolean; eligible: boolean; reasons: string[]; note: string };
  drills: { id: string; name: string }[];
  previous: { percent: number; longest_ms: number | null } | null;
  changes: { answers: number; right_to_wrong: number; wrong_to_right: number };
}

export interface CodingRound {
  ends_at: string;
  remaining_ms: number;
  needed: number;
  solved: number;
  problems: {
    number: number;
    score: number | null;
    solved: boolean;
    prompt: { title: string; statement: string; starter_code: string; examples: { args: unknown; expected: unknown }[] };
  }[];
}

export interface Analysis {
  coding_available: boolean;
  coding: CodingRound | null;
  attempt_id: string;
  pattern: string;
  status: string;
  sections: SectionAnalysis[];
  uses_sample_items: boolean;
  notice: string | null;
  source_note: string;
}
