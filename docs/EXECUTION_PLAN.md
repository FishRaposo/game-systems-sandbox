# Execution Plan — Game Systems Sandbox

> **Historical implementation record.** This plan describes the original expansion
> from the early simulator MVP. It is not an actionable backlog. Current delivered
> behavior and deliberate deferrals live in `README.md` and `docs/roadmap.md`.

How the project was taken from a ~65% MVP (four TS simulators + a thin Python
bridge) to a fully-implemented, tested, documented state. This is the record of
what was built and why, in the order it was built.

---

## Starting point

- TS simulators: `combat.ts`, `loot.ts`, `xp.ts`, `monte_carlo.ts` using `Math.random()`.
- Thin `bridge.py` (subprocess) + `main.py` with 4 endpoints + `/health`.
- Vitest tests for the 4 simulators; one Python health test.
- Docs present but describing the old design.

## Gaps identified

1. No determinism → balance comparison and golden tests impossible.
2. No economy simulator; no balance-comparison mode.
3. No preset library, no config import/export.
4. No local telemetry boundary or optional adapter.
5. No graceful DB persistence / fallback; no Alembic.
6. No Celery worker.
7. Thin test coverage (health only on the Python side).
8. Docs stale; no EXECUTION_PLAN.

## Work performed

### TypeScript engine
- Added `rng.ts` — a seeded `mulberry32` PRNG. Threaded an optional `seed`/`rng`
  through combat, loot, monte_carlo, and economy.
- Hardened `combat.ts`: defense subtraction, min-1 damage rule, structured
  `RoundResult`.
- Hardened `monte_carlo.ts`: draws, `winRateF1`, `avgRounds`, `MAX_ROUNDS` cap.
- Extended `loot.ts` with `rollLootMany` (empirical distribution + no-drop bucket)
  and fixed the boundary comparison (`<` not `<=`).
- Extended `xp.ts` with configurable base/exponent and `buildXpCurve`.
- **New** `economy.ts` — gold sink/source with money-supply-driven inflation.
- **New** `balance.ts` — A/B comparison under one seed with a verdict.
- Updated all `*_runner.ts` to accept seeds and echo them; added economy/balance runners.

### Python API
- Rewrote `main.py`: standard spine (RequestLoggingMiddleware, CORS, lifespan
  DB probe), all simulator endpoints, `/balance/compare`, preset CRUD,
  `/config/import` + `/config/export`, `/runs`, `/health/worker`.
- Rewrote `bridge.py`: generic `run_simulator` dispatch, fast `tsx` auto-detection,
  Windows `.cmd` resolution, robust JSON parsing, typed error mapping.
- **New** `presets.py` — file-backed preset store + config validate/import/export.
- **New** `telemetry.py` — best-effort emitter on `src.internal.vendor_core.clients.BaseHTTPClient`.
- **New** `db.py` — 2s DB probe, in-memory fallback, `RunHistory` facade.
- **New** `models.py` — `SimulationRun` on the shared `Base`.
- **New** `worker.py` — Celery app via `src.internal.vendor_core.tasks.create_celery_app` with
  batched Monte-Carlo / balance tasks.
- Added `configs/` presets (combat, loot, xp, two economies) and `alembic/`.

### Tests
- TS (Vitest): extended combat/loot/xp/monte_carlo; new rng/economy/balance
  suites; golden-output assertions. Historical baseline count: **55 tests / 8 files.**
- Python (Pytest): `test_api` (every endpoint, success + error), `test_bridge`
  (dispatch + error mapping, subprocess mocked), `test_core` (health, presets,
  config, runs), `test_presets`, `test_telemetry` (no-op + failure-swallow),
  `test_db` (probe + fallback), `test_worker`, `test_integration` (real subprocess,
  auto-skips without Node). Historical baseline count: **81 tests.**

### Docs
- Rewrote README (architecture + Mermaid, tech stack, full API table, setup,
  demo, tests, limitations, roadmap).
- Expanded architecture / design-decisions / failure-modes / roadmap / security.
- Updated AGENTS.md and the Makefile.

### Later finalization work

- Absorbed the proven server runtime import set into `src.internal.vendor_core`,
  plus `docparse.py` as an intentional optional transitive capability beyond that
  import proof, with source comparison, MIT attribution, and no sibling/Git-URL
  runtime dependency.
- Delivered the Next.js dashboard with offline demo fallback and separate frontend
  gates.
- Added canonical offline evidence tooling. The stable reproducibility hash is
  `c64e62c994476ffc2402fa4405f08239bbbcff8a18f7a3228b9c4b1436d4e932`.
- Replaced external analytics coupling with a local telemetry protocol and optional
  best-effort HTTP adapter.

## Verification

- `ruff format` + `ruff check src tests examples` → clean.
- Historical baseline: `pytest -q` → **81 passed** (~4s).
- Historical baseline: `npx tsc --noEmit` → clean; `npx vitest run` → **55 passed**.
- `npx tsx examples/run_demo.ts` and `python examples/run_demo.py` → exit 0.

The counts above are historical baselines, not current totals. Final corrective
verification captured 14 focused release-contract tests, 173 Python tests with the
real-TSX integrations executed, 25 evidence tests, 56 root Vitest tests, and 39
frontend Vitest tests. Docker was unavailable, and neither the post-port Chromium run nor a later
full aggregate returned a final status within the bounded wait.

## Notable decisions / pitfalls

- The DB probe against `localhost` resolves to both `::1` and `127.0.0.1`,
  doubling the connect-timeout cost; the connect timeout was lowered to 1s and the
  probe is stubbed in the test fixture so each `TestClient` starts instantly.
- A black-hole-IP "unreachable DB" test caused a 10-minute hang on Windows; it was
  replaced with a deterministic `create_engine` mock.
- The local `node_modules/.bin/tsx` binary is ~3× faster than `npx tsx`; the bridge
  prefers it automatically.
