import { useState } from "react";
import { Button, Card, detailOf } from "@ai/core";
import { useCodingRound } from "../api";
import { formatClock, useCountdown } from "../countdown";
import type { CodingRound } from "../types";

export function CodingSection({ aid, round }: { aid: string; round: CodingRound | null }) {
  const judge = useCodingRound(aid);
  const [number, setNumber] = useState(0);
  const [drafts, setDrafts] = useState<Record<number, string>>({});
  const left = useCountdown(round ? round.remaining_ms : null, round?.remaining_ms);
  const problem = round?.problems[number];
  const key = `oa-code:${aid}:${number}`;
  const source = drafts[number] ?? sessionStorage.getItem(key) ?? problem?.prompt.starter_code ?? "";

  return <Card title="Optional coding section">
    <p className="sm:hidden">Coding is skipped on small screens. You can still review your aptitude results.</p>
    <div className="hidden space-y-3 sm:block">
      {round && problem ? <>
        <p>{round.solved} of {round.problems.length} solved · {round.needed} needed · {formatClock(left ?? 0)} remaining</p>
        <div className="flex gap-3">
          {round.problems.map((p) => <button key={p.number} aria-current={p.number === number ? "step" : undefined}
            className={p.number === number ? "font-semibold text-ink underline" : "text-brand underline"}
            onClick={() => { setNumber(p.number); judge.reset(); }}>{p.number + 1}. {p.prompt.title}</button>)}
        </div>
        <p className="whitespace-pre-wrap">{problem.prompt.statement}</p>
        {problem.prompt.examples.map((e, i) => <pre key={i}>{JSON.stringify(e.args)} → {JSON.stringify(e.expected)}</pre>)}
        {problem.score != null ? <p>Judge score: {problem.score} / 100. {problem.solved ? "Solved." : "Not every test passed."}</p> : <>
          <textarea aria-label="Python solution" className="min-h-52 w-full border p-3 font-mono" value={source}
            maxLength={20000} disabled={judge.isPending || left === 0} onChange={(e) => {
              setDrafts({ ...drafts, [number]: e.target.value });
              sessionStorage.setItem(key, e.target.value);
            }} />
          <Button disabled={judge.isPending} onClick={() => judge.mutate({ problem: number, source })}>
            {left === 0 ? "Check final result" : "Submit this problem"}
          </Button>
        </>}
      </> : <>
        <p>Two Python problems in 15 minutes. Solving one clears the practice target.</p>
        <Button disabled={judge.isPending} onClick={() => judge.mutate(null)}>Start 15-minute Python round</Button>
      </>}
      {judge.isError && <p role="alert">{detailOf(judge.error, "The coding judge is unavailable.")}</p>}
    </div>
  </Card>;
}
