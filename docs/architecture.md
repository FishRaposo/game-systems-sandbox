# Architectural Design - Game Systems Sandbox

This document details the architectural layout, component maps, and execution lifecycles of the Game Systems Sandbox.

---

## 1. System Overview

The sandbox operates as a hybrid architecture:
1. **TypeScript Simulation Core (`src/simulators/`)**: Focuses on performance-critical math computations, probability distributions (loot), and Monte Carlo iterations.
2. **Python API Backend (`src/main.py`)**: Integrates the simulator into the shared microservice cluster. It exposes metrics query routes and connects to Redis and PostgreSQL.

---

## 2. Component Diagram

```mermaid
graph TD
    subgraph Client/Dev Runner
        Demo[npm run demo] --> TS[TypeScript Engine]
        TS --> Combat[combat.ts]
        TS --> Loot[loot.ts]
        TS --> MC[monte_carlo.ts]
        TS --> XP[xp.ts]
    end

    subgraph Service API src/
        APIServer[main.py FastAPI] --> Config[config.py]
    end

    subgraph Infrastructure
        APIServer --> DB[PostgreSQL]
        APIServer --> Redis[Redis]
    end
```

---

## 3. Monte Carlo Simulation Sequence

```mermaid
sequenceDiagram
    participant Runner as npm run demo / test_runner
    participant MC as monte_carlo.ts
    participant Combat as combat.ts

    Runner->>MC: runBattleSimulation(Fighter1, Fighter2, simulations=1000)
    loop i = 0 to 1000
        MC->>MC: Clone Fighter states
        loop hp > 0 for both
            MC->>Combat: simulateRound(F1, F2)
            Combat-->>MC: Round outcome string & modified HP
            Note over MC: Check HP limits
            MC->>Combat: simulateRound(F2, F1)
            Combat-->>MC: Round outcome string & modified HP
        end
        Note over MC: Increment winner count
    end
    MC-->>Runner: Win/Loss distributions (Fighter 1 Wins, Fighter 2 Wins)
```

---

## 4. Component Breakdown

### 4.1 TypeScript Math Engine
- **`combat.ts`**: Implements turn-based calculations. Evaluates random outcomes for dodge checks and critical hits before applying damage.
- **`loot.ts`**: Resolves items from a weighted array configuration using cumulative chance selection bounds.
- **`monte_carlo.ts`**: Runs nested loops simulating complete battle sequences. It isolates entities via deep-copying to run independent combat executions.
- **`xp.ts`**: Calculates leveling targets using exponential curves.

### 4.2 Python API Server (`src/main.py`)
- **FastAPI**: Runs a standardized microservice API checking connection health of shared systems.
- **Integrations**: Connects to `shared-core` database pooling and structured logging.
