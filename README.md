# Game Systems Sandbox

**Monte Carlo battle analysis as a developer utility — balance your game by measurement.**

Balance arguments are opinions until someone runs ten thousand fights. This sandbox simulates matchups, reports win rates and time-to-kill distributions, and compares two rule sets side by side.

## What you get

- Monte Carlo runs with configurable sample counts
- Win rate, TTK distribution and variance per matchup
- Compare two balance revisions in one report

---
Monte Carlo battle/balance analysis as a developer utility — balance your RPG combat with simulation.

![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-3178c6?logo=typescript&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776ab?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white)
![Vitest](https://img.shields.io/badge/Vitest-dependencies_required-6e9f18?logo=vitest&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-offline--first-0a9edc?logo=pytest&logoColor=white)

TypeScript supplies the deterministic simulation engine; Python supplies the API,
runtime adapters, evidence tooling, and compatibility layer; the Next.js dashboard
supplies an offline-capable developer UI.

## Why This Exists

Game balance is an empirical problem. You can't reason from first principles about whether a 15% crit rate is too strong against a 20% dodge tank, or whether a 120-gold/round quest reward will wreck your economy — you **simulate** thousands of runs and read the distribution. This project implements the core primitives for that kind of analysis and wraps them in an API a balancing dashboard can drive.

The secondary goal is demonstrating a realistic **polyglot bridge**: the simulation math lives in TypeScript (unit-tested with Vitest, runnable in a browser or Node), and the HTTP interface lives in Python/FastAPI (consistent with the rest of the portfolio). A single source of truth for the game logic, exposed two ways.

Everything runs **offline-first**: no API keys, external database, broker, or network are required. Local SQLite and the offline in-memory task registry are the defaults; the `workers` extra provides eager Celery for CI/local integration and optional Redis-backed workers, while PostgreSQL and telemetry are explicit opt-ins.

## What It Demonstrates

- **Deterministic, seeded simulation** — every simulator takes an optional `seed` (mulberry32 PRNG), so balance comparisons and golden tests are perfectly reproducible.
- **Combat engine** — `simulateRound(attacker, defender, rng)` applies dodge → crit → `(attack − defense)` damage (floored at 1, doubled on crit), mutating HP in place.
- **Weighted loot drops** — `rollLoot(table, rng)` does a cumulative-probability scan; `rollLootMany` reports an empirical distribution so you can verify intended drop rates, including a "no-drop" gap when chances sum to < 1.
- **XP curve math** — `calculateXpThreshold(level) = ⌊base × level^exponent⌋`; `buildXpCurve` returns the whole curve with per-level deltas.
- **Monte Carlo analysis** — `runBattleSimulation(f1, f2, n, rng)` runs N full fights and returns `{f1Wins, f2Wins, draws, winRateF1, avgRounds}` with a round cap so unwinnable matchups resolve as draws.
- **Economy simulator** *(new)* — `simulateEconomy(config, rounds, rng)` models gold sources vs sinks (flat + wealth-proportional tax) and tracks a money-supply-driven **price index / inflation** over rounds (the MMO "mudflation" problem).
- **Balance comparison** *(new)* — `compareBalance(A, B, n, seed)` runs the same experiment under the **same seed** for two configs and diffs win rate, draws, and fight length, with a plain-language verdict.
- **Preset library + import/export** *(new)* — JSON presets under `configs/` (load/list/save) plus validated config import/export, so configurations are shareable.
- **Python ↔ TypeScript bridge** — `src/bridge.py` invokes the TS runners via subprocess, auto-detecting the fastest `tsx` runner and mapping failures to structured HTTP 502s.
- **Local telemetry protocol** — simulations publish through a repository-owned,
  best-effort protocol. The disabled publisher is the offline default; an optional
  HTTP adapter can POST the same event shape to a configured endpoint.
- **Graceful persistence** — run history records to local SQLite by default, preserves an in-memory fallback, and can opt into PostgreSQL without changing the API contract.
- **Interactive dashboard** — the shipped Next.js UI covers all six simulation
  views, balance comparison, and presets, with deterministic browser-side demo
  data when the API is unavailable.
- **Reproducible portfolio evidence** — the offline evidence bundle pins simulator,
  API, compatibility, and static frontend-contract results to a canonical SHA-256.

## Architecture

```mermaid
graph TD
    Client["HTTP Client / Dashboard"] -->|REST| API["FastAPI — src/main.py"]
    API --> Bridge["Python bridge — src/bridge.py"]
    API --> Presets["Preset store — src/presets.py"]
    API --> History["Run history — src/db.py"]
    API -.best-effort.-> Telemetry["Telemetry — src/telemetry.py"]

    Bridge -->|"tsx subprocess + JSON"| Combat["combat.ts"]
    Bridge -->|"tsx subprocess + JSON"| MC["monte_carlo.ts"]
    Bridge -->|"tsx subprocess + JSON"| Loot["loot.ts"]
    Bridge -->|"tsx subprocess + JSON"| XP["xp.ts"]
    Bridge -->|"tsx subprocess + JSON"| Econ["economy.ts"]
    Bridge -->|"tsx subprocess + JSON"| Bal["balance.ts → monte_carlo.ts"]

    Combat --> RNG["rng.ts — seeded mulberry32"]
    MC --> RNG
    Loot --> RNG
    Econ --> RNG

    History -->|"SQLite default; memory fallback"| DB[("SQLAlchemy\nlocal/offline")]
    Telemetry -->|"optional HTTP adapter"| Endpoint["configured endpoint"]
    API --> Worker["Celery worker — src/worker.py\n(src.internal.vendor_core.tasks)"]

    classDef ts fill:#3178c6,color:#fff;
    classDef opt fill:#888,color:#fff,stroke-dasharray: 4;
    class Combat,MC,Loot,XP,Econ,Bal,RNG ts;
    class DB,Endpoint,Worker opt;
```

The dashed nodes (external database, configured HTTP endpoint, and external Celery
worker) are optional. The default path uses SQLite, eager in-memory tasks, disabled
telemetry, and no credentials or network.

## Tech Stack

| Layer | Choice |
|-------|--------|
| Simulation engine | TypeScript 5, executed with `tsx` |
| Determinism | `mulberry32` seeded PRNG (`src/simulators/rng.ts`) |
| API | Python 3.10+, FastAPI, Pydantic v2 |
| Runtime support | Vendored `src/internal/vendor_core` modules (config, logging, errors, health, DB, redis, clients, tasks, testing) |
| Persistence | SQLAlchemy + SQLite default, PostgreSQL optional, Alembic migrations |
| Background work | Offline in-memory task registry by default; `workers` extra adds eager Celery or an optional Redis worker |
| Telemetry | Local best-effort publisher protocol; disabled default; optional HTTP `/events` adapter |
| Tests | Vitest (TS), Pytest + pytest-asyncio (Python) |
| Dashboard | Next.js 14 + React + Recharts; offline demo fallback |

## Directory Structure

```text
game-systems-sandbox/
├── src/
│   ├── simulators/            # TypeScript simulation engine
│   │   ├── rng.ts             # Seeded mulberry32 PRNG
│   │   ├── combat.ts          # Round-by-round combat
│   │   ├── loot.ts            # Weighted loot + distribution
│   │   ├── xp.ts              # XP thresholds + curve
│   │   ├── monte_carlo.ts     # N-fight statistics
│   │   ├── economy.ts         # Gold sink/source + inflation
│   │   ├── balance.ts         # A/B config comparison
│   │   └── *_runner.ts        # JSON-in / JSON-out CLI entry points
│   ├── main.py                # FastAPI app + all endpoints
│   ├── bridge.py              # Python ↔ TS subprocess bridge
│   ├── presets.py             # Preset store + config import/export
│   ├── telemetry.py           # Best-effort analytics emission
│   ├── db.py                  # DB probe + in-memory fallback + run history
│   ├── models.py              # SQLAlchemy run-history model
│   ├── worker.py              # Celery tasks (batched sims)
│   ├── runtime.py             # Local protocols and optional-runtime boundaries
│   ├── schemas.py             # Shared API/config simulator request schemas
│   ├── config.py              # AppConfig over the vendored runtime
│   └── errors.py              # Error re-exports
├── frontend/                  # Next.js developer dashboard + offline demo data
├── scripts/                   # Release-contract and reproducible-evidence tooling
├── configs/                   # JSON presets (combat, loot, xp, economy)
├── alembic/                   # DB migrations
├── tests/                     # Vitest (*.test.ts) + Pytest (test_*.py)
└── examples/
    ├── run_demo.ts            # TS end-to-end demo (all simulators)
    └── run_demo.py            # Python bridge demo
```

## Local Setup

No database, keys, or network are required for tests or the demo — only Node.js (for the simulators) and Python.

```bash
## 1. Root TypeScript dependencies
npm ci

## 2. Python environment + project
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"

## 3. Dashboard dependencies
cd frontend && npm ci

## 4. (optional) PostgreSQL + Redis integration services
cd .. && docker compose --profile integration up -d postgres redis
```

### Prerequisites

- Python 3.10+
- Node.js >=20 <21 and npm
- Docker + Docker Compose *(optional — only for persistence/workers)*

## Demo

```bash
## TypeScript: runs every simulator deterministically (seed 42)
npx tsx examples/run_demo.ts        # or: npm run demo

## Python: drives the simulators through the bridge
python examples/run_demo.py
```

The TS demo prints combat rounds, a 1000-roll loot distribution, the XP curve, a 1000-fight Monte Carlo, a 50-round economy with inflation, and a balance comparison — all reproducible.

## Running the API

```bash
make dev                  # uvicorn src.main:app on :8000
## then, e.g.:
curl -X POST localhost:8000/simulate/xp -H 'content-type: application/json' -d '{"level":10}'
```

## API Reference

| Method & Path | Description |
|---------------|-------------|
| `POST /simulate/combat` | One combat round between two fighters |
| `POST /simulate/monte-carlo` | N full fights → win/loss/draw stats |
| `POST /simulate/loot` | Roll a weighted loot table (1 or many rolls) |
| `POST /simulate/xp` | XP threshold for a level (+ optional full curve) |
| `POST /simulate/economy` | Gold sink/source economy over N rounds |
| `POST /balance/compare` | A/B config comparison with diffed stats |
| `GET /presets` | List available presets |
| `GET /presets/{name}` | Load a single preset |
| `POST /presets` | Save a new preset |
| `POST /config/import` | Validate/normalize an imported config |
| `POST /config/export` | Serialize a config to downloadable JSON |
| `GET /runs` | Recent simulation-run history |
| `GET /health` | Service + dependency health |
| `GET /health/worker` | Celery worker status |

### Examples

`POST /simulate/economy`
```json
{
  "config": {"players": 100, "startingGold": 500, "goldPerRound": 120,
             "flatSinkPerRound": 40, "taxRate": 0.01, "goodsSupply": 10000},
  "rounds": 50, "seed": 42
}
```
→ `{ "rounds": [...], "finalPriceIndex": 34.5, "totalInflation": 5.9, "netFlow": 295066, "seed": 42 }`

`POST /balance/compare`
```json
{
  "a": {"label": "baseline",     "f1": {...}, "f2": {...}},
  "b": {"label": "warrior_buff", "f1": {...}, "f2": {...}},
  "iterations": 1000, "seed": 42
}
```
→ `{ "diff": {"winRateF1": 0.348, ...}, "verdict": "Config \"warrior_buff\" favors f1: win rate up 34.80% ...", ... }`

## Tests

```bash
## Root TypeScript
npm ci && npm run typecheck && npm test && npm run build

## Dashboard (no backend required for unit tests)
cd frontend && npm ci && npm run lint && npm test && npx tsc --noEmit && npm run build

## Python — API, bridge, config, telemetry, DB fallback, worker, packaging,
## release contracts, and evidence contracts
.venv/Scripts/python -m pytest -q

## Reproducibility, package, migration, and release-contract gates
make verify

## Opt-in browser smoke: downloads Chromium when it is not already available
make verify-browser
```

Executed finalization evidence is intentionally reported per gate, not as one
uncaptured aggregate:

- Release-contract focus: **14 passed**.
- Full Python suite: **173 passed**; the real-`tsx` integration cases executed.
- Evidence suite: **25 passed**; canonical reproducibility hash
  `c64e62c994476ffc2402fa4405f08239bbbcff8a18f7a3228b9c4b1436d4e932`.
- Root Vitest: **56 passed**. Dashboard Vitest: **39 passed**.

The Python suite mocks the `tsx` subprocess for fast API/bridge tests and keeps the
real subprocess integration cases explicit. Golden tests pin XP thresholds, seeded
combat output, and Monte Carlo distributions so scores cannot silently drift. A
later full aggregate run did not return a final status within its bounded wait, the
post-port browser smoke did not return a final exit status, and Docker was unavailable;
none of those gates is represented as locally green.

## Known Limitations

- **Bridge via subprocess** — `bridge.py` spawns a `tsx` process per call (~1s with the local binary, ~2.5s via `npx`). Fine for a sandbox/demo; a persistent Node worker or WASM build would be faster in production.
- **Single-threaded Monte Carlo** — N iterations run synchronously in one TS process. Worker threads or WASM would enable parallelism.
- **Bounded browser demo work** — when the API is unreachable, the dashboard's local approximation executes at most 5,000 Monte Carlo fights and 200,000 loot rolls per request to stay responsive. Live API limits remain 100,000 fights and 1,000,000 rolls.
- **Economy model is intentionally simple** — quantity-theory price index, no agent-level behavior, no goods production curve. It illustrates sink/source balance, not a full market sim.
- **Telemetry is fire-and-forget** — events are best-effort and not retried beyond one attempt; delivery is not guaranteed.
- **Developer utility, not a hosted product** — authentication, multi-tenant hosted
  experiments, mandatory PostgreSQL/Redis/Celery infrastructure, deployment
  operations, and storefront/licensing work are deliberately outside this pass.

## Roadmap

- [x] **Phase 0** — TS simulators, Python bridge, Vitest tests
- [x] **Phase 1** — Seeded PRNG, deterministic test mode, golden tests
- [x] **Phase 2** — Economy simulator, balance compare, preset library, import/export, telemetry, graceful DB persistence + Alembic, Celery worker
- [x] **Phase 3** — Web dashboard with offline demo fallback, charts, presets, and browser smoke coverage
- [ ] **Deferred shelf scope** — parallel worker-thread/WASM execution,
  multi-fighter party combat, status effects (poison/stun/regen), agent-based
  economy, hosted/shareable experiments, authentication, mandatory infrastructure,
  and storefront work

See [docs/roadmap.md](docs/roadmap.md) for detail.

## Provenance and local boundaries

- The HTTP telemetry adapter accepts the repository's documented local event protocol
  and POSTs to a configured `/events` endpoint; no external analytics repository is
  required.
- The package-private infrastructure runtime was absorbed from archived v1.3.0
  source commit `dbf276a7708da65b55e1f10b35af634b300d1f07`. The exact source name,
  files, local patches, and MIT attribution are recorded in
  [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), the sole provenance exception
  to the retired-dependency scanner.
- The Monte Carlo analysis, evidence bundle, and dashboard fallback are self-contained
  in this repository.

## License

MIT
---

Built by [Vinícius Raposo](https://fishraposo.github.io) — more work, and contact for fixed-price engagements.
