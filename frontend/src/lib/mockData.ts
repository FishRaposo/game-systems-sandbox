// Bundled demo data + in-browser simulators.
//
// Demo mode makes EVERY view fully explorable with no backend running. Rather
// than ship a single frozen JSON blob per simulator, we re-implement the core
// math here (a faithful port of src/simulators/*.ts) so the demo responds to
// the user's actual inputs — sliders move the charts, seeds are reproducible.
//
// These functions are pure and deterministic given a seed, matching the
// backend's mulberry32-style RNG closely enough for a believable demo.

import type {
  BalanceCompareRequest,
  BalanceComparison,
  CombatRequest,
  CombatResult,
  EconomyRequest,
  EconomyResult,
  EconomyRound,
  Fighter,
  LootRequest,
  LootResult,
  MonteCarloRequest,
  MonteCarloResult,
  MonteCarloResultCamel,
  Preset,
  PresetSummary,
  RunRecord,
  XpRequest,
  XpResult,
} from "@/types";

// --------------------------------------------------------------------------- //
// Deterministic RNG (mulberry32) — mirrors src/simulators/rng.ts behavior.
// --------------------------------------------------------------------------- //
export interface Rng {
  next(): number;
  seed: number;
}

export function createRng(seed?: number | null): Rng {
  const resolved =
    seed === undefined || seed === null
      ? Math.floor(Math.random() * 2 ** 31)
      : seed >>> 0;
  let state = resolved;
  return {
    seed: resolved,
    next() {
      state |= 0;
      state = (state + 0x6d2b79f5) | 0;
      let t = Math.imul(state ^ (state >>> 15), 1 | state);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    },
  };
}

// --------------------------------------------------------------------------- //
// Combat (single round)
// --------------------------------------------------------------------------- //
function simulateRound(
  attacker: Fighter,
  defender: Fighter,
  rng: Rng
): CombatResult["detail"] {
  if (rng.next() < defender.dodgeRate) {
    return {
      log: `${defender.name} dodged the attack from ${attacker.name}!`,
      attacker: attacker.name,
      defender: defender.name,
      dodged: true,
      crit: false,
      damage: 0,
      defenderHp: defender.hp,
    };
  }
  const isCrit = rng.next() < attacker.critRate;
  const defense = defender.defense ?? 0;
  let damage = attacker.attack - defense;
  damage = attacker.attack > 0 ? Math.max(1, damage) : 0;
  if (isCrit) damage *= 2;
  const defenderHp = Math.max(0, defender.hp - damage);
  return {
    log: `${attacker.name} hit ${defender.name} for ${damage} damage (Crit: ${isCrit}). ${defender.name} HP left: ${defenderHp}`,
    attacker: attacker.name,
    defender: defender.name,
    dodged: false,
    crit: isCrit,
    damage,
    defenderHp,
  };
}

export function mockCombat(req: CombatRequest): CombatResult {
  const rng = createRng(req.seed);
  const detail = simulateRound(
    { ...req.attacker },
    { ...req.defender },
    rng
  );
  return {
    result: detail.log,
    detail,
    defenderHp: detail.defenderHp,
    seed: rng.seed,
  };
}

// --------------------------------------------------------------------------- //
// Monte Carlo
// --------------------------------------------------------------------------- //
const MAX_ROUNDS = 1000;

export function mockMonteCarlo(req: MonteCarloRequest): MonteCarloResult {
  const rng = createRng(req.seed);
  let f1Wins = 0;
  let f2Wins = 0;
  let draws = 0;
  let totalRounds = 0;
  // Cap demo work so very large iteration counts stay responsive in the browser.
  const iterations = Math.min(req.iterations, 5000);

  for (let i = 0; i < iterations; i++) {
    const a = { ...req.f1 };
    const b = { ...req.f2 };
    let rounds = 0;
    while (a.hp > 0 && b.hp > 0 && rounds < MAX_ROUNDS) {
      b.hp = simulateRound(a, b, rng).defenderHp;
      if (b.hp <= 0) {
        rounds++;
        break;
      }
      a.hp = simulateRound(b, a, rng).defenderHp;
      rounds++;
    }
    totalRounds += rounds;
    if (a.hp > 0 && b.hp <= 0) f1Wins++;
    else if (b.hp > 0 && a.hp <= 0) f2Wins++;
    else draws++;
  }
  const decided = f1Wins + f2Wins;
  return {
    f1_wins: f1Wins,
    f2_wins: f2Wins,
    draws,
    win_rate_f1: decided > 0 ? f1Wins / decided : 0,
    iterations,
    avg_rounds: iterations > 0 ? totalRounds / iterations : 0,
    seed: rng.seed,
  };
}

