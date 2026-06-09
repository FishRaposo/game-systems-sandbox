# Key Technical Decisions - Game Systems Sandbox

This document details the key technical design choices and trade-offs made in the creation of the Game Systems Sandbox.

---

## 1. TypeScript for Simulation Core (`src/simulators/`)

- **Decision**: Implement core RPG math and simulation mechanics (combat, loot drops, leveling curves) in TypeScript instead of Python.
- **Rationale**: 
  - RPG balancing simulations are ultimately intended to integrate into game clients (often built on web technologies or TS-based engines).
  - TypeScript provides fast execution speeds inside Node.js, making bulk Monte Carlo simulations efficient.
- **Trade-offs**: Requires setting up dual-language compile tools (npm/package.json alongside Python virtualenvs) within the same repository.

---

## 2. In-Memory Object Cloning in Monte Carlo Loops (`monte_carlo.ts`)

- **Decision**: Clone entity parameters inside the battle loop using shallow object spreading (`{ ...f1 }`) before starting each fight simulation.
- **Rationale**: JavaScript objects are passed by reference. If the simulation modified the source fighter object parameters (like `hp`), subsequent iterations would start with dead or damaged fighters. Copying the state isolates each battle instance.
- **Trade-offs**: Shallow copy works because `Fighter` contains only primitive values (number, string). If complex nested properties are added later, deep-cloning (e.g. using `structuredClone`) will be required.

---

## 3. Pure Functional Mechanics Design (`combat.ts` & `loot.ts`)

- **Decision**: Keep combat round execution (`simulateRound`) and loot rolls (`rollLoot`) as pure functions that return outcome descriptors, rather than instantiating heavy stateful classes.
- **Rationale**: Simplifies unit testing and verification. Mocking stats is simple, and testing expected crit rates or dodge ratios requires zero configuration setup.

---

## 4. Hybrid Python API Backend (`src/main.py`)

- **Decision**: Maintain a FastAPI Python server alongside the TypeScript math files.
- **Rationale**: Standardizes service orchestration across the workspace map, allowing the sandbox to check database and cache health using `shared-core` and report telemetry metrics to downstream projects.
