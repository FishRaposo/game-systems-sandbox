# Architecture — Game Systems Sandbox

This document details the architectural layout, component map, and execution lifecycle of the Game Systems Sandbox.

---

## 1. System Overview

The sandbox is a **polyglot, offline-first** service:

1. **TypeScript simulation core (`src/simulators/`)** — the single source of truth for the game math: a seeded PRNG plus combat, loot, XP, Monte Carlo, economy, and balance-comparison modules. Each module has a paired `*_runner.ts` that reads a JSON argument and prints a JSON result, making it invokable as a CLI.
2. **Python API backend (`src/main.py`)** — a FastAPI service that bridges to the TS runners, validates input with Pydantic, manages a preset library and config import/export, records run history, and publishes best-effort telemetry through a local protocol. Package-private vendored modules provide config, logging, errors, health, database, Redis, HTTP-client, and Celery compatibility.
3. **Next.js dashboard (`frontend/`)** — shipped developer UI for the simulators,
   balance comparison, and presets. It uses the API when reachable and deterministic
   browser-local fixtures otherwise.

Everything runs with **no API keys, no external database, broker, or network**. Local SQLite and the offline in-memory task registry are deterministic defaults. Installing the `workers` extra enables the eager Celery path used by CI/local integration or an optional Redis worker; PostgreSQL and telemetry remain explicit opt-ins.

---

## 2. Component Diagram

```mermaid
graph TD
    subgraph TS["TypeScript engine (src/simulators)"]
        RNG[rng.ts<br/>seeded mulberry32]
        Combat[combat.ts] --> RNG
        Loot[loot.ts] --> RNG
        XP[xp.ts]
        MC[monte_carlo.ts] --> Combat
        Econ[economy.ts] --> RNG
        Bal[balance.ts] --> MC
    end

    subgraph API["Python API (src/)"]
        Main[main.py<br/>FastAPI] --> Bridge[bridge.py]
        Main --> Presets[presets.py]
        Main --> History[db.py<br/>RunHistory]
        Main --> Telemetry[telemetry.py]
        Main --> Config[config.py]
        Worker[worker.py<br/>Celery] --> Bridge
    end

    Bridge -->|subprocess + JSON| TS
    History -->|SQLite default; memory fallback| DB[(SQLAlchemy)]
    Telemetry -->|optional HTTP /events adapter| Endpoint[configured endpoint]
    Dashboard[Next.js dashboard] -->|REST when available| Main
    Dashboard -->|offline fallback| LocalData[deterministic demo data]
```

---

## 3. Request Lifecycle: `POST /simulate/economy`

```mermaid
sequenceDiagram
    participant Client
    participant API as FastAPI (main.py)
    participant Bridge as bridge.py
    participant TS as economy_runner.ts
    participant Hist as RunHistory
    participant Tel as Telemetry

    Client->>API: POST /simulate/economy {config, rounds, seed}
    API->>API: Pydantic validation (bounds on rates, rounds)
    API->>Bridge: simulate_economy(config, rounds, seed)
    Bridge->>TS: spawn `tsx economy_runner.ts '<json>'`
    TS->>TS: simulateEconomy() with seeded RNG
    TS-->>Bridge: JSON {rounds[], priceIndex, totalInflation, ...}
    Bridge-->>API: parsed dict (or ExternalServiceError → 502)
    API->>Hist: record("economy", summary)  %% DB or in-memory
    API-)Tel: emit("simulation.economy")    %% best-effort, fire-and-forget
    API-->>Client: 200 JSON result
```

---

## 4. The Bridge

`bridge.py` is the seam between the two languages.

- **Dispatch table** (`RUNNERS`) maps a logical simulator name to its `*_runner.ts`. `run_simulator(kind, args)` is the generic entry point; typed wrappers (`simulate_combat`, `compare_balance`, …) shape arguments.
- **Runner resolution** auto-detects the fastest `tsx` (project-local `node_modules/.bin/tsx`, ~3× faster than `npx tsx`) and resolves Windows `.cmd` shims via `shutil.which`.
- **Robust parsing** reads the last non-empty stdout line as JSON, so tooling noise doesn't break results.
- **Error mapping** turns non-zero exits, timeouts, missing runtimes, and non-JSON output into `ExternalServiceError` (HTTP 502) via the shared error handler.

Why subprocess and not a port? It keeps one tested implementation of the game math (also runnable in a browser) and demonstrates a realistic polyglot integration. The cost is process-spawn latency, documented as a known limitation.

---

## 5. Determinism

All randomness flows through `rng.ts` (a `mulberry32` PRNG). Every simulator accepts an optional `seed`; the runners echo the resolved seed back. This is what makes:

- **Balance comparisons** valid — config A and config B run under the *same* seed, so the only variable is the config.
- **Golden tests** possible — seeded combat output, Monte Carlo distributions, and economy trajectories are pinned in both the Vitest and Pytest suites.

---

## 6. Persistence & Telemetry Boundaries

- **Run history** (`src/db.py`): local SQLite is the default backend (schema via Alembic); PostgreSQL is an explicit setting override. A capped in-memory ring buffer is retained as a fallback, and `GET /runs` reads the active backend.
- **Telemetry protocol** (`src/runtime.py`): the API depends on a local
  `TelemetryPublisher` shape, not on an external analytics repository.
- **Disabled publisher**: the default path makes no network call.
- **Optional HTTP adapter** (`src/telemetry.py`): when `TELEMETRY_ENABLED`, it POSTs
  the local event shape to a configured `/events` endpoint through the vendored HTTP
  client. Any failure returns `False`; telemetry never breaks a simulation.

---

## 7. Background Work

`src/worker.py` builds a Celery app via `src.internal.vendor_core.tasks.create_celery_app` in eager mode by default, so it is importable and callable without a broker. `simulate_monte_carlo_batch` and `compare_balance_batch` can move to a Redis worker when that integration is explicitly enabled.

## 8. Evidence and compatibility

`scripts/portfolio_demo.py` drives all six TypeScript runners through the Python
bridge and records API, preset, history, telemetry-disabled, eager-worker, and static
frontend-contract evidence. `scripts/verify_portfolio_evidence.py` verifies canonical
JSON/Markdown bytes and checksums without third-party dependencies. The stable
reproducibility hash is
`c64e62c994476ffc2402fa4405f08239bbbcff8a18f7a3228b9c4b1436d4e932`.

The vendored compatibility runtime is package-private under
`src.internal.vendor_core`; its source commit and local import-safe patches are
recorded in `THIRD_PARTY_NOTICES.md`. There is no sibling path, former-package
import, or Git-URL runtime dependency.

## 9. Deferred architecture

The delivered utility remains single-process at the TypeScript simulation boundary.
Parallel worker-thread/WASM execution, multi-fighter/status-effect combat, an
agent-based economy, hosted experiments, authentication, mandatory external
infrastructure, and storefront work are shelf scope, not incomplete requirements of
the offline developer utility.
