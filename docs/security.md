# Security Boundaries & Rules - Game Systems Sandbox

This document outlines the security parameters, input boundaries, and execution rules for the Game Systems Sandbox.

---

## 1. Prototype Pollution & Configuration Ingestion

- **No Prototype Pollution**: When parsing user-submitted JSON configurations (such as custom fighter profiles or loot tables), validation code must block keys like `__proto__`, `constructor`, or `prototype` to prevent prototype pollution attacks in the JS/TS environment.
- **Strict Schema Checks**: Use standard Pydantic models (Python) or runtime validation libraries (TypeScript) to verify uploaded configurations against a rigid schema before merging.

---

## 2. Parameter Constraints & Numeric Bounds

- **Fighter Attribute Clamping**: Restrict input boundaries for simulation attributes:
  - `critRate` and `dodgeRate` must be clamped between `0.0` and `1.0`.
  - `hp` and `attack` must be constrained to positive, reasonable values (e.g. max `100,000`) to prevent underflows, overflows, or infinite loops.
- **Simulation Iteration Caps**: Enforce maximum batch iteration bounds for Monte Carlo runs (e.g., limit to `10,000` loops per request) to prevent resource denial-of-service (DoS) on the hosting server.

---

## 3. Environment & Token Security

- **Database Separation**: Production keys must be handled using standard Pydantic env vars.
- **No Command Executions**: RPG simulators do not require operating system commands or dynamic script generation, so spawning child shell processes is strictly prohibited.
