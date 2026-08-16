"""Database availability probe with graceful in-memory fallback.

Local SQLite persistence is the *default* and PostgreSQL is an environment opt-in.
On startup we probe the configured database with a cheap ``SELECT 1``. If it is
reachable we create tables and use it to record a simulation run history; if an
optional backend becomes unavailable we transparently fall back to an in-memory
list so tests, the demo, and offline development remain deterministic.

This mirrors the ``db_available`` pattern used across the portfolio.
"""

from __future__ import annotations

import threading
from collections import deque
from typing import Any, Optional

from loguru import logger
from sqlalchemy import text

from src.config import AppConfig
from src.internal.vendor_core.database import DatabaseManager

# Shared probe result so API + worker agree on the active backend.
db_available: bool = False
_db_manager: Optional[DatabaseManager] = None


def get_db_manager(config: Optional[AppConfig] = None) -> DatabaseManager:
    """Return a lazily-constructed shared DatabaseManager."""
    global _db_manager
    if _db_manager is None:
        config = config or AppConfig()
        _db_manager = DatabaseManager(
            config.DATABASE_URL,
            pool_size=config.DB_POOL_SIZE,
            max_overflow=config.DB_MAX_OVERFLOW,
            pool_timeout=config.DB_POOL_TIMEOUT,
        )
    return _db_manager


def _connect_timeout_args(db_url: str, seconds: int = 1) -> dict:
    """Driver-specific connect-timeout kwargs so a probe fails fast, not hangs.

    ``localhost`` resolves to both ``::1`` and ``127.0.0.1``; libpq tries each in
    turn, so the worst-case wall time is roughly ``2 * seconds``. We keep this
    short (1s) so an absent database costs ~2s once at startup, not per request.
    """
    if db_url.startswith(("postgresql", "postgres")):
        return {"connect_args": {"connect_timeout": seconds}}
    return {}


def probe_database(config: Optional[AppConfig] = None) -> bool:
    """Probe DB connectivity (2s timeout), create tables if reachable, cache result."""
    global db_available
    config = config or AppConfig()
    try:
        from sqlalchemy import create_engine

        probe_engine = create_engine(
            config.DATABASE_URL,
            pool_pre_ping=True,
            **_connect_timeout_args(config.DATABASE_URL),
        )
        with probe_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        probe_engine.dispose()
        from src.models import Base  # noqa: F401 — register tables

        get_db_manager(config).create_tables()
        db_available = True
        logger.info("Database reachable — recording simulation runs to PostgreSQL.")
    except Exception as exc:  # noqa: BLE001
        db_available = False
        logger.warning(f"Database unavailable ({exc}) — using in-memory run history.")
    return db_available


class RunHistory:
    """Records recent simulation runs.

    Uses the database when available, otherwise an in-memory ring buffer (capped
    so a long-lived process doesn't leak memory).
    """

    def __init__(self, config: Optional[AppConfig] = None, capacity: int = 500) -> None:
        self.config = config or AppConfig()
        self._buffer: deque[dict[str, Any]] = deque(maxlen=capacity)
        self._lock = threading.Lock()

    @property
    def backend_status(self) -> str:
        """Expose the current optional persistence backend without probing it."""
        if not db_available:
            return "in-memory"
        return (
            "sqlite" if self.config.DATABASE_URL.startswith("sqlite") else "postgresql"
        )

    def record(self, kind: str, summary: dict[str, Any]) -> None:
        """Persist a run summary (best-effort; never raises)."""
        global db_available
        entry = {"kind": kind, "summary": summary}
        # Retain a local copy even after a successful DB write. If the optional
        # backend goes away later in this process, recent history still has a
        # deterministic in-memory fallback rather than silently becoming empty.
        with self._lock:
            self._buffer.append(entry)
        if db_available:
            try:
                from src.models import SimulationRun

                manager = get_db_manager(self.config)
                session_factory = manager.SessionLocal
                if session_factory is None:
                    raise RuntimeError("Database driver is not installed.")
                with session_factory() as session:
                    # kwargs are accepted by SQLAlchemy's declarative __init__;
                    # pyright (basic) can't see the generated signature.
                    session.add(SimulationRun(kind=kind, summary=summary))  # type: ignore[call-arg]
                    session.commit()
                return
            except Exception as exc:  # noqa: BLE001
                db_available = False
                metadata = summary.get("metadata")
                if isinstance(metadata, dict):
                    metadata["backend"] = self.backend_status
                logger.debug(f"DB run-record failed, buffering in memory: {exc}")

    def recent(self, limit: int = 50) -> list[dict[str, Any]]:
        """Return recent run summaries (most recent first)."""
        global db_available
        if db_available:
            try:
                from src.models import SimulationRun

                manager = get_db_manager(self.config)
                session_factory = manager.SessionLocal
                if session_factory is None:
                    raise RuntimeError("Database driver is not installed.")
                with session_factory() as session:
                    rows = (
                        session.query(SimulationRun)
                        .order_by(SimulationRun.created_at.desc())
                        .limit(limit)
                        .all()
                    )
                    return [
                        {"kind": r.kind, "summary": r.summary, "id": r.id} for r in rows
                    ]
            except Exception as exc:  # noqa: BLE001
                db_available = False
                logger.debug(f"DB run-read failed, returning in-memory buffer: {exc}")
        with self._lock:
            return list(reversed(self._buffer))[:limit]
