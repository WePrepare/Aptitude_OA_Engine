/**
 * /oa/attempt/:attemptId — the section itself. The server owns the clock and the order; this screen shows a countdown
 * from the end time the server gave, asks for one question at a time, and locks each answer in.
 */

import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";

import { Button, Card, ConfirmPopover, ErrorNote, Spinner, detailOf } from "@ai/core";

import { m10Keys, useAbandon, useAnswer, useAttemptState, useStartSection, useSubmitSection } from "../api";
import { keysHint, unlessSame } from "../labels";
import { formatClock, useCountdown } from "../countdown";
import { DataBlock } from "./DataBlock";

export function OaRunner() {
  const { attemptId = "" } = useParams();
  const go = useNavigate();
  const qc = useQueryClient();
  const state = useAttemptState(attemptId);
  const start = useStartSection(attemptId);
  const answer = useAnswer(attemptId);
  const submit = useSubmitSection(attemptId);
  const abandon = useAbandon(attemptId);
  const [picked, setPicked] = useState<string | null>(null);

  const section = state.data?.sections[0];
  const left = useCountdown(section?.status === "running" ? section.remaining_ms : null, state.dataUpdatedAt);
  const qid = section?.next_question?.id;

  // A new question starts with nothing chosen.
  useEffect(() => setPicked(null), [qid]);

  // The server submits at the end; when our clock reaches zero, ask it where things stand, then go to the result.
  useEffect(() => {
    if (left === 0) void qc.invalidateQueries({ queryKey: m10Keys.state(attemptId) });
  }, [left, qc, attemptId]);

  // Resync with the server every 15 seconds while the section runs (plan 6.4).
  useEffect(() => {
    if (section?.status !== "running") return;
    const id = window.setInterval(() => void qc.invalidateQueries({ queryKey: m10Keys.state(attemptId) }), 15_000);
    return () => window.clearInterval(id);
  }, [section?.status, qc, attemptId]);

  useEffect(() => {
    if (section?.status === "submitted") go(`/oa/attempt/${attemptId}/result`, { replace: true });
  }, [section?.status, go, attemptId]);

  // A70 (24 Dec audit): a timed section by keyboard. A-D or 1-4 choose, Enter locks it in. Re-bound each render
  // so it sees the current question; never while the student types somewhere.
  useEffect(() => {
    const question = section?.status === "running" ? section.next_question : null;
    if (!question) return undefined;
    const letters = Object.keys(question.options);
    const onKey = (event: KeyboardEvent) => {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const target = event.target as HTMLElement | null;
      if (target && (target.tagName === "TEXTAREA" || (target.tagName === "INPUT" && (target as HTMLInputElement).type !== "radio") || target.isContentEditable)) return;
      if (document.querySelector("[role=dialog]")) return;
      const key = event.key.toUpperCase();
      const byLetter = letters.find((l) => l.toUpperCase() === key);
      const byNumber = /^[1-9]$/.test(key) ? letters[Number(key) - 1] : undefined;
      if (byLetter || byNumber) {
        event.preventDefault();
        setPicked((byLetter ?? byNumber)!);
      } else if (event.key === "Enter" && picked !== null && target?.tagName !== "BUTTON") {
        event.preventDefault();
        if (!answer.isPending && !submit.isPending && !abandon.isPending) {
          answer.mutate({ section: 0, item_id: question.id, chosen: picked });
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (state.isLoading) return <div className="p-8"><Spinner label="Loading" /></div>;
  if (state.isError || !section) {
    return (
      <div className="mx-auto max-w-3xl p-8">
        <ErrorNote message="This attempt could not be found." detail={state.error ? detailOf(state.error, "Something went wrong. Please try again.") : undefined} />
      </div>
    );
  }

  const busy = answer.isPending || submit.isPending || abandon.isPending;
  const error = answer.error ?? submit.error ?? start.error ?? abandon.error;

  if (section.status === "not_started") {
    return (
      <div className="mx-auto w-full max-w-3xl px-6 py-8">
        <Card title={section.name} eyebrow={unlessSame(state.data?.pattern, section.name)}>
          <p className="text-ink">
            {section.total} questions in {Math.round(section.duration_s / 60)} minutes. The clock starts when you press the button.
          </p>
          <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-ink-soft">
            <li>One question at a time, in order. A locked answer cannot be changed and you cannot go back.</li>
            <li>You may leave a question blank; that costs nothing.</li>
            <li>When time runs out, the section is submitted for you.</li>
          </ul>
          <div className="mt-4 flex gap-3">
            <Button onClick={() => start.mutate(0)} disabled={start.isPending}>{start.isPending ? "Starting" : "Start the clock"}</Button>
            <Button variant="ghost" onClick={() => go("/oa")}>Not now</Button>
          </div>
          {error && <p role="alert" className="mt-3 text-sm text-red-700">{detailOf(error, "Something went wrong. Please try again.")}</p>}
        </Card>
      </div>
    );
  }

  const q = section.next_question;
  const number = section.answered + 1;
  const low = left !== null && left <= 60_000;

  return (
    <div className="mx-auto w-full max-w-3xl px-6 py-6">
      <div className="mb-4 flex items-center justify-between">
        <p className="text-sm text-ink-soft">
          {section.name} · Question {Math.min(number, section.total)} of {section.total}
        </p>
        <p
          className={`font-mono text-xl ${low ? "text-red-700" : "text-ink"}`}
          role="timer"
          aria-label={left === null ? "Time left" : `Time left ${formatClock(left)}`}
        >
          {left === null ? "" : formatClock(left)}
        </p>
      </div>

      {section.notice && <p className="mb-4 rounded border border-line bg-surface-2 p-3 text-sm text-ink-soft">{section.notice}</p>}
      {section.shortened_from && (
        <p className="mb-4 text-sm text-ink-soft">
          This section has {section.total} questions, not the usual {section.shortened_from}, because that is all the reviewed
          questions there are for now.
        </p>
      )}

      {q ? (
        <Card>
          {q.data && <DataBlock data={q.data} />}
          <fieldset>
            <legend className="mb-4 text-lg text-ink">
              {q.stem}
              {q.draft && <span className="ml-2 rounded border border-line px-1 text-xs text-ink-soft">answer key not reviewed yet</span>}
            </legend>
            <div className="space-y-2">
              {Object.entries(q.options).map(([letter, text]) => (
                <label
                  key={letter}
                  className={`flex cursor-pointer items-start gap-3 rounded border p-3 ${picked === letter ? "border-brand bg-surface-2" : "border-line"}`}
                >
                  <input
                    type="radio"
                    name={`q-${q.id}`}
                    value={letter}
                    checked={picked === letter}
                    onChange={() => setPicked(letter)}
                    className="mt-1"
                  />
                  <span className="text-ink">
                    <strong className="mr-2">{letter}.</strong>
                    {text}
                  </span>
                </label>
              ))}
            </div>
          </fieldset>
          <div className="mt-5 flex flex-wrap gap-3">
            <Button
              disabled={busy || picked === null}
              onClick={() => answer.mutate({ section: 0, item_id: q.id, chosen: picked })}
            >
              Lock in answer
            </Button>
            <Button variant="secondary" disabled={busy} onClick={() => answer.mutate({ section: 0, item_id: q.id, chosen: null })}>
              Leave blank
            </Button>
          </div>
          <p className="mt-3 text-xs text-ink-soft">Keys: {keysHint(Object.keys(q.options))} to choose, Enter to lock it in.</p>
          {error && <p role="alert" className="mt-3 text-sm text-red-700">{detailOf(error, "Something went wrong. Please try again.")}</p>}
        </Card>
      ) : (
        <Card title="That was the last question">
          <p className="text-ink">Submit the section to see your score and the answers.</p>
        </Card>
      )}

      <div className="mt-6 flex flex-wrap gap-3">
        {/* One confirm pattern (24 Dec audit, A58), not the browser's window.confirm. With questions left, finishing
            asks first: one press used to end the test with the rest blank (25 Dec live run). */}
        {q ? (
          <ConfirmPopover
            title="Finish the section now?"
            consequence="The questions you haven't answered count as blank, and you can't come back to them."
            confirmLabel="Finish"
            cancelLabel="Keep going"
            align="left"
            destructive={false}
            onConfirm={() => submit.mutate(0)}
          >
            {(trigger) => (
              <Button {...trigger} variant="secondary" disabled={busy}>
                Finish section now
              </Button>
            )}
          </ConfirmPopover>
        ) : (
          <Button variant="secondary" disabled={busy} onClick={() => submit.mutate(0)}>
            Finish section now
          </Button>
        )}
        <ConfirmPopover
          title="Leave this section?"
          consequence="You'll still see how you did on what you answered."
          confirmLabel="Leave"
          cancelLabel="Stay"
          align="left"
          destructive={false}
          onConfirm={() => abandon.mutate()}
        >
          {(trigger) => (
            <button
              {...trigger}
              type="button"
              disabled={busy}
              className="inline-flex h-10 items-center rounded-lg px-4 text-sm font-medium text-ink-soft hover:bg-surface-sunken hover:text-ink disabled:opacity-50"
            >
              Leave
            </button>
          )}
        </ConfirmPopover>
      </div>
    </div>
  );
}
