import { describe, expect, it } from "vitest";

import { formatClock, remainingFrom } from "../countdown";

describe("countdown", () => {
  it("is derived from the end time, so a late tick is still right", () => {
    expect(remainingFrom(600_000, 1_000, 1_000)).toBe(600_000);
    expect(remainingFrom(600_000, 1_000, 31_000)).toBe(570_000);
    expect(remainingFrom(600_000, 1_000, 5_001_000)).toBe(0);          // a tab asleep for over an hour: zero, never negative
  });

  it("asking again later never accumulates drift: the same two instants always give the same answer", () => {
    const a = remainingFrom(60_000, 0, 12_345);
    for (let i = 0; i < 1000; i++) remainingFrom(60_000, 0, 12_345);
    expect(remainingFrom(60_000, 0, 12_345)).toBe(a);
  });

  it("drifts less than 200 ms over 60 minutes, however unevenly the tab is woken (AC-10.2)", () => {
    const hour = 3_600_000;
    let now = 0;
    for (let tick = 0; now < hour - 60_000; tick++) {
      now += tick % 7 === 0 ? 60_000 : 100 + (tick % 13) * 11;          // a background tab: late, irregular wake-ups
      const shown = remainingFrom(hour, 0, Math.min(now, hour));
      expect(Math.abs(shown - Math.max(hour - now, 0))).toBeLessThan(200);
    }
  });

  it("shows minutes and seconds, rounding up so it never says 0:00 while time remains", () => {
    expect(formatClock(600_000)).toBe("10:00");
    expect(formatClock(59_100)).toBe("1:00");
    expect(formatClock(1)).toBe("0:01");
    expect(formatClock(0)).toBe("0:00");
  });
});
