/**
 * The figures a data-interpretation question is about: a chart, and the same numbers in a table. The table is not a
 * fallback. It is how the set is read with a screen reader, and the exact values are never colour alone (spec Trap 6).
 */

import { barLayout, pieSlices } from "../chart";
import type { DataSet } from "../types";

// Colour-blind-checked series colours, light and dark. Here and not in theme.css, which the shell does not import.
const COLOURS = `
.m10-viz { --s1:#257de0; --s2:#f47230; --s3:#00b894; --s4:#f2a600; --s5:#ee7fac; }
@media (prefers-color-scheme: dark) {
  :root:where(:not([data-theme="light"])) .m10-viz { --s1:#338ced; --s2:#e76624; --s3:#00a888; --s4:#d28e05; --s5:#e24d8b; }
}
:root[data-theme="dark"] .m10-viz { --s1:#338ced; --s2:#e76624; --s3:#00a888; --s4:#d28e05; --s5:#e24d8b; }
`;
const colour = (i: number) => `var(--s${(i % 5) + 1})`;

const WIDTH = 520;
const HEIGHT = 180;
const LEFT = 36;
const RADIUS = 90;

function Legend({ names }: { names: string[] }) {
  return (
    <ul className="mb-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-soft">
      {names.map((name, i) => (
        <li key={name} className="flex items-center gap-1">
          <span aria-hidden="true" className="inline-block h-3 w-3 rounded-sm" style={{ background: colour(i) }} />
          {name}
        </li>
      ))}
    </ul>
  );
}

function Bars({ data }: { data: DataSet }) {
  const { bars, top } = barLayout(data, WIDTH - LEFT, HEIGHT);
  return (
    <>
      <Legend names={data.columns.slice(1)} />
      <svg viewBox={`0 -8 ${WIDTH} ${HEIGHT + 30}`} className="w-full" role="img" aria-label={`Bar chart: ${data.title}. The table below has every figure.`}>
        {[0, 0.5, 1].map((at) => (
          <g key={at}>
            <line x1={LEFT} x2={WIDTH} y1={HEIGHT * (1 - at)} y2={HEIGHT * (1 - at)} stroke="currentColor" opacity={0.15} />
            <text x={LEFT - 6} y={HEIGHT * (1 - at) + 4} textAnchor="end" fontSize={11} fill="currentColor">{top * at}</text>
          </g>
        ))}
        <g transform={`translate(${LEFT} 0)`}>
          {bars.map((b) => (
            <rect key={`${b.category}-${b.series}`} x={b.x} y={b.y} width={b.width} height={b.height} rx={2} fill={colour(b.seriesIndex)}>
              <title>{`${b.category}, ${b.series}: ${b.value}`}</title>
            </rect>
          ))}
        </g>
        {data.rows.map((row, i) => (
          <text key={String(row[0])} x={LEFT + ((i + 0.5) * (WIDTH - LEFT)) / data.rows.length} y={HEIGHT + 16} textAnchor="middle" fontSize={12} fill="currentColor">
            {row[0]}
          </text>
        ))}
      </svg>
    </>
  );
}

function Pie({ data }: { data: DataSet }) {
  const slices = pieSlices(data, RADIUS);
  return (
    <>
      <Legend names={slices.map((s) => s.label)} />
      <svg viewBox={`0 0 ${RADIUS * 2} ${RADIUS * 2}`} className="mx-auto w-48" role="img" aria-label={`Pie chart: ${data.title}. The table below has every figure.`}>
        {slices.map((s, i) => (
          <path key={s.label} d={s.path} fill={colour(i)} style={{ stroke: "var(--color-surface)", strokeWidth: 2 }}>
            <title>{`${s.label}: ${s.value}%`}</title>
          </path>
        ))}
      </svg>
    </>
  );
}

export function DataBlock({ data }: { data: DataSet }) {
  return (
    <figure className="m10-viz mb-4 text-ink">
      <style>{COLOURS}</style>
      <figcaption className="mb-2 font-semibold">{data.title}</figcaption>
      {data.chart === "pie" ? <Pie data={data} /> : <Bars data={data} />}
      <div className="mt-3 overflow-x-auto">
        <table className="w-full text-sm">
          <caption className="sr-only">{`${data.title} (${data.unit})`}</caption>
          <thead>
            <tr className="border-b border-line">
              {data.columns.map((c, i) => (
                <th key={c} scope="col" className={`py-1 pr-3 ${i ? "text-right" : "text-left"}`}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.rows.map((row) => (
              <tr key={String(row[0])} className="border-b border-line last:border-0">
                <th scope="row" className="py-1 pr-3 text-left font-normal">{row[0]}</th>
                {row.slice(1).map((cell, i) => (
                  <td key={data.columns[i + 1]} className="py-1 pr-3 text-right tabular-nums">{cell}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </figure>
  );
}
