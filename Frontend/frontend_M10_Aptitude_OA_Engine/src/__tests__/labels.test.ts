import { describe, expect, it } from "vitest";

import { keysHint } from "../labels";

describe("the keys that choose an option", () => {
  it("are the ones this question has", () => {
    expect(keysHint(["A", "B", "C", "D"])).toBe("A to D (or 1 to 4)");
    expect(keysHint(["A", "B", "C", "D", "E"])).toBe("A to E (or 1 to 5)");
  });
});
