# Roadmap — Game Systems Sandbox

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
- **Telemetry** — best-effort event emission to the real-time-analytics-stack.
- **Graceful persistence** — SQLite-default run history with PostgreSQL opt-in and in-memory fallback; Alembic migrations.
- **Background work** — Celery tasks for batched sweeps via `src.internal.vendor_core.tasks`.
- Full API surface (simulate/balance/presets/config/runs/health) ready for a dashboard.

## Milestone 3 — Interactive dashboard (planned)

> The API already exposes everything a dashboard needs; the UI is a later stage.

- Stat editors with live re-simulation.
- Monte Carlo win/loss charts, loot histograms, XP curve plots, economy price-index lines.
- Balance-compare side-by-side view.
- Live event feed sourced from the analytics-stack WebSocket.
- Round-by-round combat replay.

## Milestone 4 — Deeper modeling (future)

- Parallel Monte Carlo via Node worker threads / WASM for 100k+ runs.
- Multi-fighter party combat, turn order, targeting AI.
- Status effects (poison, stun, regen, shields).
- Agent-based economy with production curves and price discovery.
- Persisted, shareable named experiments with historical comparison.
