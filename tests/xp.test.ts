import { describe, it, expect } from "vitest";
import { calculateXpThreshold, buildXpCurve } from "../src/simulators/xp";

describe("calculateXpThreshold", () => {
  it("returns positive value for level 1", () => {
    expect(calculateXpThreshold(1)).toBeGreaterThan(0);
  });

  it("level 1 threshold equals 100 (golden value)", () => {
    expect(calculateXpThreshold(1)).toBe(100);
  });

  it("matches known golden values across the curve", () => {
    expect(calculateXpThreshold(2)).toBe(283);
    expect(calculateXpThreshold(5)).toBe(1118);
    expect(calculateXpThreshold(10)).toBe(3162);
    expect(calculateXpThreshold(50)).toBe(35355);
    expect(calculateXpThreshold(100)).toBe(100000);
  });

  it("returns monotonically higher thresholds for higher levels", () => {
    const lvl1 = calculateXpThreshold(1);
    const lvl5 = calculateXpThreshold(5);
    const lvl10 = calculateXpThreshold(10);
    expect(lvl5).toBeGreaterThan(lvl1);
    expect(lvl10).toBeGreaterThan(lvl5);
  });

  it("respects a custom base and exponent", () => {
    expect(calculateXpThreshold(2, { base: 50, exponent: 2 })).toBe(200);
    expect(calculateXpThreshold(10, { base: 10, exponent: 1 })).toBe(100);
  });

  it("handles fractional inputs", () => {
    const result = calculateXpThreshold(1.5);
    expect(result).toBeGreaterThan(0);
  });
});

describe("buildXpCurve", () => {
  it("returns one point per level", () => {
    const curve = buildXpCurve(20);
    expect(curve).toHaveLength(20);
    expect(curve[0].level).toBe(1);
    expect(curve[19].level).toBe(20);
  });

  it("computes per-level delta as the cost to reach that level", () => {
    const curve = buildXpCurve(3);
    expect(curve[0].delta).toBe(curve[0].threshold);
    expect(curve[1].delta).toBe(curve[1].threshold - curve[0].threshold);
    expect(curve[2].delta).toBe(curve[2].threshold - curve[1].threshold);
  });

  it("deltas grow as levels increase (progressive cost)", () => {
    const curve = buildXpCurve(10);
    for (let i = 1; i < curve.length; i++) {
      expect(curve[i].delta).toBeGreaterThan(curve[i - 1].delta);
    }
  });
});
