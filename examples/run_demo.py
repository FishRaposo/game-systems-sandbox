"""Python-side demo: drives the TypeScript simulators through the bridge.

Runs fully offline and deterministically (fixed seeds). Requires a Node.js/`tsx`
runtime to be available, since the bridge shells out to the TS runners.

    python examples/run_demo.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import bridge  # noqa: E402

SEED = 42


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main() -> int:
    print("######## Game Systems Sandbox — Python bridge demo ########")

    warrior = {
        "name": "Warrior",
        "hp": 200,
        "attack": 25,
        "defense": 8,
        "critRate": 0.1,
        "dodgeRate": 0.05,
    }
    rogue = {
        "name": "Rogue",
        "hp": 120,
        "attack": 35,
        "defense": 2,
        "critRate": 0.3,
        "dodgeRate": 0.2,
    }

    section("1. Combat round")
    combat = bridge.simulate_combat(warrior, rogue, seed=SEED)
    print("  " + combat["result"])

    section("2. Monte Carlo (1000 fights)")
    mc = bridge.simulate_monte_carlo(warrior, rogue, 1000, seed=SEED)
    print(
        f"  Warrior wins: {mc['f1_wins']}  Rogue wins: {mc['f2_wins']}  "
        f"Draws: {mc['draws']}  Win rate f1: {mc['win_rate_f1']:.1%}"
    )

    section("3. Loot distribution (1000 rolls)")
    loot = bridge.roll_loot_table(
        [
            {"id": "gold_coin", "chance": 0.5},
            {"id": "iron_sword", "chance": 0.25},
            {"id": "legendary_orb", "chance": 0.01},
        ],
        rolls=1000,
        seed=SEED,
    )
    for item, rate in loot["distribution"]["rates"].items():
        print(f"  {item:<16} {rate:.1%}")

    section("4. XP curve")
    xp = bridge.calculate_xp(10, max_level=10)
    for point in xp["curve"]:
        print(f"  Level {point['level']:>2} -> {point['threshold']:>6} XP")

    section("5. Economy (50 rounds)")
    econ = bridge.simulate_economy(
        {
            "players": 100,
            "startingGold": 500,
            "goldPerRound": 120,
            "flatSinkPerRound": 40,
            "taxRate": 0.01,
            "volatility": 0.05,
            "goodsSupply": 10000,
        },
        rounds=50,
        seed=SEED,
    )
    print(
        f"  Total inflation: {econ['totalInflation']:.1%}  Net flow: {econ['netFlow']}"
    )

    section("6. Balance compare (baseline vs warrior +15 attack)")
    cmp = bridge.compare_balance(
        {"label": "baseline", "f1": warrior, "f2": rogue},
        {"label": "warrior_buff", "f1": {**warrior, "attack": 40}, "f2": rogue},
        iterations=1000,
        seed=SEED,
    )
    print(f"  {cmp['verdict']}")

    print("\n######## Demo complete ########")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
