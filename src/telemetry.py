"""Best-effort simulation telemetry.

Every simulation run can emit a lightweight event to the
``real-time-analytics-stack`` ``/events`` ingest endpoint so a live dashboard can
show simulation throughput, popular simulator types, and balance experiments as
they happen.

This is strictly *best-effort*: telemetry must never break a simulation. When
the analytics stack is unreachable (the common offline/test case) we log at debug
and return ``False`` — no exception escapes. Emission is also globally disabled
unless ``TELEMETRY_ENABLED`` is true, so the default offline experience makes no
network calls at all.

Built on the private compatibility core's :class:`BaseHTTPClient` for correlation-ID
forwarding and retry/backoff consistency with the rest of the portfolio.
"""

from __future__ import annotations

import time
from typing import Any, Optional

from loguru import logger

from src.internal.vendor_core.clients import BaseHTTPClient


class TelemetryEmitter:
    """Posts simulation events to the analytics stack, swallowing all failures."""

    def __init__(
        self,
        endpoint: str,
        enabled: bool = False,
        timeout: float = 2.0,
        user_id: str = "game-systems-sandbox",
    ) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.enabled = enabled
        self.timeout = timeout
        self.user_id = user_id
        self._client: Optional[BaseHTTPClient] = None

    def _get_client(self) -> BaseHTTPClient:
        if self._client is None:
            # Single retry keeps a dead endpoint from stalling a request.
            self._client = BaseHTTPClient(timeout=self.timeout, max_retries=1)
        return self._client

    async def emit(
        self,
        event_name: str,
        properties: Optional[dict[str, Any]] = None,
    ) -> bool:
        """Emit one event. Returns True if delivered, False otherwise (no raise)."""
        if not self.enabled:
            logger.debug(f"Telemetry disabled; skipping event '{event_name}'.")
            return False

        payload = {
            "event_name": event_name,
            "user_id": self.user_id,
            "properties": properties or {},
            "timestamp": time.time(),
        }

        try:
            client = self._get_client()
            url = f"{self.endpoint}/events"
            await client.post(url, json=payload)
            logger.debug(f"Telemetry emitted: {event_name}")
            return True
        except Exception as exc:  # noqa: BLE001 — telemetry must never break a sim
            logger.debug(
                f"Telemetry emit failed for '{event_name}' (best-effort): {exc}"
            )
            return False

    async def close(self) -> None:
        if self._client is not None:
            try:
                await self._client.close()
            except Exception:  # noqa: BLE001
                pass
            self._client = None
