/** Where the marks went: time, skip decisions, topics by accuracy and speed, guessing, and where the score stands. */

import type { Insight, Percentile } from "../types";

const seconds = (ms: number) => (ms >= 90_000 ? `${Math.round((ms / 60_000) * 10) / 10} min` : `${Math.round(ms / 1000)} s`);

const CALLS: Record<Insight["skip_calls"][number]["call"], string> = {
  good_solve: "Right, and quickly.",
  should_skip: "Wrong after a long time. Better to have moved on sooner.",
  good_skip: "Left blank, on a topic that has been hard for you. The right call.",
  bad_skip: "Left blank, on a topic you usually get. Worth trying next time.",
};

const QUADRANTS: Record<Insight["topics"][number]["quadrant"], string> = {
  fast_right: "Quick and right: do these first",
  slow_right: "Right but slow: do these if there is time",
  fast_wrong: "Quick but wrong: check these, they feel easier than they are",
  slow_wrong: "Slow and wrong: leave these for last",
};

function Heading({ children }: { children: string }) {
  return <h3 className="mb-1 mt-4 text-sm font-semibold uppercase tracking-wide text-ink-soft">{children}</h3>;
}

export function InsightPanel({ insight, percentile }: { insight: Insight; percentile: Percentile | null }) {
  const { time, counterfactual, time_sinks: sinks, skip_calls: calls, topics, guessing } = insight;
  // The quick right answers are listed in the review below; here they would only bury the calls worth reading.
  const toThinkAbout = calls.filter((c) => c.call !== "good_solve");

  return (
    <div className="text-ink">
      {percentile && (
        <>
          {percentile.basis === "estimate" && percentile.band ? (
            <p className="text-lg">
              Rough estimate: <strong>{percentile.band}</strong>
            </p>
          ) : (
            <p className="text-lg">
              {percentile.basis === "cohort" ? "Percentile" : "Estimated percentile"}: <strong>{percentile.value}</strong>
            </p>
          )}
          <p className="text-sm text-ink-soft">{percentile.note}</p>
        </>
      )}

      <Heading>Where your time went</Heading>
      <p>
        {seconds(time.spent_ms)} of {seconds(time.allowed_ms)} used, {seconds(time.on_wrong_ms)} of it on questions you got wrong.
        {time.unreached > 0 && ` ${time.unreached} not reached.`}
      </p>
      {sinks.length > 0 && (
        <p className="mt-1">
          {sinks.map((i) => `Question ${i + 1}`).join(", ")} took far longer than your usual and came out wrong.
        </p>
      )}
      {counterfactual && (
        <p className="mt-1">
          Had you left {sinks.length === 1 ? "it" : "them"}, you would have saved {seconds(counterfactual.recovered_ms)}
          {counterfactual.extra_questions > 0 && `, enough for ${counterfactual.extra_questions} more`}: likely about {counterfactual.expected_marks} marks instead of {counterfactual.marks}. This is an estimate from your own accuracy.
        </p>
      )}

      {toThinkAbout.length > 0 && (
        <>
          <Heading>Your skip decisions</Heading>
          <ul className="space-y-1">
            {toThinkAbout.map((c) => (
              <li key={c.index}>
                <strong>Question {c.index + 1}.</strong> {CALLS[c.call]}
              </li>
            ))}
          </ul>
        </>
      )}

      {topics.length > 0 && (
        <>
          <Heading>Topics: accuracy and speed</Heading>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-line text-left">
                <th scope="col" className="py-1 pr-3">Topic</th>
                <th scope="col" className="py-1 pr-3">Right</th>
                <th scope="col" className="py-1 pr-3">Usual time</th>
                <th scope="col" className="py-1">What it means</th>
              </tr>
            </thead>
            <tbody>
              {topics.map((t) => (
                <tr key={t.topic} className="border-b border-line last:border-0">
                  <th scope="row" className="py-1 pr-3 text-left font-normal">{t.topic}</th>
                  <td className="py-1 pr-3">{t.right} of {t.answered}</td>
                  <td className="py-1 pr-3">{t.median_ms === null ? "—" : seconds(t.median_ms)}</td>
                  <td className="py-1">{QUADRANTS[t.quadrant]}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-1 text-xs text-ink-soft">One section is only a few questions a topic, so read these as hints.</p>
        </>
      )}

      <Heading>Guess or skip</Heading>
      <p>{guessing.advice}</p>
    </div>
  );
}
