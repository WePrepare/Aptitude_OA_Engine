/** /oa — pick a practice section and start. The rules are stated before the clock starts, not after. */

import { Link, useNavigate } from "react-router-dom";

import { Button, Card, EmptyState, ErrorNote, PageHeader, Spinner, candidateIdOf, detailOf, useSession } from "@ai/core";

import { useCreateAttempt, usePatterns, useRecent } from "../api";

const minutes = (s: number) => `${Math.round(s / 60)} minute${Math.round(s / 60) === 1 ? "" : "s"}`;

export function OaHome() {
  const session = useSession();
  const cid = candidateIdOf(session);
  const patterns = usePatterns();
  const recent = useRecent(cid);
  const create = useCreateAttempt();
  const go = useNavigate();

  if (!cid) return <p className="p-8 text-ink-soft">Aptitude practice is for students. Sign in as a student to start.</p>;

  const begin = (patternId: string) =>
    create.mutate({ candidate_id: cid, pattern_id: patternId }, { onSuccess: (a) => go(`/oa/attempt/${a.attempt_id}`) });

  return (
    <div className="mx-auto w-full max-w-4xl px-6 py-6">
      <PageHeader
        eyebrow="Aptitude practice"
        title="Practise a timed section"
        subtitle="Short timed sections like the first round of a campus test. You see the answers after the section ends."
      />

      <div className="mt-6 space-y-6">
        {patterns.isLoading && <Spinner label="Loading" />}
        {patterns.isError && <ErrorNote message="The practice sections could not be loaded." onRetry={() => patterns.refetch()} />}
        {patterns.data?.map((p) => (
          <Card key={p.id} title={p.name} eyebrow="Practice section">
            <ul className="space-y-1 text-ink">
              {p.sections.map((s) => (
                <li key={s.name}>
                  <strong>{s.name}</strong>: {s.question_count} questions in {minutes(s.duration_s)}. One mark for each right
                  answer
                  {s.marks_wrong < 0 ? `, ${Math.abs(s.marks_wrong)} off for each wrong one` : ", nothing taken off for a wrong one or a blank"}.
                </li>
              ))}
            </ul>
            <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-ink-soft">
              <li>Questions come one at a time, in order. Once you lock an answer in you cannot change it or go back.</li>
              <li>The timer runs on our server. If you refresh or lose your connection, the clock keeps going.</li>
              <li>You can leave at any time and still see how you did.</li>
            </ul>
            <p className="mt-3 text-sm text-ink-soft">{p.source_note}</p>
            <div className="mt-4">
              <Button onClick={() => begin(p.id)} disabled={create.isPending}>
                {create.isPending ? "Starting" : "Start this section"}
              </Button>
            </div>
            {create.isError && <p role="alert" className="mt-3 text-sm text-red-700">{detailOf(create.error, "Something went wrong. Please try again.")}</p>}
          </Card>
        ))}

        <Card title="Your recent attempts">
          {recent.isLoading ? (
            <Spinner label="Loading" />
          ) : !recent.data?.length ? (
            <EmptyState title="Nothing yet">Your attempts will be listed here.</EmptyState>
          ) : (
            <ul className="divide-y divide-line">
              {recent.data.map((a) => (
                <li key={a.attempt_id} className="flex items-center justify-between py-2">
                  <span className="text-ink">
                    {a.pattern} · {new Date(a.created_at).toLocaleString()}
                  </span>
                  <Link
                    to={a.status === "open" ? `/oa/attempt/${a.attempt_id}` : `/oa/attempt/${a.attempt_id}/result`}
                    className="text-brand underline"
                  >
                    {a.status === "open" ? "Continue" : "See how you did"}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
