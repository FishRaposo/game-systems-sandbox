"""API tests for the simulator endpoints.

The TypeScript bridge is mocked so these tests never spawn a Node process — they
verify request validation, dispatch wiring, response passthrough, and error
mapping. Real-subprocess behavior is covered in test_integration.py.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from src.internal.vendor_core.errors import ExternalServiceError

WARRIOR = {
    "name": "Warrior",
    "hp": 200,
    "attack": 25,
    "critRate": 0.1,
    "dodgeRate": 0.0,
}
ROGUE = {"name": "Rogue", "hp": 120, "attack": 35, "critRate": 0.3, "dodgeRate": 0.2}


# --- combat ---------------------------------------------------------------- #
def test_combat_success(client):
    fake = {"result": "Warrior hit Rogue for 23 damage", "seed": 42}
    with patch("src.main.bridge.simulate_combat", return_value=fake) as m:
        resp = client.post(
            "/simulate/combat",
            json={"attacker": WARRIOR, "defender": ROGUE, "seed": 42},
        )
    assert resp.status_code == 200
    assert resp.json() == fake
    m.assert_called_once()


def test_seeded_combat_api_preserves_bridge_response_contract(client):
    expected = {"result": "Warrior hit Rogue for 23 damage", "seed": 42}
    with patch("src.main.bridge.simulate_combat", return_value=expected):
        response = client.post(
            "/simulate/combat",
            json={"attacker": WARRIOR, "defender": ROGUE, "seed": 42},
        )
    assert response.status_code == 200
    assert response.json() == expected


def test_combat_validation_error(client):
    # hp must be > 0.
    resp = client.post(
        "/simulate/combat",
        json={"attacker": {**WARRIOR, "hp": 0}, "defender": ROGUE},
    )
    assert resp.status_code == 422


def test_combat_bridge_failure_maps_to_502(client):
    with patch(
        "src.main.bridge.simulate_combat",
        side_effect=ExternalServiceError("runner crashed"),
    ):
        resp = client.post(
            "/simulate/combat", json={"attacker": WARRIOR, "defender": ROGUE}
        )
    assert resp.status_code == 502
    assert resp.json()["error"] == "EXTERNAL_SERVICE_ERROR"


# --- monte carlo ----------------------------------------------------------- #
def test_monte_carlo_success(client):
    fake = {"f1_wins": 600, "f2_wins": 400, "draws": 0, "win_rate_f1": 0.6}
    with patch("src.main.bridge.simulate_monte_carlo", return_value=fake):
        resp = client.post(
            "/simulate/monte-carlo",
            json={"f1": WARRIOR, "f2": ROGUE, "iterations": 1000, "seed": 1},
        )
    assert resp.status_code == 200
    assert resp.json()["win_rate_f1"] == 0.6


def test_monte_carlo_iterations_bounds(client):
    resp = client.post(
        "/simulate/monte-carlo",
        json={"f1": WARRIOR, "f2": ROGUE, "iterations": 0},
    )
    assert resp.status_code == 422


# --- loot ------------------------------------------------------------------ #
def test_loot_success(client):
    fake = {"result": "gold_coin", "seed": 1}
    with patch("src.main.bridge.roll_loot_table", return_value=fake):
        resp = client.post(
            "/simulate/loot",
            json={"table": [{"id": "gold_coin", "chance": 1.0}], "seed": 1},
        )
    assert resp.status_code == 200
    assert resp.json()["result"] == "gold_coin"


def test_loot_invalid_chance(client):
    resp = client.post(
        "/simulate/loot",
        json={"table": [{"id": "x", "chance": 1.5}]},
    )
    assert resp.status_code == 422


def test_loot_reserved_no_drop_key_is_rejected_before_the_bridge(client):
    response = client.post(
        "/simulate/loot",
        json={"table": [{"id": "__none__", "chance": 1.0}]},
    )
    assert response.status_code == 422


def test_loot_total_probability_cannot_exceed_one(client):
    response = client.post(
        "/simulate/loot",
        json={
            "table": [
                {"id": "first", "chance": 0.8},
                {"id": "second", "chance": 0.3},
            ]
        },
    )
    assert response.status_code == 422


# --- xp -------------------------------------------------------------------- #
def test_xp_success(client):
    fake = {"level": 10, "threshold": 3162}
    with patch("src.main.bridge.calculate_xp", return_value=fake) as m:
        resp = client.post(
            "/simulate/xp", json={"level": 10, "base": 100, "exponent": 1.5}
        )
    assert resp.status_code == 200
    assert resp.json()["threshold"] == 3162
    # base/exponent forwarded.
    _, kwargs = m.call_args
    assert kwargs["base"] == 100
    assert kwargs["exponent"] == 1.5


def test_xp_invalid_level(client):
    resp = client.post("/simulate/xp", json={"level": 0})
    assert resp.status_code == 422


# --- economy --------------------------------------------------------------- #
def test_economy_success(client):
    fake = {"totalInflation": 1.5, "netFlow": 1000, "rounds": []}
    econ_config = {
        "players": 100,
        "startingGold": 500,
        "goldPerRound": 120,
        "flatSinkPerRound": 40,
        "taxRate": 0.01,
    }
    with patch("src.main.bridge.simulate_economy", return_value=fake):
        resp = client.post(
            "/simulate/economy",
            json={"config": econ_config, "rounds": 50, "seed": 42},
        )
    assert resp.status_code == 200
    assert resp.json()["totalInflation"] == 1.5


def test_economy_invalid_tax_rate(client):
    econ_config = {
        "players": 100,
        "startingGold": 500,
        "goldPerRound": 120,
        "flatSinkPerRound": 40,
        "taxRate": 2.0,  # > 1.0
    }
    resp = client.post("/simulate/economy", json={"config": econ_config})
    assert resp.status_code == 422


# --- balance compare ------------------------------------------------------- #
def test_balance_compare_success(client):
    fake = {
        "diff": {"winRateF1": 0.3},
        "verdict": "Config favors f1",
        "a": {"result": {"winRateF1": 0.6}},
        "b": {"result": {"winRateF1": 0.9}},
    }
    side_a = {"label": "baseline", "f1": WARRIOR, "f2": ROGUE}
    side_b = {"label": "buff", "f1": {**WARRIOR, "attack": 40}, "f2": ROGUE}
    with patch("src.main.bridge.compare_balance", return_value=fake):
        resp = client.post(
            "/balance/compare",
            json={"a": side_a, "b": side_b, "iterations": 1000, "seed": 1},
        )
    assert resp.status_code == 200
    assert resp.json()["diff"]["winRateF1"] == 0.3


def test_balance_compare_validation_error(client):
    resp = client.post("/balance/compare", json={"a": {}, "b": {}})
    assert resp.status_code == 422


# --- run history records ---------------------------------------------------- #
def test_monte_carlo_records_run(client):
    fake = {"f1_wins": 600, "f2_wins": 400, "draws": 0, "win_rate_f1": 0.6}
    with patch("src.main.bridge.simulate_monte_carlo", return_value=fake):
        with patch("src.main.run_history.record") as rec:
            client.post(
                "/simulate/monte-carlo",
                json={"f1": WARRIOR, "f2": ROGUE, "iterations": 100},
            )
            rec.assert_called_once()
            assert rec.call_args[0][0] == "monte-carlo"


def test_recorded_run_adds_deterministic_runtime_metadata(client):
    fake = {"f1_wins": 6, "f2_wins": 4, "draws": 0, "win_rate_f1": 0.6}
    with (
        patch("src.main.bridge.simulate_monte_carlo", return_value=fake),
        patch("src.main.run_history.record") as record,
    ):
        response = client.post(
            "/simulate/monte-carlo",
            json={"f1": WARRIOR, "f2": ROGUE, "iterations": 10, "seed": 7},
        )

    assert response.status_code == 200
    metadata = record.call_args[0][1]["metadata"]
    assert metadata["seed"] == 7
    assert metadata["simulator_kind"] == "monte-carlo"
    assert len(metadata["config_hash"]) == 64
    assert metadata["duration_ms"] >= 0
    assert metadata["backend"] in {"sqlite", "in-memory", "postgresql"}


@pytest.mark.parametrize(
    "path,payload",
    [
        ("/simulate/combat", {"attacker": WARRIOR, "defender": ROGUE}),
        (
            "/simulate/monte-carlo",
            {"f1": WARRIOR, "f2": ROGUE, "iterations": 10},
        ),
        ("/simulate/loot", {"table": [{"id": "x", "chance": 1.0}]}),
        ("/simulate/xp", {"level": 5}),
    ],
)
def test_endpoints_do_not_emit_telemetry_when_disabled(client, path, payload):
    # Telemetry disabled by default -> emit returns False, no exception.
    fakes = {
        "/simulate/combat": ("simulate_combat", {"result": "ok"}),
        "/simulate/monte-carlo": (
            "simulate_monte_carlo",
            {"f1_wins": 5, "f2_wins": 5, "draws": 0, "win_rate_f1": 0.5},
        ),
        "/simulate/loot": ("roll_loot_table", {"result": "x"}),
        "/simulate/xp": ("calculate_xp", {"level": 5, "threshold": 1118}),
    }
    fn_name, fake = fakes[path]
    with patch(f"src.main.bridge.{fn_name}", return_value=fake):
        resp = client.post(path, json=payload)
    assert resp.status_code == 200
