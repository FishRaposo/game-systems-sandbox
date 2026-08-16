# Key Technical Decisions — Game Systems Sandbox

Design choices and trade-offs behind the sandbox.

---

## 1. TypeScript for the simulation core

- **Decision**: Implement the game math (combat, loot, XP, Monte Carlo, economy, balance) in TypeScript rather than Python.
- **Rationale**: Balancing logic ultimately wants to live in game clients (often TS/web engines). Keeping one tested implementation in TS means the same code is runnable in a browser, in Node, and behind the Python API — a single source of truth.
- **Trade-off**: A dual-language repo (npm + venv). Mitigated by a thin, generic bridge and JSON-only runner contracts.

## 2. Seeded PRNG for determinism (`rng.ts`)

- **Decision**: Route *all* randomness through a `mulberry32` seeded generator, with every simulator accepting an optional `seed`.
- **Rationale**: Reproducibility is the whole point of a balancing tool. Without it, A/B balance comparisons are noise and golden tests are impossible. `mulberry32` is tiny (no dependency), fast, and has good distribution for simulation work.
- **Trade-off**: Not cryptographically secure — irrelevant for game simulation. The previous `Math.random()` implementation was replaced; existing tests were updated to pass explicit seeds.

## 3. Subprocess bridge over a rewrite

- **Decision**: `bridge.py` shells out to `*_runner.ts` via `tsx` instead of re-implementing the math in Python.
- **Rationale**: Avoids two divergent implementations and a second test surface. The runners are a clean JSON-in/JSON-out contract.
- **Trade-off**: ~1s spawn latency per call (local `tsx`; ~2.5s via `npx`). Acceptable for a sandbox; documented as a known limitation. The bridge auto-selects the fastest available runner and resolves Windows `.cmd` shims.

## 4. Balance comparison runs both configs under one seed

- **Decision**: `compareBalance(A, B, n, seed)` resolves a single seed and feeds a *fresh* generator with that same seed to both runs.
- **Rationale**: A controlled experiment isolates the config change as the only variable, so the win-rate delta is signal, not RNG drift.
- **Trade-off**: The two runs aren't statistically independent — intentional, since we want a paired comparison.

## 5. Economy as a quantity-theory model

- **Decision**: Model inflation via `priceIndex = moneySupply / goodsSupply` with flat + wealth-proportional sinks, rather than an agent-based market.
- **Rationale**: Clearly demonstrates the sink/source balance that drives "mudflation" without the complexity (and non-determinism) of modeling individual traders.
- **Trade-off**: No emergent price discovery or production curves. Documented as a limitation; an agent-based model is on the roadmap.

## 6. Offline-first with graceful degradation

- **Decision**: Default to local SQLite, eager broker-free Celery, and no network. PostgreSQL and Redis workers are explicit environment opt-ins; an in-memory ring buffer remains available if persistence fails, while telemetry stays disabled unless enabled.
- **Rationale**: Tests, demos, and reviewers must run the project instantly. Mirrors the `db_available` pattern used across the portfolio.
- **Trade-off**: Two persistence code paths to maintain — kept small and behind one `RunHistory` facade.

## 7. Best-effort, fire-and-forget telemetry

- **Decision**: Keep a repository-owned telemetry-publisher protocol. Use a
  disabled publisher by default and an optional HTTP `/events` adapter via the
  vendored client, swallowing every failure and never retrying beyond one attempt.
- **Rationale**: Observability must never break or slow a simulation. Disabled by default so the offline path makes zero network calls.
- **Trade-off**: Delivery isn't guaranteed, and no live feed is implied. The local
  event contract can be adapted without coupling this utility to another repository.

## 8. Pydantic-validated, bounded inputs

- **Decision**: Every endpoint validates ranges (rates in [0,1], positive HP, capped iterations/rounds/levels).
- **Rationale**: Prevents pathological inputs (e.g. level 1,000,000 overflow, 10⁹ iterations) from hanging the subprocess or producing garbage, and returns a clean 422 instead.

## 9. Dashboard with deterministic offline fallback

- **Decision**: Ship the Next.js dashboard as a live-first developer UI that falls
  back to browser-local deterministic demo data only on connection failure.
- **Rationale**: Reviewers can inspect every simulator without infrastructure while
  real API validation errors remain visible instead of being masked as demo results.
- **Trade-off**: Browser demo fixtures are a compatibility contract, not a second
  authoritative implementation. The TypeScript engine remains the simulation source
  of truth.

## 10. Reproducible evidence instead of an aggregate claim

- **Decision**: Generate canonical JSON/Markdown/checksum evidence and report each
  verification gate separately.
- **Rationale**: Python, root TypeScript, frontend, browser, and Docker gates have
  different prerequisites. One combined number or CI configuration would overstate
  what actually ran locally.
- **Trade-off**: The receipt is more verbose. It truthfully preserves the stable hash
  `6f9a43251b336bd861b7b64246dd3bdfa11f56e7ddf34cdfd28aad2135b14dbe`
  while keeping Docker, browser-final-status, and aggregate blockers explicit.
