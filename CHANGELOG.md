# Changelog

## 2026-08-16

### Changed

- Finalized the repository as an offline-first Monte Carlo battle/balance developer
  utility with a hybrid TypeScript engine, Python API/runtime/evidence layer, and
  shipped Next.js dashboard.
- Replaced the archived analytics-repository coupling in current documentation with
  a repository-owned telemetry protocol and disabled-default optional HTTP adapter.
- Reconciled setup, architecture, security, failure modes, roadmap, design decisions,
  and historical plans to the delivered dashboard, package-private vendored runtime,
  and explicit product/infrastructure deferrals.
- Recorded gate-specific evidence: 13 focused scanner tests; 118 Python tests with 9
  real-TSX integration skips; 24 evidence tests; 56 root Vitest tests; 36 frontend
  Vitest tests; reproducibility hash
  `6f9a43251b336bd861b7b64246dd3bdfa11f56e7ddf34cdfd28aad2135b14dbe`.
- Kept Docker, post-port Chromium final status, and a later full aggregate run
  explicitly unclaimed where local final statuses were unavailable.

### Deferred

- Parallel worker-thread/WASM simulation, multi-fighter and status-effect combat,
  agent-based economy, hosted/shareable experiments, authentication, mandatory
  external infrastructure, and storefront work.
