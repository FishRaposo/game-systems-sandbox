"""SQLAlchemy models for optional run-history persistence.

Models register against the private compatibility ``Base`` so Alembic and the in-process
``create_tables()`` both see them. Persistence is entirely optional — when no
database is reachable the app keeps run history in memory (see ``src/db.py``).
"""

from __future__ import annotations

from sqlalchemy import JSON, Column, Integer, String

from src.internal.vendor_core.database import Base, TimestampMixin, UUIDMixin


class SimulationRun(UUIDMixin, TimestampMixin, Base):
    """A single recorded simulation run and its summarized result."""

    __tablename__ = "simulation_runs"

    kind = Column(String(32), nullable=False, index=True)
    # Compact summary of the result (win rates, inflation, etc.), not the full log.
    summary = Column(JSON, nullable=False, default=dict)
    iterations = Column(Integer, nullable=True)
