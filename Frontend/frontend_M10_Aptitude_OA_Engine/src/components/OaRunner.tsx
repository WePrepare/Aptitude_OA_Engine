/**
 * /oa/attempt/:attemptId — the section itself. The server owns the clock and the order; this screen shows a countdown
 * from the end time the server gave, asks for one question at a time, and locks each answer in.
 */

import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";

import { Button, Card, ErrorNote, Spinner, detailOf } from "@ai/core";

import { m10Keys, writerFor, recordDisconnect, useAbandon, useAttemptState, useStartSection, useSubmitSection } from "../api";
import { formatClock, useCountdown } from "../countdown";
import { useWriterTab } from "../useWriterTab";
import { useSavedAnswer } from "../useSavedAnswer";
import { Calculator } from "./Calculator";
import { Confirm } from "./Confirm";
import { DataBlock } from "./DataBlock";
import { QuestionKeys } from "./QuestionKeys";

export function OaRunner() {
  const { attemptId = "" } = useParams();
  const go = useNavigate();
  const qc = useQueryClient();
  const state = useAttemptState(attemptId);
  const start = useStartSection(attemptId);
  const writable = useWriterTab(attemptId, Boolean(state.data && (!state.data.writer_required || writerFor(attemptId))));
  const readOnly = !writable;
  const answer = useSavedAnswer(attemptId, Boolean(state.data && !readOnly));
  const [cursor, setCursor] = useState(0);
  const submit = useSubmitSection(attemptId);
  const abandon = useAbandon(attemptId);
  const [picked, setPicked] = useState<string | null>(null);
  const [asking, setAsking] = useState<"finish" | "leave" | null>(null);

  const section = state.data?.sections.find((s) => s.status !== "submitted");
  const left = useCountdown(section?.status === "running" ? section.remaining_ms : null, state.dataUpdatedAt);
  const questions = section?.questions;
  const q = questions ? questions[Math.min(cursor, questions.length - 1)] : section?.next_question;
  const saved = q && section?.saved?.[q.id];
  const draftKey = q && `oa-draft:${attemptId}:${q.id}`;
  useEffect(() => { setCursor(0); setAsking(null); }, [section?.section]);

  // A new question starts with nothing chosen.
  useEffect(() => {
    try {
      setPicked((draftKey && sessionStorage.getItem(draftKey)) ?? saved?.chosen ?? null);
    } catch { setPicked(saved?.chosen ?? null); }
  }, [draftKey, saved?.chosen]);

  // The server submits at the end; when our clock reaches zero, ask it where things stand, then go to the result.
  useEffect(() => {
    if (left === 0) void qc.invalidateQueries({ queryKey: m10Keys.state(attemptId) });
  }, [left, qc, attemptId]);

  useEffect(() => {
    if (!state.data || readOnly) return;
    const key = `oa-drop:${attemptId}`;
    function offline() {
      if (section?.status === "running" && !sessionStorage.getItem(key))
        sessionStorage.setItem(key, JSON.stringify({ section: section.section, began: new Date().toISOString() }));
    }
    async function online() {
      const entry = sessionStorage.getItem(key);
      if (!entry || !navigator.onLine) return;
      try {
        const drop = JSON.parse(entry);
        await recordDisconnect(attemptId, drop.section, drop.began);
        if (sessionStorage.getItem(key) === entry) sessionStorage.removeItem(key);
        await qc.invalidateQueries({ queryKey: m10Keys.analysis(attemptId) });
      } catch { /* Retry on the next state refresh or reconnection. */ }
    }
    if (navigator.onLine) void online(); else offline();
    window.addEventListener("offline", offline);
    window.addEventListener("online", online);
    return () => {
      window.removeEventListener("offline", offline);
      window.removeEventListener("online", online);
    };
  }, [attemptId, section?.section, section?.status, state.dataUpdatedAt, qc, readOnly]);

  // Resync with the server every 15 seconds while the section runs (plan 6.4).
  useEffect(() => {
    if (section?.status !== "running") return;
    const id = window.setInterval(() => void qc.invalidateQueries({ queryKey: m10Keys.state(attemptId) }), 15_000);
    return () => window.clearInterval(id);
  }, [section?.status, qc, attemptId]);

  useEffect(() => {
    if (state.data && state.data.status !== "open" && (!answer.busy || !writerFor(attemptId)) && !answer.error) go(`/oa/attempt/${attemptId}/result`, { replace: true });
  }, [state.data, go, attemptId, answer.busy, answer.error]);

  if (state.isLoading) return <div className="p-8"><Spinner label="Loading" /></div>;
  if (state.data && state.data.status !== "open") return answer.error
    ? <div role="alert">{detailOf(answer.error, "Answer could not be saved.")} <Button onClick={() => go(`/oa/attempt/${attemptId}/result`)}>View results</Button></div>
    : <Spinner label={answer.busy ? "Checking saved answer" : "Opening results"} />;
  if (!state.data || !section) {
    return (
      <div className="mx-auto max-w-3xl p-8">
        <ErrorNote message="This attempt could not be found." detail={state.error ? detailOf(state.error, "Something went wrong. Please try again.") : undefined} />
      </div>
    );
  }

  if (readOnly) return <Card title="Read-only tab"><p>Continue in the tab that started this assessment.</p></Card>;
  const busy = answer.busy || submit.isPending || abandon.isPending;
  const error = answer.error ?? submit.error ?? start.error ?? abandon.error;

  if (section.status === "not_started") {
    return (
      <div className="mx-auto w-full max-w-3xl px-6 py-8">
        <Card title={section.name} eyebrow={state.data?.pattern}>
          <p className="text-ink">
            {section.total} questions in {Math.round(section.duration_s / 60)} minutes. The clock starts when you press the button.
          </p>
          <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-ink-soft">
            <li>{section.navigation === "one_way" ? "Answers lock in order." : "You can revisit and edit answers until this section ends."}</li>
            <li>You may leave a question blank; that costs nothing.</li>
            <li>When time runs out, the section is submitted for you.</li>
            {section.rough_sheet_prompt && <li>Keep paper and a pen ready for rough work, as in the real test.</li>}
          </ul>
          <div className="mt-4 flex gap-3">
            <Button onClick={() => start.mutate(section.section)} disabled={start.isPending}>{start.isPending ? "Starting" : "Start the clock"}</Button>
            <Button variant="ghost" onClick={() => go("/oa")}>Not now</Button>
          </div>
          {error && <p role="alert" className="mt-3 text-sm text-red-700">{detailOf(error, "Something went wrong. Please try again.")}</p>}
        </Card>
      </div>
    );
  }

  const number = q ? q.index + 1 : section.total;
  const given = questions
    ? Object.values(section.saved ?? {}).filter((s) => s.chosen !== null).length
    : section.answered - section.skipped;
  const flagged = Object.values(section.saved ?? {}).filter((s) => s.marked).length;
  const typed = (text: string) => {
    const value = text.trim() === "" ? null : text.trim();
    setPicked(value);
    if (draftKey && !questions) {
      try { sessionStorage.setItem(draftKey, text); } catch { /* The text stays in memory. */ }
    }
  };
  const save = (chosen: string | null, marked = false) => {
    if (q) answer.save({ section: section.section, item_id: q.id, chosen, marked, revision: saved?.revision });
  };
  const remainingShare = left === null ? 1 : left / (section.duration_s * 1000);
  const warning = remainingShare <= 0.10 ? "Final tenth" : remainingShare <= 0.25 ? "Final quarter" : "";
  const minutesLeft = left === null ? 0 : Math.ceil(left / 60000);
  const announcement = [10, 5, 2, 1].includes(minutesLeft) ? `${minutesLeft} minute${minutesLeft === 1 ? "" : "s"} remaining` : "";

  return (
    <div className="mx-auto w-full max-w-3xl px-6 py-6">
      <div className="mb-4 flex items-center justify-between">
        <p className="text-sm text-ink-soft">
          {section.name} · Question {Math.min(number, section.total)} of {section.total}
        </p>
        <p
          className={`font-mono text-xl ${remainingShare <= 0.10 ? "text-red-700" : warning ? "text-amber-700" : "text-ink"}`}
          role="timer"
          aria-label={left === null ? "Time left" : `Time left ${formatClock(left)}`}
        >
          {warning} {left === null ? "" : formatClock(left)}
        </p>
      </div>

      <p className="sr-only" role="status">{announcement}</p>
      <p className="mb-2 text-sm text-ink-soft">Pace target: about {Math.round(section.duration_s / section.total)} seconds per question.</p>
      {section.calculator_allowed && <Calculator />}
      <div className="mb-2 flex flex-wrap items-center gap-3 text-sm text-ink-soft">
        {!questions && <span aria-hidden="true" className="tracking-widest">
          {"●".repeat(section.answered)}{"○".repeat(Math.max(section.total - section.answered, 0))}
        </span>}
        <span>
          {given} answered · {questions ? `${flagged} flagged · ${section.total - given} without an answer` : `${section.skipped} skipped`}
        </span>
      </div>
      <p className="mb-2 text-xs text-ink-faint">Keys: 1 to 4 choose, Enter {questions ? "goes to the next question" : "locks in"}, Space skips{section.navigation === "mark_review" ? " and flags" : ""}.</p>
      {section.notice && <p className="mb-4 rounded border border-line bg-surface-2 p-3 text-sm text-ink-soft">{section.notice}</p>}
      {section.shortened_from && (
        <p className="mb-4 text-sm text-ink-soft">
          This section has {section.total} questions, not the usual {section.shortened_from}, because that is all the reviewed
          questions there are for now.
        </p>
      )}

      {answer.busy && <p role="status">Saving your answer. If the connection drops, this tab will retry.</p>}
      {questions && <nav aria-label="Questions" className="mb-4 flex flex-wrap gap-2">
        {questions.map((item, index) => <button key={item.id} disabled={busy} onClick={() => setCursor(index)}
          aria-current={item.id === q?.id ? "step" : undefined}>
          {item.index + 1}{section.saved?.[item.id]?.marked ? " (flagged)" : section.saved?.[item.id]?.chosen ? " (answered)" : ""}
        </button>)}
      </nav>}
      {q ? (
        <>
        <QuestionKeys onKey={(key) => {
          if (busy) return;
          const next = () => setCursor((i) => Math.min(i + 1, (questions?.length ?? 1) - 1));
          if (typeof key === "number") {
            const letter = Object.keys(q.options)[key - 1];
            if (letter) document.querySelector<HTMLInputElement>(`input[name="q-${q.id}"][value="${letter}"]`)?.click();
          } else if (key === "Enter") {
            if (questions) next();
            else if (picked !== null) save(picked);
          } else if (!questions) {
            save(null);
          } else {
            // Skipping never throws away an answer already given.
            if (section.navigation === "mark_review") save(picked, true);
            next();
          }
        }} />
        <Card>
          {q.data && <DataBlock data={q.data} />}
          <fieldset>
            <legend className="mb-4 text-lg text-ink">
              {q.stem}
              {q.draft && <span className="ml-2 rounded border border-line px-1 text-xs text-ink-soft">answer key not reviewed yet</span>}
            </legend>
            {q.kind === "numeric" && (
              <label className="flex items-center gap-3 text-ink">
                Your answer
                <input
                  key={q.id}
                  inputMode="decimal"
                  autoComplete="off"
                  className="min-h-12 w-40 rounded border border-line px-3"
                  value={picked ?? ""}
                  disabled={busy}
                  onChange={(e) => typed(e.target.value)}
                  onBlur={() => { if (questions && picked !== (saved?.chosen ?? null)) save(picked, saved?.marked); }}
                  onKeyDown={(e) => { if (e.key === "Enter" && picked !== null) { e.preventDefault(); save(picked, saved?.marked); } }}
                />
                {q.unit && <span className="text-ink-soft">{q.unit}</span>}
              </label>
            )}
            <div className="space-y-2">
              {Object.entries(q.options).map(([letter, text]) => (
                <label
                  key={letter}
                  className={`flex min-h-12 cursor-pointer items-start gap-3 rounded border p-3 ${picked === letter ? "border-brand bg-surface-2" : "border-line"}`}
                >
                  <input
                    type="radio"
                    name={`q-${q.id}`}
                    value={letter}
                    checked={picked === letter}
                    disabled={busy}
                    onChange={() => {
                      setPicked(letter);
                      if (draftKey && !questions) {
                        try { sessionStorage.setItem(draftKey, letter); } catch { /* Selection stays in memory. */ }
                      }
                      if (questions) save(letter, saved?.marked);
                    }}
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
            {!questions && <Button
              disabled={busy || picked === null}
              onClick={() => save(picked)}
            >
              Lock in answer
            </Button>}
            {section.navigation === "mark_review" && <Button disabled={busy}
              onClick={() => save(picked, !saved?.marked)}>{saved?.marked ? "Remove flag" : "Flag for review"}</Button>}
            <Button variant="secondary" disabled={busy} onClick={() => { setPicked(null); save(null); }}>
              {questions ? "Clear answer" : "Mark & skip"}
            </Button>
          </div>
          {error && <p role="alert" className="mt-3 text-sm text-red-700">{detailOf(error, "Something went wrong. Please try again.")}</p>}
        </Card>
        </>
      ) : (
        <Card title="That was the last question">
          <p className="text-ink">Submit to finish this section.</p>
        </Card>
      )}

      <div className="mt-6 flex flex-wrap gap-3">
        <Button variant="secondary" disabled={busy} onClick={() => setAsking("finish")}>
          Finish section now
        </Button>
        <Button variant="ghost" disabled={busy} onClick={() => setAsking("leave")}>
          Leave
        </Button>
      </div>
      {asking === "finish" && (
        <Confirm title="Finish this section?" yes="Finish section"
          detail={`${section.total - given} of ${section.total} questions have no answer. You cannot come back to this section.`}
          onYes={() => { setAsking(null); submit.mutate(section.section); }} onNo={() => setAsking(null)} />
      )}
      {asking === "leave" && (
        <Confirm title="Leave the test?" yes="Leave" detail="You will still see how you did on what you answered."
          onYes={() => { setAsking(null); abandon.mutate(); }} onNo={() => setAsking(null)} />
      )}
    </div>
  );
}
