/**
 * End-to-end demo of every simulator in the sandbox.
 *
 * Runs fully offline and deterministically (fixed seeds) so the output is the
 * same every time — handy for screenshots, docs, and golden comparisons.
 *
 *   npx tsx examples/run_demo.ts
 */
import { simulateRound, Fighter } from "../src/simulators/combat";
import { runBattleSimulation } from "../src/simulators/monte_carlo";
import { rollLootMany, LootItem } from "../src/simulators/loot";
import { buildXpCurve } from "../src/simulators/xp";
import { simulateEconomy, EconomyConfig } from "../src/simulators/economy";
import { compareBalance } from "../src/simulators/balance";
import { createRng } from "../src/simulators/rng";

const SEED = 42;
const line = (s = "") => console.log(s);
const header = (s: string) => line(`\n=== ${s} ===`);

const warrior: Fighter = {
  name: "Warrior",
  hp: 200,
  attack: 25,
  defense: 8,
  critRate: 0.1,
  dodgeRate: 0.05,
};
const rogue: Fighter = {
  name: "Rogue",
  hp: 120,
  attack: 35,
  defense: 2,
  critRate: 0.3,
  dodgeRate: 0.2,
};

line("######## RPG Game Systems Sandbox — Demo ########");

// 1. Combat — a few deterministic rounds.
header("1. Combat rounds (Warrior vs Rogue)");
{
  const a = { ...warrior };
  const d = { ...rogue };
  const rng = createRng(SEED);
  for (let i = 0; i < 5; i++) {
    line(" " + simulateRound(a, d, rng).log);
    if (d.hp <= 0) break;
  }
}

// 2. Loot distribution.
header("2. Loot table (1000 rolls)");
{
  const table: LootItem[] = [
    { id: "gold_coin", chance: 0.5 },
    { id: "iron_sword", chance: 0.25 },
    { id: "health_potion", chance: 0.1 },
    { id: "rare_shield", chance: 0.05 },
    { id: "legendary_orb", chance: 0.01 },
  ];
  const dist = rollLootMany(table, 1000, createRng(SEED));
  for (const [id, rate] of Object.entries(dist.rates)) {
    line(`  ${id.padEnd(16)} ${(rate * 100).toFixed(1)}%`);
  }
}

// 3. XP curve.
header("3. XP curve (levels 1-10)");
{
  for (const p of buildXpCurve(10)) {
    line(`  Level ${String(p.level).padStart(2)} -> ${String(p.threshold).padStart(6)} XP  (+${p.delta})`);
  }
}

// 4. Monte Carlo.
header("4. Monte Carlo (1000 fights, Warrior vs Rogue)");
{
  const mc = runBattleSimulation(warrior, rogue, 1000, createRng(SEED));
  line(`  Warrior wins: ${mc.f1Wins}`);
  line(`  Rogue wins:   ${mc.f2Wins}`);
  line(`  Draws:        ${mc.draws}`);
  line(`  Win rate f1:  ${(mc.winRateF1 * 100).toFixed(1)}%`);
  line(`  Avg rounds:   ${mc.avgRounds.toFixed(1)}`);
}

// 5. Economy.
header("5. Economy (50 rounds, inflationary)");
{
  const config: EconomyConfig = {
    players: 100,
    startingGold: 500,
    goldPerRound: 120,
    flatSinkPerRound: 40,
    taxRate: 0.01,
    volatility: 0.05,
    goodsSupply: 10000,
  };
  const econ = simulateEconomy(config, 50, createRng(SEED));
  line(`  Start price index: ${econ.rounds[0].priceIndex}`);
  line(`  Final price index: ${econ.finalPriceIndex}`);
  line(`  Total inflation:   ${(econ.totalInflation * 100).toFixed(1)}%`);
  line(`  Net gold flow:     ${econ.netFlow}`);
}

// 6. Balance comparison.
header("6. Balance compare (baseline vs warrior +15 attack)");
{
  const cmp = compareBalance(
    { label: "baseline", f1: warrior, f2: rogue },
    { label: "warrior_buff", f1: { ...warrior, attack: 40 }, f2: rogue },
    1000,
    SEED,
  );
  line(`  Baseline f1 win rate: ${(cmp.a.result.winRateF1 * 100).toFixed(1)}%`);
  line(`  Buffed   f1 win rate: ${(cmp.b.result.winRateF1 * 100).toFixed(1)}%`);
  line(`  Delta:                ${(cmp.diff.winRateF1 * 100).toFixed(2)}%`);
  line(`  ${cmp.verdict}`);
}

line("\n######## Demo complete ########");
