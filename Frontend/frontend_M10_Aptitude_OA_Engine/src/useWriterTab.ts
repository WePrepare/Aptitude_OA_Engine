import { useEffect, useState } from "react";

/** Duplicating a tab can copy sessionStorage, including its server-issued write capability. */
export function useWriterTab(aid: string, allowed: boolean) {
  const [held, setHeld] = useState<string | null>(null);
  useEffect(() => {
    if (!allowed) return;
    if (!navigator.locks) { setHeld(aid); return () => setHeld(null); }
    const controller = new AbortController();
    let release: (() => void) | undefined;
    void navigator.locks.request(`oa-writer:${aid}`, { signal: controller.signal }, async () => {
      if (controller.signal.aborted) return;
      setHeld(aid);
      await new Promise<void>(resolve => { release = resolve; });
    }).catch(() => { /* An unmounted runner cancelled its request. */ });
    return () => { controller.abort(); release?.(); setHeld(null); };
  }, [aid, allowed]);
  return allowed && held === aid;
}
