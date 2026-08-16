# Security — Game Systems Sandbox

Input boundaries, the subprocess trust model, and operational rules. This is a
balancing sandbox, not a multi-tenant service, but the same hygiene applies.

---

## 1. Input validation

- **Schema enforcement**: Every endpoint validates its body with Pydantic v2. Unknown/extra fields are ignored; malformed bodies return **422**.
- **Numeric bounds** (prevent overflow / DoS / infinite loops):
  - `critRate`, `dodgeRate`, `taxRate`, `volatility` ∈ [0.0, 1.0].
  - `hp > 0`, `attack ≥ 0`, `level > 0`.
  - `iterations ≤ 100,000`, `rounds ≤ 10,000`, `max_level ≤ 1,000`, loot `rolls ≤ 1,000,000`.
- **Loot item chances** clamped to [0.0, 1.0].
- These caps bound the work a single request can ask the simulator subprocess to do.

## 2. The subprocess trust model

This service **deliberately spawns child processes** (`tsx` running the TypeScript runners). That is a controlled, internal operation, not arbitrary code execution:

- **No shell**: `subprocess.run` is called with an explicit argv list and **never** `shell=True`, so there is no shell-injection surface.
- **Fixed runner set**: only the scripts in the `RUNNERS` dispatch table (shipped `*_runner.ts` files) can be executed. The user cannot choose an arbitrary script path; an unknown `kind` is rejected with a `ValidationError`.
- **Data, not code**: user input is passed as a single JSON **argument string** that the runner parses with `JSON.parse`. It is never interpolated into the command line or `eval`'d.
- **Bounded**: every call has a timeout and the inputs are size-bounded (above), so a request can't spawn an unbounded or runaway process.

## 3. Config / preset ingestion

- **Strict names**: preset/config names must match `^[A-Za-z0-9_-]+$`, which blocks path traversal (`../`) and arbitrary file writes outside `configs/`.
- **Prototype-pollution awareness**: on the TS side, inputs are read as plain data and only known fields are used; the simulators never merge user objects onto prototypes. On the Python side, configs are validated to a known shape before use.
- **Corrupt files are non-fatal**: invalid JSON under `configs/` is skipped during listing rather than crashing the endpoint.

## 4. Errors & information disclosure

- Failures map to typed errors (`ValidationError` 400, `NotFoundError` 404, `ExternalServiceError` 502) via the shared handler, returning structured JSON rather than stack traces.
- Subprocess stderr is surfaced in 502 messages to aid debugging; in a hardened deployment this should be logged server-side and redacted from client responses.

## 5. Secrets & configuration

- All configuration comes from environment variables / `.env` via `src.internal.vendor_core.config.BaseAppConfig`; secrets use `SecretStr`.
- No API keys are required to run. The app makes **no outbound network calls by
  default** — the local telemetry protocol uses a disabled publisher unless the
  optional HTTP adapter is enabled with `TELEMETRY_ENABLED`.

## 6. Operational notes

- **CORS** defaults to `*` for local development; restrict `CORS_ALLOWED_ORIGINS` in any shared deployment.
- **No auth** is built in — this is a local developer utility, not a hosted or
  multi-tenant service. Authentication and hosted experiment sharing are deferred;
  put any independently deployed instance behind an appropriate gateway.
- Telemetry, PostgreSQL, Redis, and external Celery workers are optional. The local
  SQLite/eager/disabled-telemetry path needs no external service.
- Secret and dependency scans target tracked operational text. Example environment
  values are placeholders, and no credential is required by tests, evidence, or the
  dashboard demo.
