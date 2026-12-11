import { useState } from "react";

export function Calculator() {
  const [left, setLeft] = useState("");
  const [right, setRight] = useState("");
  const [op, setOp] = useState("+");
  const a = Number(left), b = Number(right);
  const value = op === "+" ? a + b : op === "−" ? a - b : op === "×" ? a * b : a / b;
  return <details className="my-4"><summary>Calculator</summary>
    <div className="mt-2 flex flex-wrap gap-2">
      <input className="w-24 border" type="number" aria-label="First number" value={left} onChange={e => setLeft(e.target.value)} />
      <select aria-label="Operation" value={op} onChange={e => setOp(e.target.value)}>
        {["+", "−", "×", "÷"].map(o => <option key={o}>{o}</option>)}
      </select>
      <input className="w-24 border" type="number" aria-label="Second number" value={right} onChange={e => setRight(e.target.value)} />
      <output aria-live="polite">{left && right ? Number.isFinite(value) ? value : "Undefined" : ""}</output>
    </div>
  </details>;
}
