/** /oa/attempt/:attemptId/result — the score and the answers, shown only once the section has ended. */

import { Fragment } from "react";
import { Link, useParams } from "react-router-dom";

import { Card, ErrorNote, PageHeader, Spinner, detailOf } from "@ai/core";

import { useAnalysis } from "../api";
import { unlessSame } from "../labels";
import type { ReviewQuestion } from "../types";
import { DataBlock } from "./DataBlock";
import { InsightPanel } from "./InsightPanel";

const seconds = (ms: number | null) => (ms === null ? "—" : `${Math.round(ms / 1000)} s`);

function verdict(q: ReviewQuestion): string {
  if (q.under_review) return "This question is under review, so it is not counted.";
  if (!q.answered) return "Not reached.";
  if (q.chosen === null) return "Left blank.";
  return q.correct ? "Right." : "Not right.";
}

export function OaResult() {
  const { attemptId } = useParams();
  const analysis = useAnalysis(attemptId);

  if (analysis.isLoading) return <div className="p-8"><Spinner label="Loading" /></div>;
  if (analysis.isError || !analysis.data) {
    return (
      <div className="mx-auto max-w-3xl p-8">
        <ErrorNote message="The results are not available yet." detail={analysis.error ? detailOf(analysis.error, "Something went wrong. Please try again.") : undefined} />
        <Link to="/oa" className="mt-4 inline-block text-brand underline">Back to practice</Link>
      </div>
    );
  }
  const a = analysis.data;

  return (
    <div className="mx-auto w-full max-w-4xl px-6 py-6">
      <PageHeader
        eyebrow={a.sections.length === 1 ? unlessSame(a.pattern, a.sections[0]!.name) : a.pattern}
        title="How you did"
        subtitle="Your score, and every question with the right answer."
      />

      <div className="mt-6 space-y-6">
        {a.notice && <p className="rounded border border-line bg-surface-2 p-3 text-sm text-ink-soft">{a.notice}</p>}

        {a.sections.map((s) => (
          <div key={s.section} className="space-y-4">
            <Card title={s.name} eyebrow={s.submitted_by === "timer" ? "Time ran out" : s.submitted_by === "abandoned" ? "You left" : "Finished"}>
              {s.score.recorded ? (
                <>
                  <p className="text-3xl text-ink">
                    {s.score.marks} <span className="text-lg text-ink-soft">out of {s.score.max_marks}</span>
                  </p>
                  <p className="mt-2 text-ink">
                    {s.score.correct} right · {s.score.wrong} not right · {s.score.skipped} blank or not reached
                    {s.median_time_ms !== null && ` · about ${seconds(s.median_time_ms)} a question`}
                  </p>
                </>
              ) : (
                <p className="text-ink">{s.score.not_recorded_reason}</p>
              )}
              {s.score.notes.map((n) => (
                <p key={n} className="mt-2 text-sm text-ink-soft">{n}</p>
              ))}
              {s.shortened_from && (
                <p className="mt-2 text-sm text-ink-soft">
                  This section had {s.questions.length} questions instead of {s.shortened_from}.
                </p>
              )}
              <p className="mt-3 text-sm text-ink-soft">{s.skill_graph.note}</p>
            </Card>

            <Card title="Where the marks went">
              <InsightPanel insight={s.insight} percentile={s.percentile} />
            </Card>

            <Card title="Every question">
              <ol className="space-y-5">
                {s.questions.map((q, n) => (
                  <Fragment key={q.id}>
                  {/* A set of questions shares its figures: show them once, above the first. */}
                  {q.data && JSON.stringify(q.data) !== JSON.stringify(s.questions[n - 1]?.data) && (
                    <li className="list-none"><DataBlock data={q.data} /></li>
                  )}
                  <li className="border-b border-line pb-4 last:border-0">
                    <p className="text-ink">
                      <strong>{q.index + 1}.</strong> {q.stem}
                      {q.sample && <span className="ml-2 rounded border border-line px-1 text-xs text-ink-soft">sample</span>}
                      {q.draft && <span className="ml-2 rounded border border-line px-1 text-xs text-ink-soft">answer key not reviewed yet</span>}
                    </p>
                    <ul className="mt-2 space-y-1 text-sm">
                      {Object.entries(q.options).map(([letter, text]) => {
                        const isRight = letter === q.correct_key;
                        const isMine = letter === q.chosen;
                        return (
                          <li key={letter} className={isRight ? "font-semibold text-ink" : "text-ink-soft"}>
                            {letter}. {text}
                            {isRight && " — right answer"}
                            {isMine && !isRight && " — your answer"}
                            {isMine && isRight && " — your answer"}
                          </li>
                        );
                      })}
                    </ul>
                    <p className="mt-1 text-xs text-ink-soft">
                      {verdict(q)} {q.time_spent_ms !== null && `Took ${seconds(q.time_spent_ms)}.`}
                    </p>
                    {q.mistake && <p className="mt-1 text-sm text-ink">{q.mistake.startsWith("a ") ? "Probably " : "A likely mistake: you "}{q.mistake}.</p>}
                    {q.explanation && <p className="mt-1 text-sm text-ink-soft">{q.explanation}</p>}
                  </li>
                  </Fragment>
                ))}
              </ol>
            </Card>
          </div>
        ))}

        <p className="text-sm text-ink-soft">{a.source_note}</p>
        <Link to="/oa" className="text-brand underline">Practise again</Link>
      </div>
    </div>
  );
}
