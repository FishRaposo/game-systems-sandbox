import { Fighter } from "./combat";
import { runBattleSimulation, MonteCarloResult } from "./monte_carlo";
import { createRng } from "./rng";

/**
 * Balance-comparison harness.
 *
 * Designers rarely ask "is this fighter good?" in isolation — they ask "if I
 * buff the rogue's crit from 0.2 to 0.3, what happens to the matchup?". This
 * runs the *same* Monte-Carlo experiment for two configurations (A and B) under
 * the *same* seed so the only variable is the config change, then reports the
 * delta in win rate, draws, and fight length. Same seed = apples-to-apples.
 */

export interface BalanceConfig {
  label: string;
  f1: Fighter;
  f2: Fighter;
}

export interface BalanceComparison {
  iterations: number;
  seed: number;
  a: { label: string; result: MonteCarloResult };
  b: { label: string; result: MonteCarloResult };
  diff: {
    winRateF1: number;
    f1Wins: number;
    f2Wins: number;
    draws: number;
    avgRounds: number;
  };
  /** Plain-language read on whether B shifted the matchup toward f1 or f2. */
  verdict: string;
}

export function compareBalance(
  a: BalanceConfig,
  b: BalanceConfig,
  iterations: number,
  seed?: number,
): BalanceComparison {
  // Reuse one resolved seed across both runs so the comparison is controlled.
  const baseSeed = createRng(seed).seed;

  const resultA = runBattleSimulation(
    a.f1,
    a.f2,
    iterations,
    createRng(baseSeed),
  );
  const resultB = runBattleSimulation(
    b.f1,
    b.f2,
    iterations,
    createRng(baseSeed),
  );

  const winRateDelta = Number(
    (resultB.winRateF1 - resultA.winRateF1).toFixed(4),
  );

  let verdict: string;
  if (Math.abs(winRateDelta) < 0.01) {
    verdict = `Negligible change: f1 win rate moved by ${(winRateDelta * 100).toFixed(2)}%.`;
  } else if (winRateDelta > 0) {
    verdict = `Config "${b.label}" favors f1: win rate up ${(winRateDelta * 100).toFixed(2)}% vs "${a.label}".`;
  } else {
    verdict = `Config "${b.label}" favors f2: f1 win rate down ${(Math.abs(winRateDelta) * 100).toFixed(2)}% vs "${a.label}".`;
  }

  return {
    iterations,
    seed: baseSeed,
    a: { label: a.label, result: resultA },
    b: { label: b.label, result: resultB },
    diff: {
      winRateF1: winRateDelta,
      f1Wins: resultB.f1Wins - resultA.f1Wins,
      f2Wins: resultB.f2Wins - resultA.f2Wins,
      draws: resultB.draws - resultA.draws,
      avgRounds: Number((resultB.avgRounds - resultA.avgRounds).toFixed(2)),
    },
    verdict,
  };
}
