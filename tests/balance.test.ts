import { describe, it, expect } from "vitest";
import { compareBalance, BalanceConfig } from "../src/simulators/balance";
import { Fighter } from "../src/simulators/combat";

const warrior: Fighter = {
  name: "Warrior",
  hp: 150,
  attack: 20,
  defense: 8,
  critRate: 0.1,
  dodgeRate: 0.05,
};

const rogue: Fighter = {
  name: "Rogue",
  hp: 100,
  attack: 25,
  defense: 3,
  critRate: 0.2,
  dodgeRate: 0.2,
};

const baseConfig: BalanceConfig = {
  label: "baseline",
  f1: warrior,
  f2: rogue,
};

describe("compareBalance", () => {
  it("returns both runs and a diff", () => {
    const result = compareBalance(baseConfig, baseConfig, 200, 42);
    expect(result.a.result.iterations).toBe(200);
    expect(result.b.result.iterations).toBe(200);
    expect(result).toHaveProperty("diff");
    expect(result).toHaveProperty("verdict");
  });

  it("yields a zero diff when A and B are identical under the same seed", () => {
    const result = compareBalance(baseConfig, baseConfig, 500, 42);
    expect(result.diff.winRateF1).toBe(0);
    expect(result.diff.f1Wins).toBe(0);
    expect(result.diff.f2Wins).toBe(0);
    expect(result.diff.draws).toBe(0);
    expect(result.verdict).toContain("Negligible");
  });

  it("detects that buffing f1 raises its win rate", () => {
    const buffed: BalanceConfig = {
      label: "warrior_buff",
      f1: { ...warrior, attack: 40 },
      f2: rogue,
    };
    const result = compareBalance(baseConfig, buffed, 1000, 7);
    expect(result.b.result.winRateF1).toBeGreaterThan(
      result.a.result.winRateF1,
    );
    expect(result.diff.winRateF1).toBeGreaterThan(0);
    expect(result.verdict).toContain("favors f1");
  });

  it("detects that buffing f2 lowers f1 win rate", () => {
    const buffed: BalanceConfig = {
      label: "rogue_buff",
      f1: warrior,
      f2: { ...rogue, attack: 60, hp: 200 },
    };
    const result = compareBalance(baseConfig, buffed, 1000, 7);
    expect(result.diff.winRateF1).toBeLessThan(0);
    expect(result.verdict).toContain("favors f2");
  });

  it("is deterministic for a fixed seed", () => {
    const a = compareBalance(baseConfig, baseConfig, 300, 2024);
    const b = compareBalance(baseConfig, baseConfig, 300, 2024);
    expect(a).toEqual(b);
  });

  it("uses the same seed for both A and B runs", () => {
    const result = compareBalance(baseConfig, baseConfig, 100, 555);
    expect(result.a.result.seed).toBe(result.b.result.seed);
    expect(result.seed).toBe(555);
  });
});
