# AGENTS.md — Game Systems Sandbox

## What This Is

A hybrid RPG mechanics simulator and balancing sandbox. The simulation math lives
in **TypeScript** (`src/simulators/`); a **Python FastAPI** service bridges to it,
adds a preset library, config import/export, best-effort telemetry, optional
persistence, and a Celery worker. Runs fully **offline** — no keys, DB, or network
required for tests or the demo.

## Architecture & Layout

- **TypeScript engine** (`src/simulators/`): `rng.ts` (seeded PRNG) + `combat.ts`,
  `loot.ts`, `xp.ts`, `monte_carlo.ts`, `economy.ts`, `balance.ts`, each paired
  with a `*_runner.ts` JSON-in/JSON-out entry point.
- **Python API** (`src/`): `main.py` (FastAPI + endpoints), `bridge.py` (subprocess
  bridge), `presets.py`, `telemetry.py`, `db.py` (probe + in-memory fallback),
  `models.py`, `worker.py` (Celery), `config.py`.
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
- **Bridge errors** map to `ExternalServiceError` (502), not 500s.

## Commands

Run from the repository root.

**Python** (use the project venv, e.g. `.venv/Scripts/python`):
```bash
python -m pip install -e "../shared-core[dev]"   # shared spine
python -m pip install -e ".[dev]"                 # this project
python -m ruff format src tests examples
python -m ruff check src tests examples
python -m pytest -q                               # 84 tests
python examples/run_demo.py                       # bridge demo
```

**TypeScript**:
```bash
npm install
npx tsc --noEmit                                  # typecheck
npx vitest run                                    # 56 tests
npx tsx examples/run_demo.ts                      # full demo
```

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
- `src/db.py` — DB probe, in-memory fallback, `RunHistory`.
- `src/worker.py` — Celery tasks for batched sweeps.
