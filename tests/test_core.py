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
            assert "status" in response.json()
            assert "dependencies" in response.json()
