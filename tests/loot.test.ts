import { describe, it, expect } from "vitest";
import { rollLoot, LootItem } from "../src/simulators/loot";

const sampleTable: LootItem[] = [
  { id: "Gold Coin", chance: 0.5 },
  { id: "Iron Sword", chance: 0.3 },
  { id: "Health Potion", chance: 0.2 },
];

const singleItemTable: LootItem[] = [{ id: "Sword", chance: 1.0 }];

describe("rollLoot", () => {
  it("returns an item from the table", () => {
    const result = rollLoot(sampleTable);
    expect(result).not.toBeNull();
    expect(["Gold Coin", "Iron Sword", "Health Potion"]).toContain(result);
  });

  it("returns null when total chance is zero", () => {
    const emptyTable: LootItem[] = [
      { id: "Nothing", chance: 0 },
      { id: "Also Nothing", chance: 0 },
    ];
    const result = rollLoot(emptyTable);
    expect(result).toBeNull();
  });

  it("always returns the only item in a single-item table", () => {
    const result = rollLoot(singleItemTable);
    expect(result).toBe("Sword");
  });

  it("respects probability distribution approximately", () => {
    let goldCount = 0;
    const iterations = 1000;
    for (let i = 0; i < iterations; i++) {
      const result = rollLoot(sampleTable);
      if (result === "Gold Coin") goldCount++;
    }
    const rate = goldCount / iterations;
    expect(rate).toBeGreaterThan(0.3);
    expect(rate).toBeLessThan(0.7);
  });
});
