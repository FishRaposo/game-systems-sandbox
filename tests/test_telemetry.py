"""Tests for best-effort telemetry emission.

Telemetry must be a no-op when disabled and must never raise when the analytics
endpoint is unreachable.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from src.telemetry import TelemetryEmitter


async def test_emit_noop_when_disabled():
    emitter = TelemetryEmitter(endpoint="http://localhost:8000", enabled=False)
    # No HTTP client should be constructed when disabled.
    with patch("src.telemetry.BaseHTTPClient") as client_cls:
        result = await emitter.emit("simulation.combat", {"seed": 1})
    assert result is False
    client_cls.assert_not_called()


async def test_emit_swallows_connection_error():
    emitter = TelemetryEmitter(endpoint="http://localhost:9", enabled=True)
    fake_client = AsyncMock()
    fake_client.post.side_effect = ConnectionError("refused")
    with patch.object(emitter, "_get_client", return_value=fake_client):
        result = await emitter.emit("simulation.combat", {"seed": 1})
    # Best-effort: failure returns False, no exception.
    assert result is False


async def test_emit_success_posts_event():
    emitter = TelemetryEmitter(endpoint="http://analytics:8000", enabled=True)
    fake_client = AsyncMock()
    fake_client.post.return_value = None
    with patch.object(emitter, "_get_client", return_value=fake_client):
        result = await emitter.emit("simulation.economy", {"rounds": 50})
    assert result is True
    fake_client.post.assert_awaited_once()
    url = fake_client.post.await_args[0][0]
    assert url == "http://analytics:8000/events"
    payload = fake_client.post.await_args[1]["json"]
    assert payload["event_name"] == "simulation.economy"
    assert payload["user_id"] == "game-systems-sandbox"
    assert payload["properties"] == {"rounds": 50}


async def test_endpoint_trailing_slash_normalized():
    emitter = TelemetryEmitter(endpoint="http://analytics:8000/", enabled=True)
    fake_client = AsyncMock()
    with patch.object(emitter, "_get_client", return_value=fake_client):
        await emitter.emit("x", {})
    assert fake_client.post.await_args[0][0] == "http://analytics:8000/events"


async def test_close_is_safe_when_never_used():
    emitter = TelemetryEmitter(endpoint="http://localhost", enabled=False)
    # Should not raise even though no client was ever created.
    await emitter.close()


@pytest.mark.parametrize("enabled", [True, False])
async def test_emit_returns_bool(enabled):
    emitter = TelemetryEmitter(endpoint="http://localhost:9", enabled=enabled)
    fake_client = AsyncMock()
    fake_client.post.side_effect = ConnectionError("refused")
    with patch.object(emitter, "_get_client", return_value=fake_client):
        result = await emitter.emit("x", {})
    assert isinstance(result, bool)
