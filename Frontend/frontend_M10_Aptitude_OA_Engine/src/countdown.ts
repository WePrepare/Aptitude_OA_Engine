/**
 * The countdown, from an absolute end time (plan 6.4). A timer that counts its own ticks drifts badly in a throttled
 * background tab; this one reads the clock each time and subtracts, so it is right however late a tick arrives.
 *
 * The browser's clock may be off from the server's, so the offset between them is measured once, from the remaining time
 * the server reported at the moment it answered, and every later reading applies it. The server still decides when time is
 * up: this only decides what to display.
 */
import { useEffect, useState } from "react";

/** Milliseconds left, given the server's `remaining_ms` as of `receivedAt` (a browser timestamp) and the browser's `now`. */
export function remainingFrom(remainingAtReceiptMs: number, receivedAt: number, now: number): number {
  return Math.max(remainingAtReceiptMs - (now - receivedAt), 0);
}

export function formatClock(ms: number): string {
  const total = Math.ceil(ms / 1000);
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

/** Re-reads the clock every 100 ms and says how long is left. `anchor` changes when the server reports a new figure. */
export function useCountdown(remainingMs: number | null, anchor: unknown): number | null {
  const [receivedAt, setReceivedAt] = useState(() => Date.now());
  const [, tick] = useState(0);
  useEffect(() => setReceivedAt(Date.now()), [anchor, remainingMs]);
  useEffect(() => {
    if (remainingMs === null) return;
    const id = window.setInterval(() => tick((n) => n + 1), 100);
    return () => window.clearInterval(id);
  }, [remainingMs]);
  return remainingMs === null ? null : remainingFrom(remainingMs, receivedAt, Date.now());
}