// --------------------------------------------------------------------------- //
// Loot
// --------------------------------------------------------------------------- //
export function mockLoot(req: LootRequest): LootResult {
  const rng = createRng(req.seed);
  const rolls = Math.min(req.rolls, 200000);
  const counts: Record<string, number> = {};
  for (const item of req.table) counts[item.id] = 0;
  counts.__none__ = 0;

  for (let i = 0; i < rolls; i++) {
    const roll = rng.next();
    let accumulated = 0;
    let hit: string | null = null;
    for (const item of req.table) {
      accumulated += item.chance;
      if (roll < accumulated) {
        hit = item.id;
        break;
      }
    }
    const key = hit ?? "__none__";
    counts[key] = (counts[key] ?? 0) + 1;
  }
  const rates: Record<string, number> = {};
  for (const [key, value] of Object.entries(counts)) {
    rates[key] = rolls > 0 ? value / rolls : 0;
  }
  return { distribution: { rolls, counts, rates, seed: rng.seed }, seed: rng.seed };
}

// --------------------------------------------------------------------------- //
// XP
// --------------------------------------------------------------------------- //
export function mockXp(req: XpRequest): XpResult {
  const base = req.base ?? 100;
  const exponent = req.exponent ?? 1.5;
  const threshold = Math.round(base * Math.pow(req.level, exponent));
  const payload: XpResult = { level: req.level, threshold };
  if (typeof req.max_level === "number") {
    const curve = [];
    let previous = 0;
    for (let level = 1; level <= req.max_level; level++) {
      const t = Math.round(base * Math.pow(level, exponent));
      curve.push({ level, threshold: t, delta: t - previous });
      previous = t;
    }
    payload.curve = curve;
  }
  return payload;
}

