import { Button } from "@ai/core";

/** A question asked in the page. A browser dialog would stop the countdown being read while it is open. */
export function Confirm({ title, detail, yes, onYes, onNo }: {
  title: string; detail: string; yes: string; onYes: () => void; onNo: () => void;
}) {
  return (
    <div role="alertdialog" aria-label={title} className="mt-4 rounded-xl border border-line bg-surface p-4">
      <p className="font-medium text-ink">{title}</p>
      <p className="mt-1 text-sm text-ink-soft">{detail}</p>
      <div className="mt-3 flex gap-3">
        <Button autoFocus onClick={onYes}>{yes}</Button>
        <Button variant="ghost" onClick={onNo}>Go back</Button>
      </div>
    </div>
  );
}
