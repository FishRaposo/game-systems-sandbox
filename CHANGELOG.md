# Changelog

## 2026-08-16

### Changed

- Hardened final-review contracts: canonical evidence now pins every offline
  setting before lazy application imports; config/preset validation reuses the
  simulator request schemas; dashboard fallback is limited to actual fetch
  connection failures; and disabled Redis is reported without degrading health.
- Reconciled the Node 20 engine requirement, default offline task registry,
  intentional optional `docparse.py` scope, and visible browser-demo caps (5,000
  Monte Carlo fights / 200,000 loot rolls).
- Finalized the repository as an offline-first Monte Carlo battle/balance developer
  utility with a hybrid TypeScript engine, Python API/runtime/evidence layer, and
  shipped Next.js dashboard.
- Replaced the archived analytics-repository coupling in current documentation with
  a repository-owned telemetry protocol and disabled-default optional HTTP adapter.
- Reconciled setup, architecture, security, failure modes, roadmap, design decisions,
  and historical plans to the delivered dashboard, package-private vendored runtime,
  and explicit product/infrastructure deferrals.
- Recorded gate-specific evidence: 14 focused release-contract tests; 173 Python
  tests with the real-TSX integrations executed; 25 evidence tests; 56 root Vitest tests; 39 frontend
  Vitest tests; reproducibility hash
  `6f9a43251b336bd861b7b64246dd3bdfa11f56e7ddf34cdfd28aad2135b14dbe`.
- Kept Docker, post-port Chromium final status, and a later full aggregate run
  explicitly unclaimed where local final statuses were unavailable.

### Deferred

- Parallel worker-thread/WASM simulation, multi-fighter and status-effect combat,
  agent-based economy, hosted/shareable experiments, authentication, mandatory
  external infrastructure, and storefront work.