// --------------------------------------------------------------------------- //
// Economy
// --------------------------------------------------------------------------- //
export function mockEconomy(req: EconomyRequest): EconomyResult {
  const rng = createRng(req.seed);
  const c = req.config;
  const players = Math.max(1, c.players);
  const volatility = c.volatility ?? 0;
  const goodsSupply = Math.max(1, c.goodsSupply ?? players * 100);

  const jitter = (value: number) => {
    if (volatility <= 0) return value;
    return value * (1 + (rng.next() * 2 - 1) * volatility);
  };

  let moneySupply = c.startingGold * players;
  const basePriceIndex = moneySupply / goodsSupply;
  let prevPriceIndex = basePriceIndex;
  const history: EconomyRound[] = [];
  let totalMinted = 0;
  let totalBurned = 0;

  for (let r = 1; r <= req.rounds; r++) {
    const minted = jitter(c.goldPerRound * players);
    const flatSink = jitter(c.flatSinkPerRound * players);
    const taxSink = moneySupply * Math.max(0, c.taxRate);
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

// --------------------------------------------------------------------------- //
// Balance compare
// --------------------------------------------------------------------------- //
export function mockBalanceCompare(
  req: BalanceCompareRequest
): BalanceComparison {
  const baseSeed = createRng(req.seed).seed;
  const resultA = mockMonteCarlo({
    f1: req.a.f1,
    f2: req.a.f2,
    iterations: req.iterations,
    seed: baseSeed,
  });
  const resultB = mockMonteCarlo({
    f1: req.b.f1,
    f2: req.b.f2,
    iterations: req.iterations,
    seed: baseSeed,
  });
  const winRateDelta = Number(
    (resultB.win_rate_f1 - resultA.win_rate_f1).toFixed(4)
  );
  let verdict: string;
  if (Math.abs(winRateDelta) < 0.01) {
    verdict = `Negligible change: f1 win rate moved by ${(winRateDelta * 100).toFixed(2)}%.`;
  } else if (winRateDelta > 0) {
    verdict = `Config "${req.b.label}" favors f1: win rate up ${(winRateDelta * 100).toFixed(2)}% vs "${req.a.label}".`;
  } else {
    verdict = `Config "${req.b.label}" favors f2: f1 win rate down ${(Math.abs(winRateDelta) * 100).toFixed(2)}% vs "${req.a.label}".`;
  }
  // Backend's MonteCarloResult exposes camelCase fields inside the balance
  // payload (a/b.result), unlike the snake_case wire for /simulate/monte-carlo.
  const toCamel = (r: MonteCarloResult): MonteCarloResultCamel => ({
    f1Wins: r.f1_wins,
    f2Wins: r.f2_wins,
    draws: r.draws,
    winRateF1: r.win_rate_f1,
    iterations: r.iterations,
    avgRounds: r.avg_rounds,
    seed: r.seed,
  });
  return {
    iterations: req.iterations,
    seed: baseSeed,
    a: { label: req.a.label, result: toCamel(resultA) },
    b: { label: req.b.label, result: toCamel(resultB) },
    diff: {
      winRateF1: winRateDelta,
      f1Wins: resultB.f1_wins - resultA.f1_wins,
      f2Wins: resultB.f2_wins - resultA.f2_wins,
      draws: resultB.draws - resultA.draws,
      avgRounds: Number((resultB.avg_rounds - resultA.avg_rounds).toFixed(2)),
    },
    verdict,
  };
}

// --------------------------------------------------------------------------- //
// Presets (bundled — mirror configs/*.json from the backend repo)
// --------------------------------------------------------------------------- //
export const MOCK_PRESETS: Preset[] = [
  {
    name: "warrior_vs_rogue",
    kind: "combat",
    description:
      "Classic bruiser vs glass-cannon matchup. High-HP warrior trades blows with a high-crit, evasive rogue.",
    params: {
      f1: { name: "Warrior", hp: 200, attack: 25, defense: 8, critRate: 0.1, dodgeRate: 0.05 },
      f2: { name: "Rogue", hp: 120, attack: 35, defense: 2, critRate: 0.3, dodgeRate: 0.2 },
      iterations: 1000,
      seed: 42,
    },
  },
  {
    name: "boss_raid",
    kind: "combat",
    description:
      "A lone hero against a damage-sponge boss. Tests whether sustained DPS can out-pace a huge HP pool.",
    params: {
      f1: { name: "Hero", hp: 300, attack: 45, defense: 15, critRate: 0.2, dodgeRate: 0.1 },
      f2: { name: "Dragon", hp: 800, attack: 60, defense: 20, critRate: 0.15, dodgeRate: 0.0 },
      iterations: 1000,
      seed: 7,
    },
  },
  {
    name: "common_loot_table",
    kind: "loot",
    description:
      "Standard mob drop table with a 9% no-drop gap. Legendary orb is a 1-in-100 chase item.",
    params: {
      table: [
        { id: "gold_coin", chance: 0.5 },
        { id: "iron_sword", chance: 0.25 },
        { id: "health_potion", chance: 0.1 },
        { id: "rare_shield", chance: 0.05 },
        { id: "legendary_orb", chance: 0.01 },
      ],
      rolls: 1000,
      seed: 42,
    },
  },
  {
    name: "standard_xp_curve",
    kind: "xp",
    description:
      "Classic 100 * level^1.5 progression curve. Level 1 costs 100 XP; level 50 reaches 35,355.",
    params: { level: 10, base: 100, exponent: 1.5, max_level: 50 },
  },
  {
    name: "balanced_economy",
    kind: "economy",
    description:
      "A well-tuned sink/source balance: a 4% wealth tax plus flat repairs absorb the gold minted each round.",
    params: {
      config: {
        players: 100,
        startingGold: 500,
        goldPerRound: 120,
        flatSinkPerRound: 80,
        taxRate: 0.04,
        volatility: 0.05,
        goodsSupply: 10000,
      },
      rounds: 50,
      seed: 42,
    },
  },
  {
    name: "inflationary_economy",
    kind: "economy",
    description:
      "A mudflation scenario: gold sources outpace sinks with only a small 1% wealth tax. Watch prices climb.",
    params: {
      config: {
        players: 100,
        startingGold: 500,
        goldPerRound: 120,
        flatSinkPerRound: 40,
        taxRate: 0.01,
        volatility: 0.05,
        goodsSupply: 10000,
      },
      rounds: 50,
      seed: 42,
    },
  },
];

export function mockPresetSummaries(): PresetSummary[] {
  return MOCK_PRESETS.map((p) => ({
    name: p.name,
    kind: p.kind,
    description: p.description,
  })).sort((a, b) => a.name.localeCompare(b.name));
}

export function mockGetPreset(name: string): Preset | undefined {
  return MOCK_PRESETS.find((p) => p.name === name);
}

// --------------------------------------------------------------------------- //
// Run history
// --------------------------------------------------------------------------- //
export const MOCK_RUNS: RunRecord[] = [
  {
    id: "demo-run-1",
    kind: "monte-carlo",
    summary: { iterations: 1000, win_rate_f1: 0.62, f1: "Warrior", f2: "Rogue" },
    iterations: 1000,
    created_at: "2026-06-15T09:12:00Z",
  },
  {
    id: "demo-run-2",
    kind: "economy",
    summary: { rounds: 50, total_inflation: 0.41, net_flow: 320000 },
    iterations: null,
    created_at: "2026-06-15T09:05:00Z",
  },
  {
    id: "demo-run-3",
    kind: "balance",
    summary: { iterations: 1000, a: "Baseline", b: "Buffed Rogue", win_rate_delta: -0.08 },
    iterations: 1000,
    created_at: "2026-06-15T08:58:00Z",
  },
  {
    id: "demo-run-4",
    kind: "monte-carlo",
    summary: { iterations: 2000, win_rate_f1: 0.34, f1: "Hero", f2: "Dragon" },
    iterations: 2000,
    created_at: "2026-06-15T08:40:00Z",
  },
];
