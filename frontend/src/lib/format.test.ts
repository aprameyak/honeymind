import { describe, expect, it } from "vitest";
import { MAX_AXIS_LABEL, truncateLabel } from "./format";

describe("truncateLabel", () => {
  it("keeps empty and short names", () => {
    expect(truncateLabel("")).toBe("");
    expect(truncateLabel("ssh")).toBe("ssh");
  });

  it("keeps a name exactly at the limit", () => {
    const name = "a".repeat(MAX_AXIS_LABEL);
    expect(truncateLabel(name)).toBe(name);
  });

  it("cuts longer names to the limit with an ellipsis", () => {
    for (const length of [MAX_AXIS_LABEL + 1, 500]) {
      expect(truncateLabel("a".repeat(length))).toBe(`${"a".repeat(MAX_AXIS_LABEL - 1)}…`);
    }
  });
});
