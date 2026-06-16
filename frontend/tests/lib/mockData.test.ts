import { describe, it, expect } from "vitest";
import {
  createRng,
  mockBalanceCompare,
  mockCombat,
  mockEconomy,
  mockGetPreset,
  mockLoot,
  mockMonteCarlo,
  mockPresetSummaries,
  mockXp,
} from "@/lib/mockData";
import {
  defaultBalance,
  defaultCombat,
  defaultEconomy,
  defaultLoot,
  defaultMonteCarlo,
  defaultXp,
} from "@/lib/defaults";

describe("createRng", () => {
  it("is deterministic for a given seed", () => {
    const a = createRng(42);
    const b = createRng(42);
    expect(a.next()).toBe(b.next());
    expect(a.seed).toBe(42);
  });

  it("resolves a random seed when none is given", () => {
    const rng = createRng();
    expect(typeof rng.seed).toBe("number");
  });
});

describe("mockCombat", () => {
  it("resolves a single round with the expected shape", () => {
    const res = mockCombat(defaultCombat);
    expect(res).toHaveProperty("result");
    expect(res.detail).toHaveProperty("damage");
    expect(res.detail.defenderHp).toBeLessThanOrEqual(defaultCombat.defender.hp);
    expect(res.seed).toBe(42);
  });
});

describe("mockMonteCarlo", () => {
  it("returns snake_case aggregate stats summing to iterations", () => {
    const res = mockMonteCarlo({ ...defaultMonteCarlo, iterations: 200 });
    expect(res.f1_wins + res.f2_wins + res.draws).toBe(200);
    expect(res.win_rate_f1).toBeGreaterThanOrEqual(0);
    expect(res.win_rate_f1).toBeLessThanOrEqual(1);
    expect(res.iterations).toBe(200);
  });

  it("is reproducible under the same seed", () => {
    const a = mockMonteCarlo({ ...defaultMonteCarlo, iterations: 100, seed: 7 });
    const b = mockMonteCarlo({ ...defaultMonteCarlo, iterations: 100, seed: 7 });
    expect(a.f1_wins).toBe(b.f1_wins);
  });
});

describe("mockLoot", () => {
  it("produces a distribution whose counts sum to the roll count", () => {
    const res = mockLoot({ ...defaultLoot, rolls: 500 });
    const total = Object.values(res.distribution!.counts).reduce((s, v) => s + v, 0);
    expect(total).toBe(500);
    expect(res.distribution!.counts).toHaveProperty("__none__");
  });
});

describe("mockXp", () => {
  it("returns the threshold and a full curve when max_level is set", () => {
    const res = mockXp(defaultXp);
    expect(res.threshold).toBe(Math.round(100 * Math.pow(10, 1.5)));
    expect(res.curve).toHaveLength(50);
    expect(res.curve![0]).toMatchObject({ level: 1 });
  });

  it("omits the curve when no max_level is given", () => {
    const res = mockXp({ level: 5, base: 100, exponent: 1.5 });
    expect(res.curve).toBeUndefined();
  });
});

describe("mockEconomy", () => {
  it("returns one row per round plus summary fields", () => {
    const res = mockEconomy({ ...defaultEconomy, rounds: 25 });
    expect(res.rounds).toHaveLength(25);
    expect(res).toHaveProperty("totalInflation");
    expect(res).toHaveProperty("netFlow");
  });
});

describe("mockBalanceCompare", () => {
  it("runs both sides under one seed and reports a verdict", () => {
    const res = mockBalanceCompare({ ...defaultBalance, iterations: 200 });
    expect(res.a.label).toBe(defaultBalance.a.label);
    expect(res.b.label).toBe(defaultBalance.b.label);
    expect(typeof res.verdict).toBe("string");
    expect(res.diff).toHaveProperty("winRateF1");
    // camelCase result fields inside the balance payload (matches balance.ts)
    expect(res.a.result).toHaveProperty("winRateF1");
  });
});

describe("presets", () => {
  it("lists bundled preset summaries sorted by name", () => {
    const list = mockPresetSummaries();
    expect(list.length).toBeGreaterThan(0);
    const names = list.map((p) => p.name);
    expect([...names].sort()).toEqual(names);
  });

  it("fetches a known preset by name", () => {
    const preset = mockGetPreset("warrior_vs_rogue");
    expect(preset?.kind).toBe("combat");
  });
});
