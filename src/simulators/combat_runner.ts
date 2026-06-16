import { simulateRound, Fighter } from "./combat";
import { createRng } from "./rng";

const input = JSON.parse(process.argv[2] || "{}");
const attacker: Fighter = input.attacker;
const defender: Fighter = input.defender;
const rng = createRng(input.seed);
const result = simulateRound(attacker, defender, rng);
console.log(
  JSON.stringify({
    result: result.log,
    detail: result,
    defenderHp: defender.hp,
    seed: rng.seed,
  }),
);
