import { useCallback, useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { m10Keys, useAnswer, type Answer } from "./api";

/** Only one write is outstanding. Persist before sending, including explicit skips. */
export function useSavedAnswer(attemptId: string, authenticatedState: boolean) {
  const key = `oa-unsent:${attemptId}`;
  const [pending, setPending] = useState<Answer | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const queryClient = useQueryClient();
  const { mutateAsync } = useAnswer(attemptId);

  useEffect(() => {
    setError(null);
    try { setPending(JSON.parse(localStorage.getItem(key) ?? "null")); }
    catch { setPending(null); }
  }, [key]);

  const save = useCallback((value: Answer) => {
    try {
      localStorage.setItem(key, JSON.stringify(value));
      setError(null);
      setPending(value);
    } catch { setError(new Error("Browser storage is unavailable. Enable it to save answers.")); }
  }, [key]);

  useEffect(() => {
    if (!pending || !authenticatedState || localStorage.getItem(key) !== JSON.stringify(pending)) return;
    let cancelled = false;
    let delay = 1000;
    let timer = 0;
    async function send(value: Answer) {
      try {
        await mutateAsync(value);
      } catch (e) {
        if (cancelled) return;
        const status = (e as { status?: number })?.status;
        if (!status || status >= 500 || status === 429) {
          timer = window.setTimeout(() => void send(value), delay);
          delay = Math.min(15000, delay * 2);
          return;
        }
        setError(e instanceof Error ? e : new Error("Answer declined by the server."));
        void queryClient.invalidateQueries({ queryKey: m10Keys.state(attemptId) });
      }
      if (!cancelled) {
        if (localStorage.getItem(key) === JSON.stringify(value)) localStorage.removeItem(key);
        setPending(null);
      }
    }
    void send(pending);
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [key, pending, authenticatedState, mutateAsync, queryClient, attemptId]);

  return { save, error, busy: pending !== null };
}
