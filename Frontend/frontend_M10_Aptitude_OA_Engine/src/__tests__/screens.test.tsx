/** What the data and analysis screens must say. Rendered to a string: no browser is needed to check the words. */

import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { barLayout, pieSlices } from "../chart";
import { DataBlock } from "../components/DataBlock";
import { InsightPanel } from "../components/InsightPanel";
import type { DataSet, Insight } from "../types";

const SALES: DataSet = {
  title: "Units sold", unit: "units", chart: "bar",
  columns: ["Product", "2021", "2022"], rows: [["pens", 100, 400], ["bags", 200, 120]],
};
const BUDGET: DataSet = {
  title: "Monthly budget of Rs 20000", unit: "% of the total", chart: "pie",
  columns: ["Head", "Share (%)"], rows: [["rent", 50], ["food", 30], ["books", 20]],
};

describe("chart geometry", () => {
  it("draws bars in proportion, inside the plot", () => {
    const { bars, top } = barLayout(SALES, 400, 200);
    expect(bars).toHaveLength(4);
    expect(top).toBeGreaterThanOrEqual(400);
    const height = (v: number) => bars.find((b) => b.value === v)!.height;
    expect(height(400)).toBeCloseTo(4 * height(100));
    expect(bars.every((b) => b.x >= 0 && b.x + b.width <= 400 && b.y >= 0 && b.y + b.height <= 200.001)).toBe(true);
  });

  it("gives each slice its share of the circle", () => {
    expect(pieSlices(BUDGET, 100).map((s) => Math.round(s.degrees))).toEqual([180, 108, 72]);
  });
});

describe("DataBlock", () => {
  it.each([SALES, BUDGET])("puts every figure of '$title' in a table beside the chart", (data) => {
    const html = renderToStaticMarkup(<DataBlock data={data} />);
    expect(html).toContain("<svg");
    expect(html).toContain("<table");
    for (const cell of data.rows.flat()) expect(html).toContain(`>${cell}</t`);
    for (const column of data.columns) expect(html).toContain(`>${column}</th>`);
  });
});

const INSIGHT: Insight = {
  time: { spent_ms: 260000, allowed_ms: 600000, on_wrong_ms: 200000, median_ms: 25000, unreached: 2 },
  time_sinks: [2],
  counterfactual: { recovered_ms: 200000, extra_questions: 2, marks: 2, expected_marks: 3.2 },
  skip_calls: [{ index: 2, call: "should_skip" }, { index: 3, call: "bad_skip" }],
  topics: [{ topic: "Percentages", right: 2, answered: 2, median_ms: 25000, quadrant: "fast_right" }],
  guessing: { blind_ev: 0.25, one_ruled_out_ev: 0.3333, advice: "Always pick something." },
};
const ESTIMATE = {
  value: 62,
  basis: "estimate" as const,
  n: 0,
  note: "A rough estimate, not with real students.",
  band: "in the upper half",
};

describe("InsightPanel", () => {
  it("says where the marks went, counting questions from one", () => {
    const html = renderToStaticMarkup(<InsightPanel insight={INSIGHT} percentile={ESTIMATE} />);
    expect(html).toContain("Question 3");
    expect(html).toContain("about 3.2 marks instead of 2");
    expect(html).toContain("Question 4");
    expect(html).toContain("Percentages");
    expect(html).toContain("Always pick something.");
  });

  it("never shows a percentile without saying what it rests on", () => {
    const html = renderToStaticMarkup(<InsightPanel insight={INSIGHT} percentile={ESTIMATE} />);
    expect(html).toContain("Rough estimate");
    expect(html).toContain("in the upper half");
    expect(html).not.toContain(">62<");
    expect(html).toContain("not with real students");
    const none = renderToStaticMarkup(<InsightPanel insight={INSIGHT} percentile={null} />);
    expect(none).not.toContain("ercentile");
  });
});
