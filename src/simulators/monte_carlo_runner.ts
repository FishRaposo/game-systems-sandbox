import { runBattleSimulation, Fighter } from "./monte_carlo";
import { createRng } from "./rng";

const input = JSON.parse(process.argv[2] || "{}");
const f1: Fighter = input.f1;
const f2: Fighter = input.f2;
const iterations: number = input.iterations ?? 100;
const rng = createRng(input.seed);
const result = runBattleSimulation(f1, f2, iterations, rng);
// Keep snake_case keys for the Python/HTTP contract while preserving camelCase.
console.log(
  JSON.stringify({
    f1_wins: result.f1Wins,
    f2_wins: result.f2Wins,
    draws: result.draws,
    win_rate_f1: result.winRateF1,
    iterations: result.iterations,
    avg_rounds: result.avgRounds,
    seed: result.seed,
  }),
);
