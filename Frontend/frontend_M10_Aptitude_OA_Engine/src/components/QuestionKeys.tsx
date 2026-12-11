import { useEffect } from "react";

/** Plan section 8: 1-4 choose an option, Enter moves on, Space skips. Listens on the window, so it keeps working when
 *  the next question replaces the one that had focus. Buttons, links and other fields keep their own keys. */
export function QuestionKeys({ onKey }: { onKey: (key: "Enter" | " " | number) => void }) {
  useEffect(() => {
    function listen(e: KeyboardEvent) {
      if (e.altKey || e.ctrlKey || e.metaKey || e.repeat || e.defaultPrevented) return;
      const el = e.target as HTMLElement;
      const radio = el instanceof HTMLInputElement && el.type === "radio";
      if (!radio && el.closest("input, textarea, select, button, a, summary")) return;
      const digit = /^[1-9]$/.test(e.key) ? Number(e.key) : null;
      if (digit === null && e.key !== "Enter" && e.key !== " ") return;
      e.preventDefault();
      onKey(digit ?? (e.key as "Enter" | " "));
    }
    window.addEventListener("keydown", listen);
    return () => window.removeEventListener("keydown", listen);
  }, [onKey]);
  return null;
}
