import { rollLootMany, LootItem } from "./loot";
import { createRng } from "./rng";

const input = JSON.parse(process.argv[2] || "{}");
const table: LootItem[] = input.table;
const rng = createRng(input.seed);
const rolls: number = input.rolls ?? 1;

// Always report a distribution — even for a single roll — so consumers (e.g. the
// loot page) get a consistent shape and never render an empty "no rolls" state
// after a successful single roll.
const distribution = rollLootMany(table, rolls, rng);
console.log(JSON.stringify({ distribution, seed: rng.seed }));
