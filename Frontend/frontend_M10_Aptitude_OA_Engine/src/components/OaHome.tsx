/**
 * /oa — the Aptitude page. Aptitude is one section with several areas; each shows here, and an area stays locked until
 * it has enough reviewed questions to run a full section. The rules are stated before the clock starts, not after.
 */

import { Link, useNavigate } from "react-router-dom";

import { Button, Card, EmptyState, ErrorNote, PageHeader, Spinner, candidateIdOf, detailOf, useSession } from "@ai/core";

import { useCreateAttempt, usePatterns, useRecent } from "../api";
import type { Pattern } from "../types";

const minutes = (s: number) => `${Math.round(s / 60)} minute${Math.round(s / 60) === 1 ? "" : "s"}`;

function Rules({ p }: { p: Pattern }) {
  return (
    <>
      <ul className="space-y-1 text-ink">
        {p.sections.map((s) => (
          <li key={s.name}>
            <strong>{s.name}</strong>: {s.question_count} questions in {minutes(s.duration_s)}. One mark for each right answer
            {s.marks_wrong < 0 ? `, ${Math.abs(s.marks_wrong)} off for each wrong one` : ", nothing taken off for a wrong one or a blank"}.
          </li>
        ))}
      </ul>
      <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-ink-soft">
        <li>Questions come one at a time, in order. Once you lock an answer in you cannot change it or go back.</li>
        <li>The timer runs on our server. If you refresh or lose your connection, the clock keeps going.</li>
        <li>You can leave at any time and still see how you did.</li>
      </ul>
    </>
  );
}

/** A locked area says so and says why: a closed door with a reason, not a missing page. */
function LockedCard({ p }: { p: Pattern }) {
  return (
    <Card title={p.name} eyebrow={p.built ? "Locked" : "Coming later"}>
      <p className="text-ink-soft">{p.source_note}</p>
      <p className="mt-3 text-sm text-ink">{p.locked_reason}</p>
      {p.built && p.needed > 0 && (
        <div
          className="mt-3 h-2 w-full max-w-xs overflow-hidden rounded bg-surface-2"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={p.needed}
          aria-valuenow={Math.min(p.ready, p.needed)}
          aria-label="Reviewed questions ready"
        >
          <div className="h-full bg-brand" style={{ width: `${Math.min(100, (100 * p.ready) / p.needed)}%` }} />
        </div>
      )}
      <div className="mt-4">
        <Button disabled aria-disabled="true">Locked</Button>
      </div>
    </Card>
  );
}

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

  const areas = (patterns.data ?? []).filter((p) => p.area !== "sample");
  const sample = (patterns.data ?? []).find((p) => p.area === "sample");

  const startable = (p: Pattern, label: string, eyebrow: string) => (
    <Card key={p.id} title={p.name} eyebrow={eyebrow}>
      <Rules p={p} />
      <p className="mt-3 text-sm text-ink-soft">{p.source_note}</p>
      {p.draft_keys && (
        <p className="mt-2 text-sm text-ink-soft">
          Some answer keys here are drafts that a person has not reviewed yet. Those questions are tagged, and this section's
          results are not added to your skill profile.
        </p>
      )}
      <div className="mt-4">
        <Button onClick={() => begin(p.id)} disabled={create.isPending}>
          {create.isPending ? "Starting" : label}
        </Button>
      </div>
      {create.isError && (
        <p role="alert" className="mt-3 text-sm text-red-700">{detailOf(create.error, "Something went wrong. Please try again.")}</p>
      )}
    </Card>
  );

  return (
    <div className="mx-auto w-full max-w-4xl px-6 py-6">
      <PageHeader
        eyebrow="Aptitude"
        title="Practise for the first-round test"
        subtitle="Timed sections like the online assessment in a campus drive. You see the answers after a section ends."
      />

      <div className="mt-6 space-y-6">
        {patterns.isLoading && <Spinner label="Loading" />}
        {patterns.isError && <ErrorNote message="The aptitude sections could not be loaded." onRetry={() => patterns.refetch()} />}

        {areas.map((p) => (p.locked ? <LockedCard key={p.id} p={p} /> : startable(p, "Start this section", "Practice section")))}

        {sample && (
          <>
            <h2 className="pt-2 text-sm font-semibold uppercase tracking-wide text-ink-soft">Just to try the flow</h2>
            {sample.locked ? <LockedCard p={sample} /> : startable(sample, "Try it", "Sample questions")}
          </>
        )}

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
