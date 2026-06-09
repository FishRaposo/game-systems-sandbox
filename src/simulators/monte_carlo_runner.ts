import { runBattleSimulation, Fighter } from "./monte_carlo";

const input = JSON.parse(process.argv[2] || "{}");
const f1: Fighter = input.f1;
const f2: Fighter = input.f2;
const iterations: number = input.iterations || 100;
const result = runBattleSimulation(f1, f2, iterations);
console.log(JSON.stringify(result));
