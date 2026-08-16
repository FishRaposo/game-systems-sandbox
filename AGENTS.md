# AGENTS.md — Game Systems Sandbox

## What This Is

A hybrid RPG mechanics simulator and balancing developer utility. The simulation
math lives in **TypeScript** (`src/simulators/`); a **Python FastAPI** service
bridges to it, adds presets, config import/export, a local telemetry-publisher
protocol, optional persistence, a default offline task registry, and optional
Celery execution through the `workers` extra. A shipped
**Next.js** dashboard uses the API when available and deterministic local demo data
otherwise. The default path is offline: no keys, external DB, broker, or network.

## Architecture & Layout

- **TypeScript engine** (`src/simulators/`): `rng.ts` (seeded PRNG) + `combat.ts`,
  `loot.ts`, `xp.ts`, `monte_carlo.ts`, `economy.ts`, `balance.ts`, each paired
  with a `*_runner.ts` JSON-in/JSON-out entry point.
- **Python API** (`src/`): `main.py` (FastAPI + endpoints), `bridge.py` (subprocess
  bridge), `presets.py`, `telemetry.py`, `db.py` (probe + in-memory fallback),
  `models.py`, `worker.py` (Celery), `runtime.py` (local protocols/adapters),
  `config.py`.
- **Dashboard** (`frontend/`): Next.js/React/Recharts views for all simulators,
  balance comparison, and presets; browser-local demo fallback is the offline UI.
- **Evidence** (`scripts/portfolio_demo.py`, `scripts/verify_portfolio_evidence.py`):
  deterministic four-file evidence bundle and standard-library verifier.
- **Presets**: JSON under `configs/`. **Migrations**: `alembic/`.
- **Tests**: `tests/*.test.ts` (Vitest) + `tests/test_*.py` (Pytest).

## Key invariants (don't break these)

- **Determinism**: all randomness goes through `rng.ts`; every simulator takes an
  optional `seed`. When changing simulator math, update the **golden tests**
  (seeded combat output, XP thresholds, Monte Carlo distributions).
- **Offline-first**: no test may require a DB, broker, network, or API key. Mock
  the `tsx` subprocess in unit/API tests; `test_integration.py` runs the real one
  and auto-skips when Node is absent.
- **Telemetry is best-effort**: `TelemetryEmitter.emit` must never raise.
- **Telemetry is local-first**: the disabled publisher is the default; the HTTP
  adapter is optional and must not create a dependency on another repository.
- **Bridge errors** map to `ExternalServiceError` (502), not 500s.
- **Proof is gate-specific**: do not combine separate Python, root Vitest,
  frontend Vitest, browser, Docker, or evidence outcomes into an unexecuted total.

## Commands

Run from the repository root.

**Python** (use the project venv, e.g. `.venv/Scripts/python`):
```bash
python -m pip install -e ".[dev]"                 # this project
python -m ruff format src tests examples
python -m ruff check src tests examples
python -m pytest -q                               # offline-first Python suite
python examples/run_demo.py                       # bridge demo
```

**TypeScript**:
```bash
npm ci
npx tsc --noEmit                                  # typecheck
npx vitest run                                    # TypeScript simulator suite
npx tsx examples/run_demo.ts                      # full demo
```

**Dashboard**:
```bash
cd frontend
npm ci
npm run lint
npm test
npx tsc --noEmit
npm run build
# Opt-in browser gate; installs/uses Chromium
npm run test:e2e
```

Final corrective verification: release-contract focus 14 passed; Python 173 passed
with the real-TSX integration cases executed; evidence suite 25 passed at reproducibility hash
`6f9a43251b336bd861b7b64246dd3bdfa11f56e7ddf34cdfd28aad2135b14dbe`;
root Vitest 56 passed; frontend Vitest 39 passed. Docker, the post-port Chromium
final status, and a later full aggregate are not locally green.

## Module Directory

- `src/simulators/rng.ts` — seeded `mulberry32` PRNG (determinism source).
- `src/simulators/combat.ts` — single combat round (dodge → crit → defense-adjusted damage).
- `src/simulators/loot.ts` — weighted rolls + empirical distribution.
- `src/simulators/xp.ts` — XP thresholds + full curve.
- `src/simulators/monte_carlo.ts` — N-fight win/loss/draw stats.
- `src/simulators/economy.ts` — gold sink/source + inflation over rounds.
- `src/simulators/balance.ts` — A/B config comparison under one seed.
- `src/bridge.py` — Python↔TS dispatch (`RUNNERS` table).
- `src/presets.py` — preset store + config validate/import/export.
- `src/telemetry.py` — best-effort analytics emission.
- `src/runtime.py` — repository-owned settings, health, history, telemetry, and
  optional Redis protocol boundaries.
- `src/schemas.py` — shared Pydantic request contracts used by simulator routes,
  presets, and config import/export.
- `src/db.py` — DB probe, in-memory fallback, `RunHistory`.
- `src/worker.py` — Celery tasks for batched sweeps.

## Deliberate deferrals

Do not expand finalization into parallel worker-thread/WASM simulation,
multi-fighter/status-effect combat, an agent economy, hosted experiments, auth,
mandatory PostgreSQL/Redis/Celery infrastructure, or storefront/licensing work.
