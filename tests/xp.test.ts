import { describe, it, expect } from "vitest";
import { calculateXpThreshold } from "../src/simulators/xp";

describe("calculateXpThreshold", () => {
  it("returns positive value for level 1", () => {
    expect(calculateXpThreshold(1)).toBeGreaterThan(0);
  });

  it("level 1 threshold equals 100", () => {
    expect(calculateXpThreshold(1)).toBe(100);
  });

  it("returns higher thresholds for higher levels", () => {
    const lvl1 = calculateXpThreshold(1);
    const lvl5 = calculateXpThreshold(5);
    const lvl10 = calculateXpThreshold(10);
    expect(lvl5).toBeGreaterThan(lvl1);
    expect(lvl10).toBeGreaterThan(lvl5);
  });

  it("returns expected values", () => {
    expect(calculateXpThreshold(2)).toBeCloseTo(282, -1);
    expect(calculateXpThreshold(5)).toBeCloseTo(1118, -1);
  });

  it("handles fractional inputs", () => {
    const result = calculateXpThreshold(1.5);
    expect(result).toBeGreaterThan(0);
  });
});
