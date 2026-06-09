# AGENTS.md — Game Systems Sandbox

## What This Is

An RPG mechanics simulator and balancing sandbox combining a TypeScript simulation engine (combat, weighted loot rolls, XP curves, Monte Carlo simulations) with a Python FastAPI backend.

## Architecture & Layout

This project contains a hybrid stack:
- **TypeScript Engine**: In `src/simulators/`. Contains math modeling classes. Runs via Node/TypeScript toolchains.
- **Python Backend**: In `src/main.py`. Standard FastAPI server extending template health checks.
- **Tests**: 
  - `tests/test_core.py` (Python test suite running FastAPI checks).
  - `tests/test_core.spec.ts` (TypeScript test suite).

## Commands

Run commands from the repository root directory:

**Python commands**:
```bash
make install          # pip install -e ../shared-core && pip install -r requirements.txt
make dev              # python src/main.py (FastAPI on :8000)
make test             # pytest
make lint             # ruff check .
```

**TypeScript commands**:
```bash
npm install           # Install npm development packages
npm run test          # Run Vitest/Jest TS tests
npm run demo          # Execute simulated battle script in node
```

## Module Directory

- **`src/simulators/combat.ts`**: Simulates single rounds of fighter interactions (crit calculations, dodges, damage application).
- **`src/simulators/loot.ts`**: Roll outcomes against custom weighted loot table probability bounds.
- **`src/simulators/monte_carlo.ts`**: Runs nested loop iterations of fighters to compile statistical Win/Loss distributions.
- **`src/simulators/xp.ts`**: Calculates leveling boundary thresholds using exponential progression multipliers.
