# Failure Modes & Mitigation — Game Systems Sandbox

Anticipated failure modes, how they're detected, and how the system responds.

---

## 1. Unwinnable / infinite battles

- **Cause**: Two fighters with `dodgeRate = 1.0`, `attack = 0`, or mutual defense ≥ attack — neither can land a killing blow.
- **Impact (naive)**: The `while` loop in `runBattleSimulation` never terminates, pinning a CPU core.
- **Mitigation (implemented)**: A `MAX_ROUNDS = 1000` cap. If reached with both alive, the fight is recorded as a **draw** (`draws++`), and `winRateF1` is computed over decided fights only. Covered by `tests/monte_carlo.test.ts::records a draw when neither fighter can kill the other`.

## 2. Misconfigured loot weights

- **Cause**: A loot table whose `chance` values don't sum to 1.0.
- **Impact**: *Sum < 1.0* leaves a legitimate "no-drop" gap; *sum > 1.0* makes trailing items unreachable.
- **Mitigation (implemented)**: `rollLoot` returns `null` for the no-drop case (never throws); `rollLootMany` reports a `__none__` bucket so designers can *see* the gap. The API and imported presets reject sums above 1 and the reserved `__none__` item id before the runner is invoked.

## 3. Numeric overflow in XP curves

- **Cause**: `calculateXpThreshold(level)` for absurd levels (e.g. 1e6).
- **Impact**: Values approach `Number.MAX_SAFE_INTEGER`, losing precision.
- **Mitigation (implemented)**: The API caps `level`/`max_level` via Pydantic (`max_level ≤ 1000`). The math itself is pure and side-effect-free, so a bad value can't corrupt state.

## 4. TypeScript runtime unavailable

- **Cause**: Node/`tsx` not installed, or `TSX_COMMAND` misconfigured.
- **Impact**: The subprocess spawn fails.
- **Mitigation (implemented)**: `bridge.run_ts_script` catches `FileNotFoundError` and raises `ExternalServiceError` → HTTP **502** with a clear message, rather than a 500/stack trace. The bridge auto-detects the local `tsx` binary and resolves Windows `.cmd` shims. API tests cover this via `test_missing_node_maps_to_external_service_error`.

## 5. Simulator subprocess hangs or crashes

- **Cause**: A pathological input causes a long run, or the runner throws.
- **Impact (naive)**: The request blocks indefinitely.
- **Mitigation (implemented)**: Every subprocess call has a `timeout` (default 30s) → `ExternalServiceError` on `TimeoutExpired`. Non-zero exit codes surface stderr as a 502. Non-JSON stdout is caught and reported. Iteration/round counts are bounded by Pydantic so the input can't be pathologically large in the first place.

## 6. Database unreachable

- **Cause**: An explicitly configured PostgreSQL backend is unavailable, or local SQLite fails.
- **Impact**: Run history can't persist.
- **Mitigation (implemented)**: Local SQLite is the default; an optional PostgreSQL probe uses a short connect timeout (~1s, ~2s worst case for dual-stack `localhost`). If persistence fails, `db_available` becomes `False` and the app uses its in-memory ring buffer. `/runs` and `record()` work either way. The health endpoint reports the DB as `offline` without failing requests. Covered by `tests/test_db.py`.

## 7. Optional telemetry endpoint unreachable

- **Cause**: The configured HTTP adapter endpoint is down or unconfigured.
- **Impact**: Telemetry events can't be delivered.
- **Mitigation (implemented)**: The repository-owned telemetry protocol defaults to
  a disabled publisher. The optional HTTP adapter is **best-effort** —
  `TelemetryEmitter.emit` swallows every exception, retries at most once, and returns
  `False`. A simulation never fails because telemetry failed. Covered by
  `tests/test_telemetry.py`.

## 8. Celery broker absent

- **Cause**: No Redis broker for background tasks.
- **Impact**: `simulate_monte_carlo_batch` / `compare_balance_batch` can't be dispatched.
- **Mitigation (implemented)**: Celery tasks run eagerly with an in-memory broker/result backend by default. A Redis worker is an explicit opt-in; `GET /health/worker` catches its connection errors and reports `degraded` instead of erroring. The synchronous simulator endpoints are unaffected.

## 9. Invalid preset / config input

- **Cause**: Malformed JSON, missing `kind`/`params`, unsafe preset name (path traversal).
- **Impact (naive)**: Corrupt files or a 500.
- **Mitigation (implemented)**: `validate_config` enforces a schema and a strict name regex (`[A-Za-z0-9_-]+`), blocking path traversal. Bad input → `ValidationError` (400); missing preset → `NotFoundError` (404). Corrupt files in `configs/` are skipped during listing, not fatal.

## 10. Optional verification tooling unavailable

- **Cause**: Docker is not installed, Chromium is not installed/responding, or a
  bounded aggregate verification run exceeds the harness wait.
- **Impact**: Compose/image, browser-smoke, or aggregate final status is unknown; it
  does not invalidate separately captured unit, package, or evidence gates.
- **Mitigation**: Keep these outcomes separate. CI installs Chromium, while Docker
  remains an optional integration check. Finalization records the observed local
  blockers instead of converting configured CI coverage into a local pass.
