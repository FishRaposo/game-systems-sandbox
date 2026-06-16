import { Fighter, simulateRound } from "./combat";
import { createRng, Rng } from "./rng";

export type { Fighter };

export interface MonteCarloResult {
  f1Wins: number;
  f2Wins: number;
  draws: number;
  winRateF1: number;
  iterations: number;
  avgRounds: number;
  seed: number;
}

/** Hard cap so two evasive / zero-damage fighters can't loop forever. */
const MAX_ROUNDS = 1000;

/**
 * Run `simulations` full fights between `f1` and `f2` and return aggregate
 * win/loss/draw statistics. f1 always strikes first each round.
 *
 * A fight is a draw if neither fighter is dead after `MAX_ROUNDS` rounds (e.g.
 * two tanks that can't out-damage each other). Pass an explicit `seed` for a
 * reproducible distribution — essential for A/B balance comparisons.
 */
export function runBattleSimulation(
  f1: Fighter,
  f2: Fighter,
  simulations: number,
  rng: Rng = createRng(),
): MonteCarloResult {
  let f1Wins = 0;
  let f2Wins = 0;
  let draws = 0;
  let totalRounds = 0;

  for (let i = 0; i < simulations; i++) {
    const activeF1 = { ...f1 };
    const activeF2 = { ...f2 };
    let rounds = 0;

    while (activeF1.hp > 0 && activeF2.hp > 0 && rounds < MAX_ROUNDS) {
      simulateRound(activeF1, activeF2, rng);
      if (activeF2.hp <= 0) {
        rounds++;
        break;
      }
      simulateRound(activeF2, activeF1, rng);
      rounds++;
    }

    totalRounds += rounds;

    if (activeF1.hp > 0 && activeF2.hp <= 0) {
      f1Wins++;
    } else if (activeF2.hp > 0 && activeF1.hp <= 0) {
      f2Wins++;
    } else {
      draws++;
    }
  }

  const decided = f1Wins + f2Wins;
  return {
    f1Wins,
    f2Wins,
    draws,
    winRateF1: decided > 0 ? f1Wins / decided : 0,
    iterations: simulations,
    avgRounds: simulations > 0 ? totalRounds / simulations : 0,
    seed: rng.seed,
  };
}
