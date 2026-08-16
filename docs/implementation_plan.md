# Implementation Plan - Game Systems Sandbox

> **Historical and superseded.** This was the pre-delivery implementation sketch.
> Do not execute its unchecked milestones. Current behavior is documented in
> `README.md`; current deferred shelf scope is documented in `docs/roadmap.md`.

This document details the step-by-step technical implementation plan and development milestones for **Game Systems Sandbox**.

---

## 1. Project Goal
A math simulator core that models combat encounters, loot tables, and XP leveling curves, executing Monte Carlo simulations to analyze systems balance.

---

## 2. Architecture & Component Map

The repository is structured as a standalone project conforming to operator workspace standards. The core module responsibilities are mapped below:

### 2.1 File Map & Responsibilities
* **`src/simulators/combat.ts`**: Calculates turn-based combat round results, applying hit chances, dodges, and crits.
* **`src/simulators/loot.ts`**: Resolves loot drops from weighted configuration item collections.
* **`src/simulators/xp.ts`**: Calculates exponential RPG leveling progression structures.
* **`src/simulators/monte_carlo.ts`**: Clones fighter models and runs nested simulation loops to compile win/loss records.
* **`src/main.py`**: Python FastAPI wrapper executing simulators and reporting balance telemetry outputs.

### 2.2 Vendored compatibility runtime
The delivered service owns a package-private namespace for these standard layers:
* `src.internal.vendor_core.config.BaseAppConfig`: Settings parsing, reading configs from `.env`.
* `src.internal.vendor_core.database.DatabaseManager`: SQL database engine instantiation and session factories.
* `src.internal.vendor_core.redis.RedisManager`: Caching connections and health checks.
* `src.internal.vendor_core.logging.setup_logging`: Structured log formats and correlation ID tracing.
* `src.internal.vendor_core.errors.BaseApplicationError`: Exception mapping and global handlers.

---

## 3. Database Schema & Data Models

### 3.1 Data Schema
PostgreSQL: `simulations` (id, type, parameters_json, results_json, created_at).
Redis: Simulation job locks and task completion state caches.

### 3.2 Redis Storage & Caching Patterns
* Caching: Utilizing `@cache` decorator with prefix keys.
* Concurrency: Lock critical tasks using `RedisLock` context managers.

---

## 4. Step-by-Step Implementation Sequence

The project development checklist is ordered into six milestones:

- `[ ]` **Milestone 1 (Design): Plan combat formulas (damage reduction, crit chance) and loot tables configuration.**
- `[ ]` **Milestone 2 (Skeleton): Setup TypeScript configurations, package.json scripts, and Python FastAPI wrapper.**
- `[ ]` **Milestone 3 (Core Loop): Build battle simulators, weighted loot resolver, and Monte Carlo loops.**
- `[ ]` **Milestone 4 (Reliability): Handle infinite loop exceptions in combat, and clone objects to prevent state corruption.**
- `[ ]` **Milestone 5 (Showcase): Run balance battle simulation comparing fighter parameters and publish through a local telemetry protocol with an optional HTTP adapter.**
- `[ ]` **Milestone 6 (Publish): Document combat math parameters, loot table algorithms, and simulation results.**

---

## 5. Standard Makefile & Developer Commands

```bash
make install          # Set up virtual environment and local editable package
make dev              # Boot the microservice API server locally
make test             # Run local pytest / jest test suites
make lint             # Execute Ruff checks / ESLint verifications
make format           # Standardize style formatting
make typecheck        # Verify static types (Pyright / TypeScript)
make docker-up        # Spawn isolated local PostgreSQL and Redis service containers
make docker-down      # Teardown the isolated local containers stack
make demo             # Execute the runnable demo workflow
make clean            # Remove caches and temporary files
```

---

## 6. Verification & Testing Plan

### 6.1 Automated Tests
* **Core Logic Verification**: Tests for combat calculations, loot drop probabilities (asserting distribution convergence), and Monte Carlo loop outputs.
* **Type Safety & Style**: Run `make typecheck` and `make lint` as a pipeline validation hook.
* **Mock Environments**: Utilize `MockDatabase` and `MockRedisClient` inside `tests/conftest.py` to assert correct lifecycle transactions without depending on live network services.

### 6.2 Manual Verification
* Deploy local PostgreSQL and Redis containers with `make docker-up`.
* Execute the runnable script demo `make demo` and review Loguru stdout records.

These were planning targets, not current instructions. The dashboard, offline demo,
local SQLite/eager defaults, evidence bundle, and package-private compatibility
runtime are delivered. Parallel WASM, multi-fighter/status effects, agent economy,
hosted experiments, auth, mandatory infrastructure, and storefront work remain
deliberately deferred.
