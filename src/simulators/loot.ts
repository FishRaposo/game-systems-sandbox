export interface LootItem {
  id: string;
  chance: number;
}

export function rollLoot(lootTable: LootItem[]): string | null {
  const roll = Math.random();
  let accumulated = 0;
  for (const item of lootTable) {
    accumulated += item.chance;
    if (roll <= accumulated) {
      return item.id;
    }
  }
  return null;
}
