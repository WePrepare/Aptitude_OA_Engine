/**
 * /oa — the Aptitude page. Aptitude is one section with several areas; each shows here, and an area stays locked until
 * it has enough reviewed questions to run a full section. The rules are stated before the clock starts, not after.
 */

import { Link, useNavigate } from "react-router-dom";

import { Button, Card, ErrorNote, PageHeader, Spinner, candidateIdOf, detailOf, useSession } from "@ai/core";

import { useCreateAttempt, usePatterns, useRecent } from "../api";
import type { Pattern } from "../types";

const minutes = (s: number) => `${Math.round(s / 60)} minute${Math.round(s / 60) === 1 ? "" : "s"}`;

const NAVIGATION: Record<string, string> = {
  one_way: "answers lock in order", free: "revisit any question", mark_review: "revisit and flag for review",
};

/** A section's own terms, one line each: how many, how long, how it is marked and moved through. */
function Rules({ p }: { p: Pattern }) {
  return (
    <ul className="space-y-1 text-sm text-ink">
      {p.sections.map((s) => (
        <li key={s.name}>
          {p.sections.length > 1 && <strong>{s.name}: </strong>}
          {s.question_count} questions in {minutes(s.duration_s)} · one mark for each right answer
          {s.marks_wrong < 0 ? `, ${Math.abs(s.marks_wrong)} off for each wrong one` : ", nothing off for a wrong one or a blank"}
          {p.sections.length > 1 && ` · ${NAVIGATION[s.navigation] ?? s.navigation}`}
          {s.cutoff_pct != null && ` · target ${s.cutoff_pct}% (${s.cutoff_source})`}
        </li>
      ))}
    </ul>
  );
}

/** What holds for every section, said once before any clock starts (2026-12-10: it was
 *  repeated inside every card, with the marking said twice in each). */
function HowItWorks() {
  return (
    <section aria-label="How every section works" className="rounded-xl border border-line bg-surface px-5 py-4">
      <h2 className="text-sm font-semibold text-ink">How every section works</h2>
      <ul className="mt-2 grid gap-x-6 gap-y-1.5 text-sm text-ink-soft sm:grid-cols-3">
        <li>In a single section, answers lock in order. A test with several sections says how each one moves.</li>
        <li>The timer runs on our server. If you refresh or lose your connection, the clock keeps going.</li>
        <li>You can leave at any time and still see how you did, with the answers.</li>
      </ul>
    </section>
  );
}

/** A locked area says so and says why: a closed door with a reason, not a missing page. A row in the
 *  sections list (round 3), like every other section. */
