// Typed API client for the Game Systems Sandbox FastAPI backend.
//
// Design: "live-first with demo fallback".
//   - Every call hits the real API at NEXT_PUBLIC_API_URL first.
//   - On a *connection* failure (backend down / network error / DNS), we fall
//     back to bundled in-browser simulators and flag the result `demo: true`,
//     so the UI can show a visible "Demo mode" badge.
//   - A real HTTP 4xx/5xx is NOT masked: it throws an ApiError so the view can
//     render a proper error state. We never pretend a 422 succeeded.
//
// Each method returns an `ApiResult<T>` carrying both the payload and whether it
// came from the live backend or the demo fallback.

import type {
  BalanceCompareRequest,
  BalanceComparison,
  CombatRequest,
  CombatResult,
  ConfigImportResponse,
  EconomyRequest,
  EconomyResult,
  HealthCheck,
  LootRequest,
  LootResult,
  MonteCarloRequest,
  MonteCarloResult,
  Preset,
  PresetListResponse,
  PresetSaveResponse,
  RunListResponse,
  XpRequest,
  XpResult,
} from "@/types";
import {
  mockBalanceCompare,
  mockCombat,
  mockEconomy,
  mockGetPreset,
  mockLoot,
  mockMonteCarlo,
  mockPresetSummaries,
  mockXp,
  MOCK_RUNS,
} from "@/lib/mockData";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/** Raised for real HTTP error responses (4xx/5xx) — surfaced, never masked. */
export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/** A response plus its provenance (live backend vs. demo fallback). */
export interface ApiResult<T> {
  data: T;
  demo: boolean;
}

class ApiConnectionError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiConnectionError";
  }
}

function isConnectionError(err: unknown): boolean {
  return err instanceof ApiConnectionError;
}

async function fetchResponse(path: string, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(`${API_BASE}${path}`, {
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
      ...init,
    });
  } catch (err) {
    // Browser fetch uses TypeError for network/DNS/connection failures. AbortError
    // and unexpected client exceptions must remain visible to callers.
    if (err instanceof TypeError) {
      throw new ApiConnectionError(err.message);
    }
    throw err;
  }
}

async function httpJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetchResponse(path, init);
  if (!res.ok) {
    const body = await res
      .json()
      .catch(() => ({ detail: res.statusText }));
    const detail =
      typeof body?.detail === "string"
        ? body.detail
        : JSON.stringify(body?.detail ?? body);
    throw new ApiError(detail || `API error: ${res.status}`, res.status);
  }
  return res.json() as Promise<T>;
}

async function httpText(path: string, init?: RequestInit): Promise<string> {
  const res = await fetchResponse(path, init);
  if (!res.ok) {
    const body = await res.text().catch(() => res.statusText);
    throw new ApiError(body || `API error: ${res.status}`, res.status);
  }
  return res.text();
}

/**
 * Run a live call; on a *connection* error, fall back to a demo producer.
 * Real HTTP errors (ApiError) re-throw so the caller can render an error state.
 */
async function withFallback<T>(
  live: () => Promise<T>,
  demo: () => T
): Promise<ApiResult<T>> {
  try {
    const data = await live();
    return { data, demo: false };
  } catch (err) {
    if (isConnectionError(err)) {
      return { data: demo(), demo: true };
    }
    throw err;
  }
}

class ApiClient {
  // --- Simulators --------------------------------------------------------- //
  combat(req: CombatRequest): Promise<ApiResult<CombatResult>> {
    return withFallback(
      () =>
        httpJson<CombatResult>("/simulate/combat", {
          method: "POST",
          body: JSON.stringify(req),
        }),
      () => mockCombat(req)
    );
  }

  monteCarlo(req: MonteCarloRequest): Promise<ApiResult<MonteCarloResult>> {
    return withFallback(
      () =>
        httpJson<MonteCarloResult>("/simulate/monte-carlo", {
          method: "POST",
          body: JSON.stringify(req),
        }),
      () => mockMonteCarlo(req)
    );
  }

  loot(req: LootRequest): Promise<ApiResult<LootResult>> {
    return withFallback(
      () =>
        httpJson<LootResult>("/simulate/loot", {
          method: "POST",
          body: JSON.stringify(req),
        }),
      () => mockLoot(req)
    );
  }

  xp(req: XpRequest): Promise<ApiResult<XpResult>> {
    return withFallback(
      () =>
        httpJson<XpResult>("/simulate/xp", {
          method: "POST",
          body: JSON.stringify(req),
        }),
      () => mockXp(req)
    );
  }

  economy(req: EconomyRequest): Promise<ApiResult<EconomyResult>> {
    return withFallback(
      () =>
        httpJson<EconomyResult>("/simulate/economy", {
          method: "POST",
          body: JSON.stringify(req),
        }),
      () => mockEconomy(req)
    );
  }

  balanceCompare(
    req: BalanceCompareRequest
  ): Promise<ApiResult<BalanceComparison>> {
    return withFallback(
      () =>
        httpJson<BalanceComparison>("/balance/compare", {
          method: "POST",
          body: JSON.stringify(req),
        }),
      () => mockBalanceCompare(req)
    );
  }

  // --- Presets ------------------------------------------------------------ //
  listPresets(): Promise<ApiResult<PresetListResponse>> {
    return withFallback(
      () => httpJson<PresetListResponse>("/presets"),
      () => ({ presets: mockPresetSummaries() })
    );
  }

  getPreset(name: string): Promise<ApiResult<Preset>> {
    return withFallback(
      () => httpJson<Preset>(`/presets/${encodeURIComponent(name)}`),
      () => {
        const found = mockGetPreset(name);
        if (!found) throw new ApiError(`Preset '${name}' not found`, 404);
        return found;
      }
    );
  }

  savePreset(preset: Preset): Promise<ApiResult<PresetSaveResponse>> {
    return withFallback(
      () =>
        httpJson<PresetSaveResponse>("/presets", {
          method: "POST",
          body: JSON.stringify(preset),
        }),
      // Demo writes are not persisted; echo back the normalized preset.
      () => ({ status: "saved", preset })
    );
  }

  // --- Config import / export -------------------------------------------- //
  importConfig(config: Record<string, unknown>): Promise<ApiResult<ConfigImportResponse>> {
    return withFallback(
      () =>
        httpJson<ConfigImportResponse>("/config/import", {
          method: "POST",
          body: JSON.stringify({ config }),
        }),
      () => ({ status: "valid", config: config as unknown as Preset })
    );
  }

  exportConfig(config: Record<string, unknown>): Promise<ApiResult<string>> {
    return withFallback(
      () =>
        httpText("/config/export", {
          method: "POST",
          body: JSON.stringify({ config }),
        }),
      () => JSON.stringify(config, null, 2)
    );
  }

  // --- Run history -------------------------------------------------------- //
  listRuns(limit = 50): Promise<ApiResult<RunListResponse>> {
    return withFallback(
      () => httpJson<RunListResponse>(`/runs?limit=${limit}`),
      () => ({ runs: MOCK_RUNS.slice(0, limit) })
    );
  }

  // --- Health ------------------------------------------------------------- //
  health(): Promise<ApiResult<HealthCheck>> {
    return withFallback(
      () => httpJson<HealthCheck>("/health"),
      () => ({ status: "demo", version: "demo", uptime_seconds: 0 })
    );
  }
}

export const apiClient = new ApiClient();
