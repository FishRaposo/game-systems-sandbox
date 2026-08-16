"""Unit tests for the Python<->TS bridge dispatch.

subprocess.run is mocked so these tests never spawn Node — they verify the
dispatch table, argument shaping, JSON parsing, and error mapping.
"""

from __future__ import annotations

import subprocess
from unittest.mock import MagicMock, patch

import pytest

from src import bridge
from src.internal.vendor_core.errors import ExternalServiceError, ValidationError


def _proc(returncode=0, stdout="{}", stderr=""):
    m = MagicMock()
    m.returncode = returncode
    m.stdout = stdout
    m.stderr = stderr
    return m


def test_runners_table_covers_all_simulators():
    assert set(bridge.RUNNERS) == {
        "combat",
        "monte-carlo",
        "loot",
        "xp",
        "economy",
        "balance",
    }


def test_run_simulator_unknown_kind_raises_validation():
    with pytest.raises(ValidationError):
        bridge.run_simulator("nonsense", {})


def test_run_simulator_dispatches_correct_runner():
    captured = {}

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        return _proc(stdout='{"ok": true}')

    with patch("src.bridge.subprocess.run", side_effect=fake_run):
        result = bridge.run_simulator("economy", {"rounds": 5})
    assert result == {"ok": True}
    assert any("economy_runner.ts" in str(part) for part in captured["cmd"])


def test_combat_wrapper_shapes_args():
    with patch(
        "src.bridge.subprocess.run", return_value=_proc(stdout='{"result":"hit"}')
    ) as m:
        out = bridge.simulate_combat({"name": "A"}, {"name": "B"}, seed=7)
    assert out == {"result": "hit"}
    # The JSON arg is the last token; ensure it carries the fighters + seed.
    args_json = m.call_args[0][0][-1]
    assert '"attacker"' in args_json
    assert '"seed": 7' in args_json


def test_seeded_bridge_contract_preserves_runner_and_response_keys():
    """A seeded bridge call keeps the established combat response shape intact."""
    expected = {"result": "Warrior hit Rogue for 23 damage", "seed": 42}
    with patch(
        "src.bridge.subprocess.run",
        return_value=_proc(
            stdout='{"result":"Warrior hit Rogue for 23 damage","seed":42}'
        ),
    ):
        assert (
            bridge.simulate_combat({"name": "Warrior"}, {"name": "Rogue"}, seed=42)
            == expected
        )


def test_nonzero_exit_maps_to_external_service_error():
    with patch(
        "src.bridge.subprocess.run",
        return_value=_proc(returncode=1, stderr="boom"),
    ):
        with pytest.raises(ExternalServiceError, match="boom"):
            bridge.simulate_combat({"name": "A"}, {"name": "B"})


def test_invalid_json_maps_to_external_service_error():
    with patch(
        "src.bridge.subprocess.run",
        return_value=_proc(stdout="not json at all"),
    ):
        with pytest.raises(ExternalServiceError, match="non-JSON"):
            bridge.calculate_xp(10)


@pytest.mark.parametrize("stdout", ["null", "[]", '"not an object"'])
def test_non_object_json_maps_to_external_service_error(stdout):
    """Runner responses are JSON objects, never primitives or arrays."""
    with patch("src.bridge.subprocess.run", return_value=_proc(stdout=stdout)):
        with pytest.raises(ExternalServiceError, match="JSON object"):
            bridge.calculate_xp(10)


def test_timeout_maps_to_external_service_error():
    with patch(
        "src.bridge.subprocess.run",
        side_effect=subprocess.TimeoutExpired(cmd="tsx", timeout=30),
    ):
        with pytest.raises(ExternalServiceError, match="timed out"):
            bridge.simulate_monte_carlo({}, {}, 100)


def test_missing_node_maps_to_external_service_error():
    with patch(
        "src.bridge.subprocess.run",
        side_effect=FileNotFoundError("npx not found"),
    ):
        with pytest.raises(ExternalServiceError, match="runtime not available"):
            bridge.calculate_xp(10)


def test_parses_last_json_line_ignoring_noise():
    noisy = 'tsx warning: experimental\n\n{"threshold": 100}\n'
    with patch("src.bridge.subprocess.run", return_value=_proc(stdout=noisy)):
        out = bridge.calculate_xp(1)
    assert out == {"threshold": 100}


def test_missing_runner_script_raises(tmp_path):
    with pytest.raises(ExternalServiceError, match="not found"):
        bridge.run_ts_script("nope_runner.ts", {})
