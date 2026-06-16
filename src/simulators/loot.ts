import { createRng, Rng } from "./rng";

export interface LootItem {
  id: string;
  chance: number;
}

/**
 * Roll a weighted loot table once via a cumulative-probability scan: walk the
 * items in order accumulating `chance`, return the first item whose running
 * total covers the roll. Returns `null` when nothing is hit (total chance < 1
 * leaves a "no drop" gap, which is a legitimate game-design choice).
 */
export function rollLoot(
  lootTable: LootItem[],
  rng: Rng = createRng(),
): string | null {
  const roll = rng.next();
  let accumulated = 0;
  for (const item of lootTable) {
    accumulated += item.chance;
    if (roll < accumulated) {
      return item.id;
    }
  }
  return null;
}

export interface LootDistribution {
  rolls: number;
  counts: Record<string, number>;
  /** Observed empirical drop rate per item id, plus a `__none__` bucket. */
  rates: Record<string, number>;
  seed: number;
}

/** Reserved key used to bucket the "no drop" gap in a distribution. */
export const NO_DROP_KEY = "__none__";

/**
 * Roll a table `rolls` times and report the empirical distribution. Useful for
 * verifying a designer's intended drop rates match reality before shipping.
 */
export function rollLootMany(
  lootTable: LootItem[],
  rolls: number,
  rng: Rng = createRng(),
): LootDistribution {
  const counts: Record<string, number> = {};
  for (const item of lootTable) {
    if (item.id === NO_DROP_KEY) {
      // `NO_DROP_KEY` is reserved for the no-drop bucket; a real item using it
      // would silently corrupt the distribution counts/rates.
      throw new Error(`Loot item id "${NO_DROP_KEY}" is reserved`);
    }
    counts[item.id] = 0;
  }
  counts[NO_DROP_KEY] = 0;

  for (let i = 0; i < rolls; i++) {
    const result = rollLoot(lootTable, rng);
    const key = result ?? NO_DROP_KEY;
    counts[key] = (counts[key] ?? 0) + 1;
  }

  const rates: Record<string, number> = {};
  for (const [key, value] of Object.entries(counts)) {
    rates[key] = rolls > 0 ? value / rolls : 0;
  }

  return { rolls, counts, rates, seed: rng.seed };
}
