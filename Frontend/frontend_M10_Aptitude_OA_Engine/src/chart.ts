/** Where the marks of a data-interpretation chart go. Pure, so it is tested without a screen. */

import type { DataSet } from "./types";

export interface Bar {
  category: string;
  series: string;
  seriesIndex: number;
  value: number;
  x: number;
  y: number;
  width: number;
  height: number;
}

/** A round number at or above the largest value, to end the axis on. */
export function niceTop(max: number): number {
  const step = 10 ** Math.floor(Math.log10(Math.max(max, 1)));
  return Math.ceil(max / (step / 2)) * (step / 2);
}

const GAP = 2;

export function barLayout(data: DataSet, width: number, height: number): { bars: Bar[]; top: number } {
  const series = data.columns.slice(1);
  const top = niceTop(Math.max(...data.rows.flatMap((r) => r.slice(1).map(Number))));
  const group = width / data.rows.length;
  const barWidth = (group * 0.75 - GAP * (series.length - 1)) / series.length;
  const bars = data.rows.flatMap((row, i) =>
    series.map((name, j) => {
      const value = Number(row[j + 1]);
      const h = (value / top) * height;
      const x = i * group + group * 0.125 + j * (barWidth + GAP);
      return { category: String(row[0]), series: name, seriesIndex: j, value, x, y: height - h, width: barWidth, height: h };
    }),
  );
  return { bars, top };
}

export interface Slice {
  label: string;
  value: number;
  degrees: number;
  path: string;
}

/** Slices clockwise from twelve o'clock, for a circle of the given radius centred on (radius, radius). */
export function pieSlices(data: DataSet, radius: number): Slice[] {
  const total = data.rows.reduce((sum, r) => sum + Number(r[1]), 0);
  const point = (deg: number) => {
    const a = ((deg - 90) * Math.PI) / 180;
    return `${(radius + radius * Math.cos(a)).toFixed(2)} ${(radius + radius * Math.sin(a)).toFixed(2)}`;
  };
  let from = 0;
  return data.rows.map((r) => {
    const degrees = (Number(r[1]) / total) * 360;
    const path = `M ${radius} ${radius} L ${point(from)} A ${radius} ${radius} 0 ${degrees > 180 ? 1 : 0} 1 ${point(from + degrees)} Z`;
    from += degrees;
    return { label: String(r[0]), value: Number(r[1]), degrees, path };
  });
}
