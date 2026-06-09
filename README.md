# Game Systems Sandbox

![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-3178c6?logo=typescript&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776ab?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white)
![Vitest](https://img.shields.io/badge/Vitest-tested-6e9f18?logo=vitest&logoColor=white)

## A TypeScript + Python hybrid sandbox for simulating, testing, and balancing core RPG game mechanics — combat rounds, loot drops, XP curves, and Monte Carlo battle analysis.

---

## Why This Exists

Game balance is an empirical problem. You can't reason from first principles about whether a 15% crit rate is too powerful against a 20% dodge tank — you simulate thousands of fights and look at the win-rate distribution. This project implements the core primitives needed for that kind of analysis: a combat round engine, weighted loot table rolls, XP progression curves, and a Monte Carlo harness that runs N battles and returns statistical outcomes.

The secondary goal is demonstrating TypeScript simulation logic exposed through a Python FastAPI bridge — a pattern where the simulation math lives in TS (where it can be tested in-browser or server-side), and the HTTP interface lives in Python (consistent with the rest of the portfolio).

## What It Demonstrates

- **Combat engine** — `simulateRound(attacker, defender)` applies dodge check (`Math.random() < dodgeRate`), critical hit multiplier (`attack × 2` on crit), and HP reduction; returns a formatted round log string
- **Weighted loot drops** — `rollLoot(lootTable)` implements a cumulative probability scan: iterates items in order, accumulating `chance` values, returns the first item where the roll falls under the cumulative threshold
- **XP curve math** — `calculateXpThreshold(level)` computes `⌊100 × level^1.5⌋`, producing an exponential progression curve (level 1 → 100 XP, level 10 → 3162 XP, level 50 → 35,355 XP)
- **Monte Carlo analysis** — `runMonteCarlo(f1, f2, iterations)` runs N full combat simulations between two fighters, returning `{f1_wins, f2_wins, draws, win_rate_f1}` for balance analysis
- **Python API bridge** — `src/bridge.py` calls the TypeScript simulators via `subprocess` + `tsx`, exposing them through FastAPI endpoints (`POST /simulate/combat`, `/simulate/monte-carlo`, `/simulate/loot`, `/simulate/xp`)
- **Vitest test suite** — TypeScript unit tests validate all four simulators with deterministic seeds and edge case coverage

## Simulators

### Combat (`src/simulators/combat.ts`)

Models a single combat round between two `Fighter` entities:

```typescript
interface Fighter {
  name: string;
  hp: number;
  attack: number;
  defense: number;
  critRate: number;   // 0.0–1.0 probability of critical hit (2× damage)
  dodgeRate: number;  // 0.0–1.0 probability of evading the attack entirely
}
```

`simulateRound(attacker, defender)` — applies dodge check first, then crit roll, then deals `attack` (or `attack × 2`) damage. Returns a human-readable round log.

### Loot Tables (`src/simulators/loot.ts`)

Weighted probability loot drops:

```typescript
interface LootItem { id: string; chance: number; }

rollLoot([
  { id: "common_sword",  chance: 0.60 },
  { id: "rare_shield",   chance: 0.30 },
  { id: "epic_amulet",   chance: 0.09 },
  { id: "legendary_orb", chance: 0.01 },
])
// → "common_sword" ~60% of the time
```

### XP Progression (`src/simulators/xp.ts`)

Exponential level thresholds: `calculateXpThreshold(level) = ⌊100 × level^1.5⌋`

| Level | XP Threshold |
|-------|-------------|
| 1 | 100 |
| 5 | 1,118 |
| 10 | 3,162 |
| 20 | 8,944 |
| 50 | 35,355 |
| 100 | 100,000 |

### Monte Carlo (`src/simulators/monte_carlo.ts`)

`runMonteCarlo(fighter1, fighter2, iterations)` — runs N full multi-round fights (until one fighter reaches 0 HP), returns win/loss statistics and win rate for balance analysis.

## Architecture

```mermaid
graph TD
    Client["HTTP Client"] --> API["FastAPI\nsrc/main.py"]
    API --> Bridge["Python Bridge\nsrc/bridge.py"]
    Bridge -->|"subprocess + tsx"| Combat["combat.ts"]
    Bridge -->|"subprocess + tsx"| MonteCarlo["monte_carlo.ts"]
    Bridge -->|"subprocess + tsx"| Loot["loot.ts"]
    Bridge -->|"subprocess + tsx"| XP["xp.ts"]
    API --> DB["PostgreSQL\nshared-core"]
    API --> Redis["Redis\nshared-core"]
```

## Directory Structure

```text
game-systems-sandbox/
├── src/
│   ├── simulators/           # TypeScript RPG Mechanics
│   │   ├── combat.ts         # Round-by-round combat engine
│   │   ├── loot.ts           # Weighted loot drop calculator
│   │   ├── monte_carlo.ts    # Monte Carlo battle simulator
│   │   └── xp.ts             # Exponential XP threshold calculator
│   ├── main.py               # Python FastAPI entrypoint
│   ├── bridge.py             # TypeScript ↔ Python subprocess bridge
│   ├── config.py             # AppConfig (pydantic-settings)
│   └── errors.py             # Error mapping
├── tests/
│   ├── combat.test.ts        # Vitest: combat round mechanics
│   ├── loot.test.ts          # Vitest: loot probability distribution
│   ├── xp.test.ts            # Vitest: XP threshold calculations
│   ├── monte_carlo.test.ts   # Vitest: Monte Carlo outcome statistics
│   ├── test_core.spec.ts     # Vitest: TypeScript core integration
│   └── test_core.py          # Pytest: Python API tests
├── examples/
│   └── run_demo.ts           # TypeScript demo: all simulators in sequence
├── docs/                     # Architecture, design decisions, failure modes
├── package.json              # npm scripts + Vitest + tsx dependencies
└── Makefile                  # Developer shortcuts
```

## Local Setup

```bash
# Enter the project directory
cd game-systems-sandbox

# Install TypeScript dependencies
npm install

# Copy environment template
cp .env.example .env

# Start PostgreSQL and Redis
make docker-up

# Install shared-core and Python dependencies
make install

# Run the Python API server
make dev
# API starts at http://localhost:8000
```

### Prerequisites

- Python 3.10+
- Node.js 18+ and npm
- Docker and Docker Compose
- `shared-core` cloned as a sibling directory

## Demo

```bash
npm run demo
```

Runs `examples/run_demo.ts`, which:

1. Simulates a 10-round combat between a Warrior (high HP) and a Rogue (high crit rate)
2. Rolls a loot table 20 times and shows the distribution
3. Prints XP thresholds for levels 1–20
4. Runs 1000 Monte Carlo battles and reports win rates

```bash
make demo   # Python API demo via examples/run_demo.py
npm test    # Run Vitest test suite
```

## API Reference

### `POST /simulate/combat`

Run a single round of combat between two fighters.

**Request:**
```json
{
  "attacker": {"name": "Warrior", "hp": 200, "attack": 25, "critRate": 0.1, "dodgeRate": 0.0},
  "defender": {"name": "Rogue",   "hp": 120, "attack": 35, "critRate": 0.3, "dodgeRate": 0.2}
}
```

**Response:**
```json
{"result": "Warrior hit Rogue for 25 damage (Crit: false). Rogue HP left: 95"}
```

### `POST /simulate/monte-carlo`

Run N full battles and get win-rate statistics.

**Request:**
```json
{"f1": {...}, "f2": {...}, "iterations": 1000}
```

**Response:**
```json
{"f1_wins": 623, "f2_wins": 371, "draws": 6, "win_rate_f1": 0.623}
```

### `POST /simulate/loot`

Roll a loot table once.

**Request:**
```json
{"table": [{"id": "sword", "chance": 0.7}, {"id": "shield", "chance": 0.3}]}
```

### `POST /simulate/xp`

Calculate XP threshold for a given level.

**Request:** `{"level": 10}` → **Response:** `{"threshold": 3162}`

### `GET /health`

```json
{"status": "healthy", "service": "game-systems-sandbox"}
```

## Tests

```bash
npm test        # Vitest — TypeScript simulator unit tests
make test       # Pytest — Python API tests
```

TypeScript test coverage:
- Combat: dodge prevents damage, crits deal 2× attack, HP floored at 0
- Loot: `rollLoot` always returns an item when total chance = 1.0, returns null when table is empty
- XP: `calculateXpThreshold(1) === 100`, `calculateXpThreshold(10) === 3162`
- Monte Carlo: total outcomes (f1_wins + f2_wins + draws) equals iterations

## Known Limitations

- **Bridge via subprocess** — `bridge.py` spawns a new `tsx` process per API call. This works for demos but adds ~100–300ms latency per request. A persistent Node.js worker or WASM compilation would be faster in production.
- **No seeded randomness** — simulation results are non-deterministic. For reproducible balance tests, a seeded PRNG (e.g., `seedrandom`) should replace `Math.random()`.
- **Monte Carlo is single-threaded** — N iterations run synchronously in one TypeScript process. Worker threads or WebAssembly compilation would enable parallel execution.
- **No game state persistence** — fight history and loot outcomes are not stored. PostgreSQL integration is planned.

## Roadmap

- [x] **Phase 0** — TypeScript simulators (combat, loot, XP, Monte Carlo), Python API bridge, Vitest tests
- [ ] **Phase 1** — Seeded PRNG for reproducible simulations, deterministic test mode
- [ ] **Phase 2** — PostgreSQL game state persistence, fight history API
- [ ] **Phase 3** — Web UI with real-time combat replay visualization
- [ ] **Phase 4** — Multi-fighter party combat, status effects (poison, stun, regen)

See [docs/roadmap.md](docs/roadmap.md) for detailed milestone breakdowns.

## Related Projects

- **[rag-evaluation-lab](../rag-evaluation-lab/)** — shares the Monte Carlo evaluation pattern for measuring AI system quality

## License

MIT
