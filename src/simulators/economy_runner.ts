import { simulateEconomy, EconomyConfig } from "./economy";
import { createRng } from "./rng";

const input = JSON.parse(process.argv[2] || "{}");
const config: EconomyConfig = input.config;
const rounds: number = input.rounds ?? 50;
const rng = createRng(input.seed);
const result = simulateEconomy(config, rounds, rng);
console.log(JSON.stringify(result));
