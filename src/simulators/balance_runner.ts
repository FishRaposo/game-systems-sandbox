import { compareBalance, BalanceConfig } from "./balance";

const input = JSON.parse(process.argv[2] || "{}");
const a: BalanceConfig = input.a;
const b: BalanceConfig = input.b;
const iterations: number = input.iterations ?? 1000;
const seed: number | undefined = input.seed;
const result = compareBalance(a, b, iterations, seed);
console.log(JSON.stringify(result));
