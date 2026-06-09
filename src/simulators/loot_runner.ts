import { rollLoot, LootItem } from "./loot";

const input = JSON.parse(process.argv[2] || "{}");
const table: LootItem[] = input.table;
const result = rollLoot(table);
console.log(JSON.stringify({ result }));
