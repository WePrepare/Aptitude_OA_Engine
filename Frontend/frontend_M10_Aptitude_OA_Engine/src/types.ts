/** M10 — Aptitude / OA Engine · shapes the backend returns. No answer key is ever in a question. */

export interface Question {
  index: number;
  id: string;
  stem: string;
  options: Record<string, string>;
  sample: boolean;
  /** The answer key for this question was drafted and has not been reviewed by a person yet. */
  draft: boolean;
}

export interface SectionView {
  attempt_id: string;
  section: number;
  name: string;
  status: "not_started" | "running" | "submitted";
  total: number;
  duration_s: number;
  marking: { correct: number; wrong: number };
  navigation: string;
  answered: number;
  next_question: Question | null;
  ends_at: string | null;
  remaining_ms: number | null;
  shortened_from: number | null;
  uses_sample_items: boolean;
  has_unreviewed: boolean;
  notice: string | null;
  submitted_by?: "student" | "timer" | "abandoned" | null;
}

export interface AttemptState {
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
  /** Reviewed questions ready, and how many a full section needs. */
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
  questions: ReviewQuestion[];
  skill_graph: { written: boolean; eligible: boolean; reasons: string[]; note: string };
}

export interface Analysis {
  attempt_id: string;
  pattern: string;
  status: string;
  sections: SectionAnalysis[];
  uses_sample_items: boolean;
  notice: string | null;
  source_note: string;
}
