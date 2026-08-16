"""Local boundaries around optional runtime integrations.

The simulator itself is offline-first. These protocols keep the FastAPI layer
dependent on small local contracts while the vendored compatibility helpers
remain implementation details. PostgreSQL, Redis, telemetry, and Celery can be
enabled by settings, but none is contacted by default.
"""

from __future__ import annotations

from typing import Any, Protocol

from src.internal.vendor_core.health import check_health
from src.internal.vendor_core.redis import RedisLock, RedisManager


class Settings(Protocol):
    """The subset of settings required by runtime wiring."""

    APP_NAME: str
    DATABASE_URL: str
    REDIS_URL: str
    REDIS_ENABLED: bool


class HealthChecker(Protocol):
    """A synchronous health adapter used by the HTTP surface."""

    def check(self, database: Any, cache: Any, service_name: str) -> dict[str, Any]: ...


class RunRecorder(Protocol):
    """Persistence boundary for additive simulation run metadata."""

    def record(self, kind: str, summary: dict[str, Any]) -> None: ...

    def recent(self, limit: int = 50) -> list[dict[str, Any]]: ...


class TelemetryPublisher(Protocol):
    """Best-effort event publisher: callers never depend on delivery."""

    async def emit(
        self, event_name: str, properties: dict[str, Any] | None = None
    ) -> bool: ...


class RedisAdapter:
    """Redis/lock adapter that is inert until Redis is explicitly enabled."""

    def __init__(self, redis_url: str, enabled: bool = False) -> None:
        self._manager = RedisManager(redis_url) if enabled else None

    @property
    def is_enabled(self) -> bool:
        return self._manager is not None

    @property
    def client(self) -> Any:
        if self._manager is None:
            raise RuntimeError("Redis is disabled for this runtime")
        return self._manager.client

    def ping(self) -> bool:
        return self._manager.ping() if self._manager is not None else False

    def close(self) -> None:
        if self._manager is not None:
            self._manager.close()

    def lock(
        self,
        name: str,
        expire_seconds: int = 10,
        acquire_timeout: float = 5.0,
    ) -> RedisLock:
        if self._manager is None:
            raise RuntimeError("Redis locks require REDIS_ENABLED=true")
        return RedisLock(
            self._manager,
            name,
            expire_seconds=expire_seconds,
            acquire_timeout=acquire_timeout,
        )


def check_runtime_health(
    database: Any, cache: RedisAdapter, service_name: str
) -> dict[str, Any]:
    """Probe required dependencies while reporting disabled Redis separately."""
    result = check_health(database, cache, service_name)
    if not cache.is_enabled:
        result["dependencies"]["redis"] = "disabled"
        result["status"] = (
            "healthy" if result["dependencies"]["database"] == "online" else "degraded"
        )
    return result
