import { describe, it, expect } from "vitest";
import { rollLoot, rollLootMany, LootItem } from "../src/simulators/loot";
import { createRng } from "../src/simulators/rng";

const sampleTable: LootItem[] = [
  { id: "Gold Coin", chance: 0.5 },
  { id: "Iron Sword", chance: 0.3 },
  { id: "Health Potion", chance: 0.2 },
];

const singleItemTable: LootItem[] = [{ id: "Sword", chance: 1.0 }];

describe("rollLoot", () => {
  it("returns an item from the table", () => {
    const result = rollLoot(sampleTable, createRng(1));
    expect(result).not.toBeNull();
    expect(["Gold Coin", "Iron Sword", "Health Potion"]).toContain(result);
  });

  it("returns null when total chance is zero", () => {
    const emptyTable: LootItem[] = [
      { id: "Nothing", chance: 0 },
      { id: "Also Nothing", chance: 0 },
    ];
    const result = rollLoot(emptyTable, createRng(1));
    expect(result).toBeNull();
  });

  it("returns null for an empty table", () => {
    expect(rollLoot([], createRng(1))).toBeNull();
  });

  it("always returns the only item in a single-item table", () => {
    for (let seed = 0; seed < 50; seed++) {
      expect(rollLoot(singleItemTable, createRng(seed))).toBe("Sword");
    }
  });

  it("can return null when chances do not sum to 1 (no-drop gap)", () => {
    const gappy: LootItem[] = [{ id: "Rare", chance: 0.1 }];
    let nulls = 0;
    for (let seed = 0; seed < 100; seed++) {
      if (rollLoot(gappy, createRng(seed)) === null) nulls++;
    }
    expect(nulls).toBeGreaterThan(0);
  });

  it("is deterministic for a fixed seed", () => {
    const a = rollLoot(sampleTable, createRng(999));
    const b = rollLoot(sampleTable, createRng(999));
    expect(a).toBe(b);
  });

  it("respects probability distribution approximately", () => {
    const dist = rollLootMany(sampleTable, 5000, createRng(42));
    expect(dist.rates["Gold Coin"]).toBeGreaterThan(0.4);
    expect(dist.rates["Gold Coin"]).toBeLessThan(0.6);
    expect(dist.rates["Health Potion"]).toBeGreaterThan(0.1);
    expect(dist.rates["Health Potion"]).toBeLessThan(0.3);
  });
});

describe("rollLootMany", () => {
  it("produces counts that sum to the number of rolls", () => {
    const dist = rollLootMany(sampleTable, 1000, createRng(7));
    const total = Object.values(dist.counts).reduce((a, b) => a + b, 0);
    expect(total).toBe(1000);
    expect(dist.rolls).toBe(1000);
  });

  it("tracks the no-drop bucket for sub-1.0 tables", () => {
    const gappy: LootItem[] = [{ id: "Rare", chance: 0.2 }];
    const dist = rollLootMany(gappy, 1000, createRng(7));
    expect(dist.counts.__none__).toBeGreaterThan(0);
    expect(dist.rates["Rare"] + dist.rates.__none__).toBeCloseTo(1.0, 5);
  });

  it("is deterministic for a fixed seed (golden distribution)", () => {
    const a = rollLootMany(sampleTable, 2000, createRng(2024));
    const b = rollLootMany(sampleTable, 2000, createRng(2024));
    expect(a.counts).toEqual(b.counts);
  });

  it("rejects a loot item using the reserved __none__ id", () => {
    const reserved: LootItem[] = [{ id: "__none__", chance: 0.5 }];
    expect(() => rollLootMany(reserved, 100, createRng(1))).toThrow(/reserved/);
  });
});