function LockedRow({ p }: { p: Pattern }) {
  return (
    <li className="flex flex-wrap items-start gap-x-6 gap-y-3 px-5 py-5">
      <div className="min-w-0 flex-1 basis-80">
        <h3 className="font-medium text-ink">
          {p.name} <span className="ml-1 text-xs font-normal text-ink-faint">{p.built ? "Locked" : "Coming later"}</span>
        </h3>
        <p className="mt-1 text-sm text-ink-soft">{p.source_note}</p>
        <p className="mt-1 text-sm text-ink">{p.locked_reason}</p>
        {p.built && p.needed > 0 && (
          <div
            className="mt-3 h-1.5 w-full max-w-xs overflow-hidden rounded-full bg-surface-sunken"
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={p.needed}
            aria-valuenow={Math.min(p.ready, p.needed)}
            aria-label="Reviewed questions ready"
          >
            <div className="h-full bg-brand" style={{ width: `${Math.min(100, (100 * p.ready) / p.needed)}%` }} />
          </div>
        )}
      </div>
    </li>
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

  const begin = (patternId: string, sections?: number[]) =>
    create.mutate({ candidate_id: cid, pattern_id: patternId, sections }, { onSuccess: (a) => go(`/oa/attempt/${a.attempt_id}`) });

  const areas = (patterns.data ?? []).filter((p) => p.area !== "sample");
  const sample = (patterns.data ?? []).find((p) => p.area === "sample");

  // The last time each area was tried, from the attempts list (it names the pattern).
  const lastTried = new Map<string, { id: string; open: boolean; at: string }>();
  for (const a of recent.data ?? []) {
    if (!lastTried.has(a.pattern)) lastTried.set(a.pattern, { id: a.attempt_id, open: a.status === "open", at: a.created_at });
  }

  const startable = (p: Pattern, label: string) => (
    <li key={p.id} className="flex flex-wrap items-start gap-x-6 gap-y-3 px-5 py-5">
      <div className="min-w-0 flex-1 basis-80">
        <h3 className="font-medium text-ink">{p.name}</h3>
        <div className="mt-1 text-ink-soft">
          <Rules p={p} />
        </div>
        {/* The marking is said by the line above, from the section's own numbers; the note's copy of it is dropped. */}
        <p className="mt-1 text-sm text-ink-soft">{p.source_note.replace(/\s*One mark for each right answer[^.]*\./i, "").trim()}</p>
        {p.draft_keys && (
          <p className="mt-2 text-xs leading-relaxed text-ink-faint">
            Some answer keys are drafts a person hasn't reviewed yet. Those questions are tagged, and this section's results
            aren't added to your skill profile.
          </p>
        )}
        {p.sections.length > 1 && (
          <p className="mt-2 flex flex-wrap gap-x-3 text-sm text-ink-soft">
            Practise one section:
            {p.sections.map((s, i) => (
              <button key={s.name} type="button" disabled={create.isPending} onClick={() => begin(p.id, [i])}
                className="font-medium text-brand underline-offset-4 hover:underline">
                {s.name}
              </button>
            ))}
          </p>
        )}
        {lastTried.has(p.name) && (
          <p className="mt-2 text-xs text-ink-faint">
            Last tried {new Date(lastTried.get(p.name)!.at).toLocaleDateString(undefined, { day: "numeric", month: "short" })} ·{" "}
            <Link
              to={lastTried.get(p.name)!.open ? `/oa/attempt/${lastTried.get(p.name)!.id}` : `/oa/attempt/${lastTried.get(p.name)!.id}/result`}
              className="font-medium text-brand hover:underline"
            >
              {lastTried.get(p.name)!.open ? "continue it" : "see how you did"}
            </Link>
          </p>
        )}
      </div>
      <Button variant="secondary" onClick={() => begin(p.id)} disabled={create.isPending}>
        {create.isPending ? "Starting" : label}
      </Button>
    </li>
  );

  return (
    <div className="mx-auto w-full max-w-4xl px-6 py-6">
      <PageHeader
        eyebrow="Aptitude"
        title="Practise for the first-round test"
        subtitle="Timed sections like the online assessment in a campus drive. You see the answers after a section ends."
      />

      <div className="mt-6 space-y-6">
        <HowItWorks />
        {patterns.isLoading && <Spinner label="Loading" />}
        {patterns.isError && <ErrorNote message="The aptitude sections could not be loaded." onRetry={() => patterns.refetch()} />}

        {create.isError && (
          <p role="alert" className="text-sm text-contested">{detailOf(create.error, "Something went wrong. Please try again.")}</p>
        )}
        {areas.length > 0 && (
          <section aria-label="Practice sections">
            <h2 className="text-sm font-semibold text-ink">Practice sections</h2>
            <ul className="mt-3 divide-y divide-line overflow-hidden rounded-xl border border-line bg-surface">
              {areas.map((p) => (p.locked ? <LockedRow key={p.id} p={p} /> : startable(p, p.sections.length > 1 ? "Start full test" : "Start")))}
            </ul>
          </section>
        )}

        {sample && (
          <section aria-label="Sample questions">
            <h2 className="text-sm font-semibold text-ink">Just to try the flow</h2>
            <ul className="mt-3 overflow-hidden rounded-xl border border-line bg-surface">
              {sample.locked ? <LockedRow p={sample} /> : startable(sample, "Try it")}
            </ul>
          </section>
        )}

        <p className="text-sm text-ink-soft">
          Spoken English: <Link to="/oa/spoken" className="font-medium text-brand underline-offset-4 hover:underline">
            six speaking exercises
          </Link>, recorded in this tab and not scored.
        </p>

        <Card title="Your recent attempts">
          {recent.isLoading ? (
            <Spinner label="Loading" />
          ) : !recent.data?.length ? (
            <p className="text-sm text-ink-soft">Nothing yet. Each section you take is listed here, with its answers.</p>
          ) : (
            <ul className="divide-y divide-line">
              {recent.data.map((a) => (
                <li key={a.attempt_id} className="flex items-center justify-between py-2">
                  <span className="text-ink">
                    {a.pattern} · {new Date(a.created_at).toLocaleString()}
                  </span>
                  <Link
                    to={a.status === "open" ? `/oa/attempt/${a.attempt_id}` : `/oa/attempt/${a.attempt_id}/result`}
                    className="font-medium text-brand underline-offset-4 hover:underline"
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
