/** The time each question took (plan 2.3), as bars with the same facts in words. */
import type { ReviewQuestion } from "../types";

const clock = (ms: number) => `${Math.floor(ms / 60000)}:${String(Math.round((ms % 60000) / 1000) % 60).padStart(2, "0")}`;

function outcome(q: ReviewQuestion): string {
  if (q.under_review) return "under review";
  if (!q.answered) return "not reached";
  if (q.chosen === null) return "skipped";
  return q.correct ? "✓ right" : "✗ wrong";
}

export function TimeBars({ questions }: { questions: ReviewQuestion[] }) {
  const longest = Math.max(1, ...questions.map((q) => q.time_spent_ms ?? 0));
  return (
    <ul aria-label="Time taken by question" className="space-y-1 text-sm">
      {questions.map((q) => (
        <li key={q.id} className="flex items-center gap-2">
          <span className="w-10 shrink-0 text-ink-soft">Q{q.index + 1}</span>
          <span className="h-3 flex-1" aria-hidden="true">
            <span className={`block h-3 rounded ${q.correct ? "bg-brand" : "border border-ink bg-surface-sunken"}`}
              style={{ width: `${(100 * (q.time_spent_ms ?? 0)) / longest}%` }} />
          </span>
          <span className="w-12 shrink-0 text-right text-ink">{q.time_spent_ms === null ? "—" : clock(q.time_spent_ms)}</span>
          <span className="w-28 shrink-0 text-ink-soft">{outcome(q)}</span>
        </li>
      ))}
    </ul>
  );
}
