# Roadmap and deferred shelf — Game Systems Sandbox

---

## Milestone 0 — Simulation core (done)

- Combat round logic (dodge, crit, defense, HP floor).
- Weighted loot rolls with cumulative-probability scan.
- Monte Carlo battle simulator with draw handling.
- Exponential XP curve.

## Milestone 1 — Determinism & rigor (done)

- Seeded `mulberry32` PRNG threaded through every simulator.
- Golden/regression tests pinning XP thresholds, seeded combat output, Monte Carlo distributions.
- Bounded, Pydantic-validated API inputs.

## Milestone 2 — Systems & integration (done)

- **Economy simulator** — gold sink/source with money-supply-driven inflation over rounds.
- **Balance comparison** — A/B configs run under one seed, diffed stats + verdict.
- **Preset library** — JSON presets under `configs/` (list/get/save) + validated config import/export.
- **Telemetry** — repository-owned best-effort publisher protocol with a disabled
  default and optional HTTP adapter.
- **Graceful persistence** — SQLite-default run history with PostgreSQL opt-in and in-memory fallback; Alembic migrations.
- **Background work** — Celery tasks for batched sweeps via `src.internal.vendor_core.tasks`.
- Full API surface (simulate/balance/presets/config/runs/health) ready for a dashboard.

## Milestone 3 — Interactive dashboard and evidence (done)

- Next.js stat editors with live API calls and deterministic offline demo fallback.
- Monte Carlo win/loss charts, loot histograms, XP curves, and economy plots.
- Balance-compare side-by-side view and preset import/export.
- Root release contracts plus frontend unit/lint/type/build contracts.
- Canonical four-file offline evidence bundle and verifier; reproducibility hash
  `c64e62c994476ffc2402fa4405f08239bbbcff8a18f7a3228b9c4b1436d4e932`.
- Compatibility runtime absorbed into a package-private namespace with exact MIT
  provenance and no sibling/Git-URL dependency.

## Deferred shelf scope

- Parallel Monte Carlo via Node worker threads / WASM for 100k+ runs.
- Multi-fighter party combat, turn order, targeting AI.
- Status effects (poison, stun, regen, shields).
- Agent-based economy with production curves and price discovery.
- Persisted, shareable named experiments with historical comparison.
- Hosted experiment service, authentication, and multi-tenant controls.
- Mandatory PostgreSQL, Redis, Celery, or telemetry infrastructure.
- Deployment operations, commercial licensing, and storefront work.

These are possible future product directions, not unfinished requirements for the
finalized offline developer utility. Browser smoke, Docker, and a later aggregate
verification run also remain unclaimed locally where their final statuses were not
captured.
