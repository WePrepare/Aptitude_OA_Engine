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

  it("shows minutes and seconds, rounding up so it never says 0:00 while time remains", () => {
    expect(formatClock(600_000)).toBe("10:00");
    expect(formatClock(59_100)).toBe("1:00");
    expect(formatClock(1)).toBe("0:01");
    expect(formatClock(0)).toBe("0:00");
  });
});
