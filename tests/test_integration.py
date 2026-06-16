"""End-to-end integration tests that run the REAL TypeScript simulators.

These spawn `npx tsx` subprocesses, so they are skipped automatically when Node
is unavailable. They verify the full Python->TS->JSON round trip and that seeded
runs are reproducible across the language boundary.
"""

from __future__ import annotations

from conftest import requires_node

from src import bridge

WARRIOR = {
    "name": "Warrior",
    "hp": 200,
    "attack": 25,
    "defense": 8,
    "critRate": 0.1,
    "dodgeRate": 0.0,
}
ROGUE = {
    "name": "Rogue",
    "hp": 120,
    "attack": 35,
    "defense": 2,
    "critRate": 0.3,
    "dodgeRate": 0.2,
}


@requires_node
def test_combat_real_subprocess():
    out = bridge.simulate_combat(WARRIOR, ROGUE, seed=42)
    assert "result" in out
    assert out["seed"] == 42


@requires_node
def test_combat_deterministic_across_calls():
    a = bridge.simulate_combat(WARRIOR, ROGUE, seed=123)
    b = bridge.simulate_combat(WARRIOR, ROGUE, seed=123)
    assert a["result"] == b["result"]


@requires_node
def test_monte_carlo_real_subprocess():
    out = bridge.simulate_monte_carlo(WARRIOR, ROGUE, 200, seed=7)
    assert out["f1_wins"] + out["f2_wins"] + out["draws"] == 200
    assert 0.0 <= out["win_rate_f1"] <= 1.0


@requires_node
def test_xp_real_subprocess_golden():
    out = bridge.calculate_xp(10)
    assert out["threshold"] == 3162


@requires_node
def test_xp_curve_real_subprocess():
    out = bridge.calculate_xp(5, max_level=5)
    assert "curve" in out
    assert len(out["curve"]) == 5


@requires_node
def test_loot_many_real_subprocess():
    out = bridge.roll_loot_table(
        [{"id": "common", "chance": 0.7}, {"id": "rare", "chance": 0.3}],
        rolls=1000,
        seed=42,
    )
    dist = out["distribution"]
    assert dist["rolls"] == 1000
    total = sum(dist["counts"].values())
    assert total == 1000


@requires_node
def test_loot_single_roll_returns_distribution():
    # A single roll must still return a `distribution` (not a bare `result`) so
    # the loot page never renders an empty "no rolls yet" state after success.
    out = bridge.roll_loot_table(
        [{"id": "common", "chance": 1.0}],
        rolls=1,
        seed=42,
    )
    dist = out["distribution"]
    assert dist["rolls"] == 1
    assert sum(dist["counts"].values()) == 1


@requires_node
def test_economy_real_subprocess():
    out = bridge.simulate_economy(
        {
            "players": 100,
            "startingGold": 500,
            "goldPerRound": 120,
            "flatSinkPerRound": 40,
            "taxRate": 0.01,
            "goodsSupply": 10000,
        },
        rounds=20,
        seed=42,
    )
    assert len(out["rounds"]) == 20
    assert out["totalInflation"] > 0  # sources outpace sinks


@requires_node
def test_balance_compare_real_subprocess():
    out = bridge.compare_balance(
        {"label": "baseline", "f1": WARRIOR, "f2": ROGUE},
        {"label": "buff", "f1": {**WARRIOR, "attack": 50}, "f2": ROGUE},
        iterations=500,
        seed=42,
    )
    assert out["diff"]["winRateF1"] > 0  # buffing f1 raises its win rate
    assert "favors f1" in out["verdict"]
