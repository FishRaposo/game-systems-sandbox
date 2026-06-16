import { describe, it, expect } from "vitest";
import { createRng } from "../src/simulators/rng";

describe("createRng", () => {
  it("produces identical sequences for the same seed", () => {
    const a = createRng(42);
    const b = createRng(42);
    const seqA = Array.from({ length: 20 }, () => a.next());
    const seqB = Array.from({ length: 20 }, () => b.next());
    expect(seqA).toEqual(seqB);
  });

  it("produces different sequences for different seeds", () => {
    const a = createRng(1);
    const b = createRng(2);
    expect(a.next()).not.toBe(b.next());
  });

  it("yields floats within [0, 1)", () => {
    const rng = createRng(123);
    for (let i = 0; i < 1000; i++) {
      const v = rng.next();
      expect(v).toBeGreaterThanOrEqual(0);
      expect(v).toBeLessThan(1);
    }
  });

  it("int() respects inclusive bounds", () => {
    const rng = createRng(7);
    for (let i = 0; i < 1000; i++) {
      const v = rng.int(3, 6);
      expect(v).toBeGreaterThanOrEqual(3);
      expect(v).toBeLessThanOrEqual(6);
      expect(Number.isInteger(v)).toBe(true);
    }
  });

  it("exposes the resolved seed", () => {
    expect(createRng(99).seed).toBe(99);
  });

  it("falls back to a non-NaN seed when none is given", () => {
    const rng = createRng();
    expect(Number.isNaN(rng.seed)).toBe(false);
    expect(rng.seed).toBeGreaterThanOrEqual(0);
  });

  it("is roughly uniform over its range", () => {
    const rng = createRng(2024);
    let sum = 0;
    const n = 100000;
    for (let i = 0; i < n; i++) sum += rng.next();
    const mean = sum / n;
    expect(mean).toBeGreaterThan(0.48);
    expect(mean).toBeLessThan(0.52);
  });
});
