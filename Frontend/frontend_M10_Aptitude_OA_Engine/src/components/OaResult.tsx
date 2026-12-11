/** /oa/attempt/:attemptId/result — the score and the answers, shown only once the section has ended. */

import { Fragment, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { Button, Card, ErrorNote, PageHeader, Spinner, candidateIdOf, detailOf, useSession } from "@ai/core";

import { useAnalysis, useCreateAttempt, useReportKey, useSaveProfile } from "../api";
import type { ReviewQuestion } from "../types";
import { CodingSection } from "./CodingSection";
import { Confirm } from "./Confirm";
import { DataBlock } from "./DataBlock";
import { InsightPanel } from "./InsightPanel";
import { TimeBars } from "./TimeBars";

const seconds = (ms: number | null) => (ms === null ? "—" : `${Math.round(ms / 1000)} s`);

function verdict(q: ReviewQuestion): string {
  if (q.under_review) return "This question is under review, so it is not counted.";
  if (!q.answered) return "Not reached.";
  if (q.chosen === null) return "Left blank.";
  return q.correct ? "Right." : "Not right.";
}

export function OaResult() {
  const { attemptId } = useParams();
  const profile = useSaveProfile(attemptId ?? "");
  const report = useReportKey(attemptId ?? "");
  const analysis = useAnalysis(attemptId);
  const [reporting, setReporting] = useState<{ section: number; item_id: string } | null>(null);
  const create = useCreateAttempt();
  const cid = candidateIdOf(useSession());
  const go = useNavigate();
  const practise = (pattern_id: string) => cid && create.mutate(
    { candidate_id: cid, pattern_id }, { onSuccess: (a) => go(`/oa/attempt/${a.attempt_id}`) });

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
      <PageHeader eyebrow={a.pattern} title="How you did" subtitle="Your score, and every question with the right answer." />

      <div className="mt-6 space-y-6">
        {report.isError && <p role="alert">{detailOf(report.error, "Could not report this answer key.")}</p>}
        {a.coding_available && <CodingSection aid={a.attempt_id} round={a.coding} />}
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
              {s.score.cleared_cutoff != null && <p>{s.score.cleared_cutoff ? "Section target met." : "Below the section target."}</p>}
              {s.previous && s.score.percent !== null && (
                <p className="mt-2 text-ink">Last time {Math.round(s.previous.percent)}%, this time {Math.round(s.score.percent)}%.
                  {s.previous.longest_ms !== null && ` Your longest question then took ${seconds(s.previous.longest_ms)}, now ${seconds(Math.max(0, ...s.questions.map((q) => q.time_spent_ms ?? 0)))}.`}
                </p>
              )}
              {s.changes.answers > 0 && (
                <p className="mt-2 text-sm text-ink-soft">
                  You changed {s.changes.answers} answer{s.changes.answers === 1 ? "" : "s"}: {s.changes.wrong_to_right} to the
                  right one, {s.changes.right_to_wrong} away from it.
                </p>
              )}
              {s.score.notes.map((n) => (
                <p key={n} className="mt-2 text-sm text-ink-soft">{n}</p>
              ))}
              {s.shortened_from && (
                <p className="mt-2 text-sm text-ink-soft">
                  This section had {s.questions.length} questions instead of {s.shortened_from}.
                </p>
              )}
              <p className="mt-3 text-sm text-ink-soft">{profile.variables === s.section && profile.data ? profile.data.note : s.skill_graph.note}</p>
              {s.skill_graph.eligible && !s.skill_graph.written && <button disabled={profile.isPending} className="text-brand underline"
                onClick={() => profile.mutate(s.section)}>Save to skill profile</button>}
              {profile.variables === s.section && profile.isError && <p role="alert">{detailOf(profile.error, "Could not save this section.")}</p>}
            </Card>

            <Card title="Where the marks went">
              <InsightPanel insight={s.insight} percentile={s.percentile} />
              <div className="mt-4"><TimeBars questions={s.questions} /></div>
              <div className="mt-4 flex flex-wrap gap-3">
                {s.drills.map((d) => (
                  <Button key={d.id} variant="secondary" disabled={create.isPending} onClick={() => practise(d.id)}>{d.name} (12 min)</Button>
                ))}
                <Button variant="ghost" disabled={create.isPending} onClick={() => practise("skip_drill")}>Practise skip decisions (8 min)</Button>
              </div>
              {create.isError && <p role="alert">{detailOf(create.error, "Could not start that practice.")}</p>}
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
                    {q.kind === "numeric" && (
                      <p className="mt-2 text-sm text-ink">
                        Right answer: <strong>{q.correct_key ?? "under review"}</strong>
                        {q.chosen !== null && ` · your answer: ${q.chosen}`}
                      </p>
                    )}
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
                    {!q.under_review && q.correct_key && <button className="text-sm text-brand underline" disabled={report.isPending}
                      onClick={() => setReporting({ section: s.section, item_id: q.id })}>Report an incorrect key</button>}
                    {reporting?.item_id === q.id && (
                      <Confirm title="Report a wrong key?" yes="Report"
                        detail="This question and others made the same way are held for review, and affected scores are recalculated."
                        onYes={() => { report.mutate(reporting); setReporting(null); }} onNo={() => setReporting(null)} />
                    )}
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
