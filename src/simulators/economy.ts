import { createRng, Rng } from "./rng";

/**
 * Virtual-economy simulator.
 *
 * Game economies live or die on the balance between gold *sources* (money minted
 * into the world: quest rewards, monster drops) and gold *sinks* (money removed:
 * repairs, vendor purchases, auction-house taxes). When sources outpace sinks the
 * money supply grows faster than the goods players chase, and prices inflate —
 * the classic MMO "mudflation" problem.
 *
 * Each round we:
 *   1. Mint gold into the population from sources (scaled by player count).
 *   2. Burn gold via sinks, including a sink that scales with current wealth
 *      (e.g. percentage auction tax) so richer economies self-correct a little.
 *   3. Recompute a price index from the money supply relative to a fixed basket
 *      of goods, using the quantity theory of money (prices track money/goods).
 *
 * Deterministic given a seed so balance comparisons are reproducible.
 */

export interface EconomyConfig {
  /** Number of active players sharing the economy. */
  players: number;
  /** Starting gold per player. */
  startingGold: number;
  /** Gold minted per player per round (quests, drops). */
  goldPerRound: number;
  /** Flat gold removed per player per round (repairs, consumables). */
  flatSinkPerRound: number;
  /**
   * Fraction of each player's wealth removed per round (auction tax, upkeep).
   * 0.0 disables the wealth-proportional sink.
   */
  taxRate: number;
  /** +/- random jitter applied to sources/sinks each round, as a fraction. */
  volatility?: number;
  /**
   * Fixed quantity of tradeable goods backing the currency. Prices are computed
   * as moneySupply / goodsSupply, so a larger goods pool dampens inflation.
   */
  goodsSupply?: number;
}

export interface EconomyRound {
  round: number;
  moneySupply: number;
  avgWealth: number;
  minted: number;
  burned: number;
  priceIndex: number;
  /** Round-over-round inflation as a fraction (0.02 = 2%). */
  inflation: number;
}

export interface EconomyResult {
  rounds: EconomyRound[];
  finalMoneySupply: number;
  finalPriceIndex: number;
  /** Total inflation across the whole run, as a fraction. */
  totalInflation: number;
  /** Net gold flow (minted - burned) across the run; >0 means inflationary. */
  netFlow: number;
  seed: number;
}

function jitter(value: number, volatility: number, rng: Rng): number {
  if (volatility <= 0) return value;
  const factor = 1 + (rng.next() * 2 - 1) * volatility;
  return value * factor;
}

export function simulateEconomy(
  config: EconomyConfig,
  rounds: number,
  rng: Rng = createRng(),
): EconomyResult {
  const players = Math.max(1, config.players);
  const volatility = config.volatility ?? 0;
  const goodsSupply = Math.max(1, config.goodsSupply ?? players * 100);

  let moneySupply = config.startingGold * players;
  const basePriceIndex = moneySupply / goodsSupply;
  let prevPriceIndex = basePriceIndex;

  const history: EconomyRound[] = [];
  let totalMinted = 0;
  let totalBurned = 0;

  for (let r = 1; r <= rounds; r++) {
    const minted = jitter(config.goldPerRound * players, volatility, rng);

    const flatSink = jitter(config.flatSinkPerRound * players, volatility, rng);
    const taxSink = moneySupply * Math.max(0, config.taxRate);
    // Can't burn more gold than exists in the economy.
    const burned = Math.min(moneySupply + minted, flatSink + taxSink);

    moneySupply = Math.max(0, moneySupply + minted - burned);
    totalMinted += minted;
    totalBurned += burned;

    const priceIndex = moneySupply / goodsSupply;
    const inflation =
      prevPriceIndex > 0 ? (priceIndex - prevPriceIndex) / prevPriceIndex : 0;

    history.push({
      round: r,
      moneySupply: Math.round(moneySupply),
      avgWealth: Math.round(moneySupply / players),
      minted: Math.round(minted),
      burned: Math.round(burned),
      priceIndex: Number(priceIndex.toFixed(4)),
      inflation: Number(inflation.toFixed(4)),
    });

    prevPriceIndex = priceIndex;
  }

  const finalPriceIndex = history.length
    ? history[history.length - 1].priceIndex
    : basePriceIndex;
  const totalInflation =
    basePriceIndex > 0 ? (finalPriceIndex - basePriceIndex) / basePriceIndex : 0;

  return {
    rounds: history,
    finalMoneySupply: Math.round(moneySupply),
    finalPriceIndex: Number(finalPriceIndex.toFixed(4)),
    totalInflation: Number(totalInflation.toFixed(4)),
    netFlow: Math.round(totalMinted - totalBurned),
    seed: rng.seed,
  };
}
