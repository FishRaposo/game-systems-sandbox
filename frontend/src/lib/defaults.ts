import type {
  BalanceCompareRequest,
  CombatRequest,
  EconomyRequest,
  Fighter,
  LootRequest,
  MonteCarloRequest,
  XpRequest,
} from "@/types";

export const warrior: Fighter = {
  name: "Warrior",
  hp: 200,
  attack: 25,
  defense: 8,
  critRate: 0.1,
  dodgeRate: 0.05,
};

export const rogue: Fighter = {
  name: "Rogue",
  hp: 120,
  attack: 35,
  defense: 2,
  critRate: 0.3,
  dodgeRate: 0.2,
};

export const defaultCombat: CombatRequest = {
  attacker: { ...warrior },
  defender: { ...rogue },
  seed: 42,
};

export const defaultMonteCarlo: MonteCarloRequest = {
  f1: { ...warrior },
  f2: { ...rogue },
  iterations: 1000,
  seed: 42,
};

export const defaultLoot: LootRequest = {
  table: [
    { id: "gold_coin", chance: 0.5 },
    { id: "iron_sword", chance: 0.25 },
    { id: "health_potion", chance: 0.1 },
    { id: "rare_shield", chance: 0.05 },
    { id: "legendary_orb", chance: 0.01 },
  ],
  rolls: 1000,
  seed: 42,
};

export const defaultXp: XpRequest = {
  level: 10,
  base: 100,
  exponent: 1.5,
  max_level: 50,
};

export const defaultEconomy: EconomyRequest = {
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
};

export const defaultBalance: BalanceCompareRequest = {
  a: {
    label: "Baseline",
    f1: { ...warrior },
    f2: { ...rogue },
  },
  b: {
    label: "Buffed Rogue",
    f1: { ...warrior },
    f2: { ...rogue, critRate: 0.45 },
  },
  iterations: 1000,
  seed: 42,
};
