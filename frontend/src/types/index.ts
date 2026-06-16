// Type definitions mirroring the FastAPI backend's request/response shapes
// (src/main.py + the TypeScript simulators under src/simulators/*.ts).

// --------------------------------------------------------------------------- //
// Shared inputs
// --------------------------------------------------------------------------- //
export interface Fighter {
  name: string;
  hp: number;
  attack: number;
  defense: number;
  critRate: number;
  dodgeRate: number;
}

export type SimulatorKind =
  | "combat"
  | "monte-carlo"
  | "loot"
  | "xp"
  | "economy"
  | "balance";

// --------------------------------------------------------------------------- //
// Combat — POST /simulate/combat (resolves a single round)
// --------------------------------------------------------------------------- //
export interface CombatRequest {
  attacker: Fighter;
  defender: Fighter;
  seed?: number | null;
}

export interface RoundDetail {
  log: string;
  attacker: string;
  defender: string;
  dodged: boolean;
  crit: boolean;
  damage: number;
  defenderHp: number;
}

export interface CombatResult {
  result: string;
  detail: RoundDetail;
  defenderHp: number;
  seed: number;
}

// --------------------------------------------------------------------------- //
// Monte Carlo — POST /simulate/monte-carlo (snake_case wire contract)
// --------------------------------------------------------------------------- //
export interface MonteCarloRequest {
  f1: Fighter;
  f2: Fighter;
  iterations: number;
  seed?: number | null;
}

export interface MonteCarloResult {
  f1_wins: number;
  f2_wins: number;
  draws: number;
  win_rate_f1: number;
  iterations: number;
  avg_rounds: number;
  seed: number;
}

// --------------------------------------------------------------------------- //
// Loot — POST /simulate/loot
// --------------------------------------------------------------------------- //
export interface LootItem {
  id: string;
  chance: number;
}

export interface LootRequest {
  table: LootItem[];
  rolls: number;
  seed?: number | null;
}

export interface LootDistribution {
  rolls: number;
  counts: Record<string, number>;
  rates: Record<string, number>;
  seed: number;
}

// rolls > 1 returns { distribution, seed }; rolls === 1 returns { result, seed }.
export interface LootResult {
  distribution?: LootDistribution;
  result?: string | null;
  seed: number;
}

// --------------------------------------------------------------------------- //
// XP — POST /simulate/xp
// --------------------------------------------------------------------------- //
export interface XpRequest {
  level: number;
  base?: number;
  exponent?: number;
  max_level?: number;
}

export interface XpCurvePoint {
  level: number;
  threshold: number;
  delta: number;
}

export interface XpResult {
  level: number;
  threshold: number;
  curve?: XpCurvePoint[];
}

// --------------------------------------------------------------------------- //
// Economy — POST /simulate/economy
// --------------------------------------------------------------------------- //
export interface EconomyConfig {
  players: number;
  startingGold: number;
  goldPerRound: number;
  flatSinkPerRound: number;
  taxRate: number;
  volatility?: number;
  goodsSupply?: number;
}

export interface EconomyRequest {
  config: EconomyConfig;
  rounds: number;
  seed?: number | null;
}

export interface EconomyRound {
  round: number;
  moneySupply: number;
  avgWealth: number;
  minted: number;
  burned: number;
  priceIndex: number;
  inflation: number;
}

export interface EconomyResult {
  rounds: EconomyRound[];
  finalMoneySupply: number;
  finalPriceIndex: number;
  totalInflation: number;
  netFlow: number;
  seed: number;
}

// --------------------------------------------------------------------------- //
// Balance compare — POST /balance/compare
// --------------------------------------------------------------------------- //
export interface BalanceSide {
  label: string;
  f1: Fighter;
  f2: Fighter;
}

export interface BalanceCompareRequest {
  a: BalanceSide;
  b: BalanceSide;
  iterations: number;
  seed?: number | null;
}

// The balance harness returns the raw TypeScript MonteCarloResult (camelCase),
// unlike the snake_case wire contract of POST /simulate/monte-carlo.
export interface MonteCarloResultCamel {
  f1Wins: number;
  f2Wins: number;
  draws: number;
  winRateF1: number;
  iterations: number;
  avgRounds: number;
  seed: number;
}

export interface BalanceComparison {
  iterations: number;
  seed: number;
  a: { label: string; result: MonteCarloResultCamel };
  b: { label: string; result: MonteCarloResultCamel };
  diff: {
    winRateF1: number;
    f1Wins: number;
    f2Wins: number;
    draws: number;
    avgRounds: number;
  };
  verdict: string;
}

// --------------------------------------------------------------------------- //
// Presets + config import/export
// --------------------------------------------------------------------------- //
export interface PresetSummary {
  name: string;
  kind: string;
  description: string;
}

export interface Preset {
  name: string;
  kind: string;
  description: string;
  params: Record<string, unknown>;
}

export interface PresetListResponse {
  presets: PresetSummary[];
}

export interface PresetSaveResponse {
  status: string;
  preset: Preset;
}

export interface ConfigImportResponse {
  status: string;
  config: Preset;
}

// --------------------------------------------------------------------------- //
// Run history — GET /runs
// --------------------------------------------------------------------------- //
export interface RunRecord {
  id?: string;
  kind: string;
  summary: Record<string, unknown>;
  iterations?: number | null;
  created_at?: string;
  [key: string]: unknown;
}

export interface RunListResponse {
  runs: RunRecord[];
}

// --------------------------------------------------------------------------- //
// Health — GET /health
// --------------------------------------------------------------------------- //
export interface HealthCheck {
  status: string;
  version?: string;
  uptime_seconds?: number;
  [key: string]: unknown;
}
