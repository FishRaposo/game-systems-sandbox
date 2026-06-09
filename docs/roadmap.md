# Project Roadmap - Game Systems Sandbox

This document outlines the milestones and roadmap of features for the Game Systems Sandbox.

---

## Milestone 1: Math Simulation Core (Completed)
- **Combat Simulation Round Logic**: Dodges, crits, and health deductions.
- **Weighted Loot Rolls**: Cumulative probability array matching.
- **Monte Carlo Battle Simulator**: Nested balance loops.
- **XP Progression**: Exponential curve checks.

---

## Milestone 2: Interactive Sandbox Dashboard (Planned)
- **Visual Sandbox Web App**: Build a dashboard (under a frontend directory) enabling users to modify Fighter stats in real-time.
- **Live Monte Carlo Charts**: Render combat win/loss outcomes as pie charts and loot drop distributions as histogram bars.
- **Level Curve Visualizer**: An interactive line chart displaying experience thresholds across levels, with sliders to adjust exponent multipliers.
- **Simulated Battle Visualizer**: A text feed rendering round-by-round combat updates with custom sprites or avatar graphics.

---

## Milestone 3: Parallel Web Workers & Custom Configuration (Future)
- **Web Worker Threading**: Offload bulk Monte Carlo iterations (e.g. 100,000+ battles) to browser Web Workers or Node worker threads to prevent UI lockup.
- **Configuration Database Storage**: Save custom fighter profiles and custom loot tables to PostgreSQL.
- **Analytics Stream Integration**: Push simulation performance telemetry (simulation speed, event rates) directly to the Real-Time Analytics Stack via WebSockets.
