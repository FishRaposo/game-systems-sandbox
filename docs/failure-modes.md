# Failure Modes & Mitigation - Game Systems Sandbox

This document details anticipated failure modes, detection strategies, and mitigation pathways for the Game Systems Sandbox.

---

## 1. Infinite Battle Loops (Dodge/Defensive Lock)

- **Cause**: Two fighters are configured with high dodge rates (e.g., `dodgeRate=1.0`) or zero attack power (`attack=0`).
- **Impact**: The `while` loop in `runBattleSimulation` runs infinitely, causing a thread lock on the Node.js or Python process, freezing the execution thread.
- **Detection**:
  - Task execution timeout blocks.
  - CPU utilization spikes to 100% on a single thread.
- **Mitigation**: Enforce a maximum round limit (e.g., `maxRounds=1000`) inside the battle loop. If the limit is reached without a winner, terminate the loop and log a draw.
- **Future Fix**: Validate fighter configurations before starting simulations, rejecting stats where both entities have zero attack values.

---

## 2. Misconfigured Loot Table Probability Weights

- **Cause**: A loot table config array contains item probabilities that do not sum to 1.0 (e.g., summing to 0.7 or 1.5).
- **Impact**:
  - *Sum < 1.0*: Rolls returning values between the sum and 1.0 yield `null` (no drop), which may be unintended.
  - *Sum > 1.0*: Items placed at the end of the array can never be selected, as the random roller matches early boundaries first.
- **Detection**: Running simulations showing unequal distribution curves or complete absence of rare items in log runs.
- **Mitigation**: The loot roller returns `null` gracefully when no item is selected, preventing crash exceptions.
- **Future Fix**: Implement a validation helper that checks loot table weights, throwing warnings if the sum diverges from 1.0.

---

## 3. Numeric Overflow in Exponential Curves

- **Cause**: Evaluating experience thresholds for extremely high character levels (e.g. `level=1000000`) using exponential formulas.
- **Impact**: Return values exceed maximum safe integer limits (`Number.MAX_SAFE_INTEGER` in JavaScript), resulting in precision loss or infinity returns.
- **Detection**: API queries return values equal to `Infinity` or negative integers due to overflow conditions.
- **Mitigation**: Limit level inputs to standard RPG ranges (e.g. max level 100) inside validation schemas.
- **Future Fix**: Use arbitrary-precision libraries (e.g. `BigInt` in JavaScript) if massive leveling scales are required.
