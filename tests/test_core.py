"""Core API tests — health, presets, config import/export, run history.

Simulator endpoints are covered in test_api.py with the bridge mocked.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch


def test_health_endpoint():
    mock_db = MagicMock()
    mock_redis = MagicMock()
    mock_redis.ping.return_value = True

    with (
        patch("src.main.db_manager", mock_db),
        patch("src.main.redis_manager", mock_redis),
    ):
        from fastapi.testclient import TestClient

        from src.main import app

        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert "status" in data
            assert "dependencies" in data
            assert "version" in data
            assert "uptime_seconds" in data


def test_health_treats_disabled_redis_as_not_required():
    from fastapi.testclient import TestClient

    from src.main import app
    from src.runtime import RedisAdapter

    mock_db = MagicMock()
    with (
        patch("src.main.db_manager", mock_db),
        patch(
            "src.main.redis_manager",
            RedisAdapter("redis://unreachable.example:6379/0", enabled=False),
        ),
        TestClient(app) as client,
    ):
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["dependencies"] == {
        "database": "online",
        "redis": "disabled",
    }


def test_health_remains_degraded_when_enabled_redis_is_unreachable():
    mock_db = MagicMock()
    enabled_redis = MagicMock()
    enabled_redis.is_enabled = True
    enabled_redis.ping.return_value = False

    from src.runtime import check_runtime_health

    result = check_runtime_health(mock_db, enabled_redis, "test-service")

    assert result["status"] == "degraded"
    assert result["dependencies"] == {
        "database": "online",
        "redis": "offline",
    }


def test_worker_health_endpoint(client):
    # Mock the broker inspect so we don't wait on a real (absent) broker.
    from src.worker import celery_app

    fake_inspect = MagicMock()
    fake_inspect.ping.return_value = None  # no workers online -> degraded
    with patch.object(celery_app.control, "inspect", return_value=fake_inspect):
        response = client.get("/health/worker")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded"
    assert data["workers"] == []


def test_worker_health_handles_broker_error(client):
    # If the broker connection raises, endpoint must still return 200 degraded.
    from src.worker import celery_app

    with patch.object(celery_app.control, "inspect", side_effect=OSError("no broker")):
        response = client.get("/health/worker")
    assert response.status_code == 200
    assert response.json()["status"] == "degraded"


def test_list_presets_includes_seed_presets(client):
    response = client.get("/presets")
    assert response.status_code == 200
    names = {p["name"] for p in response.json()["presets"]}
    # Shipped presets from configs/.
    assert "warrior_vs_rogue" in names
    assert "inflationary_economy" in names


def test_get_preset(client):
    response = client.get("/presets/warrior_vs_rogue")
    assert response.status_code == 200
    preset = response.json()
    assert preset["kind"] == "combat"
    assert "f1" in preset["params"]


def test_get_missing_preset_404(client):
    response = client.get("/presets/does_not_exist")
    assert response.status_code == 404
    assert response.json()["error"] == "NOT_FOUND"


def test_save_preset_roundtrip(client, tmp_path):
    from src.presets import PresetStore

    with patch("src.main.presets", PresetStore(tmp_path)):
        payload = {
            "name": "my_test_preset",
            "kind": "xp",
            "description": "test",
            "params": {"level": 5},
        }
        save = client.post("/presets", json=payload)
        assert save.status_code == 200
        assert save.json()["status"] == "saved"

        fetched = client.get("/presets/my_test_preset")
        assert fetched.status_code == 200
        assert fetched.json()["params"]["level"] == 5


def test_save_preset_invalid_kind_rejected(client, tmp_path):
    from src.presets import PresetStore

    with patch("src.main.presets", PresetStore(tmp_path)):
        payload = {
            "name": "bad",
            "kind": "not_a_real_kind",
            "params": {"level": 5},
        }
        response = client.post("/presets", json=payload)
        assert response.status_code == 400
        assert response.json()["error"] == "VALIDATION_ERROR"


def test_config_export(client):
    config = {"name": "demo", "kind": "xp", "params": {"level": 3}}
    response = client.post("/config/export", json={"config": config})
    assert response.status_code == 200
    assert '"name": "demo"' in response.text
    assert '"kind": "xp"' in response.text


def test_config_import_valid(client):
    fighter_a = {"name": "A", "hp": 100, "attack": 10}
    fighter_b = {"name": "B", "hp": 120, "attack": 8}
    config = {
        "name": "demo",
        "kind": "combat",
        "params": {"f1": fighter_a, "f2": fighter_b},
    }
    response = client.post("/config/import", json={"config": config})
    assert response.status_code == 200
    assert response.json()["status"] == "valid"
    assert response.json()["config"]["name"] == "demo"


def test_config_import_invalid(client):
    config = {"name": "demo", "params": {}}  # missing kind
    response = client.post("/config/import", json={"config": config})
    assert response.status_code == 400
    assert response.json()["error"] == "VALIDATION_ERROR"


def test_config_and_preset_routes_reject_nested_fighters_rejected_by_simulator_route(
    client, tmp_path
):
    from src.presets import PresetStore

    params = {
        "f1": {"name": "Broken", "hp": -1, "attack": 10},
        "f2": {"name": "Valid", "hp": 100, "attack": 10},
        "iterations": 10,
    }
    assert client.post("/simulate/monte-carlo", json=params).status_code == 422

    config = {"name": "broken-fighter", "kind": "monte-carlo", "params": params}
    with patch("src.main.presets", PresetStore(tmp_path)):
        imported = client.post("/config/import", json={"config": config})
        saved = client.post("/presets", json=config)

    assert imported.status_code == 400
    assert imported.json()["error"] == "VALIDATION_ERROR"
    assert saved.status_code == 400
    assert saved.json()["error"] == "VALIDATION_ERROR"


def test_cors_wildcard_does_not_allow_credentials(client):
    # With the default wildcard origin, credentialed cross-origin requests must
    # NOT be allowed: the origin is not reflected and no allow-credentials header
    # is sent (the app uses no cookies).
    response = client.get(
        "/health",
        headers={"Origin": "https://evil.example.com"},
    )
    assert response.status_code == 200
    assert "access-control-allow-credentials" not in response.headers
    assert response.headers.get("access-control-allow-origin") == "*"


def test_runs_endpoint_empty_ok(client):
    response = client.get("/runs")
    assert response.status_code == 200
    assert "runs" in response.json()


def test_runs_limit_rejects_out_of_bounds(client):
    # limit must be bounded (1..500); negative / zero / oversized -> 422.
    assert client.get("/runs", params={"limit": 0}).status_code == 422
    assert client.get("/runs", params={"limit": -5}).status_code == 422
    assert client.get("/runs", params={"limit": 501}).status_code == 422
    # an in-range value is accepted.
    assert client.get("/runs", params={"limit": 10}).status_code == 200
