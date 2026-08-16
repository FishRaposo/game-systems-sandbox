"""Tests for the DB probe + graceful in-memory fallback."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import src.db as db_module
from src.config import AppConfig
from src.db import RunHistory, probe_database


def test_probe_unreachable_db_returns_false(monkeypatch):
    # Simulate an unreachable DB deterministically (no real network/TCP timeout):
    # make engine creation raise, exercising the except -> fallback branch.
    def boom(*args, **kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr("sqlalchemy.create_engine", boom)
    cfg = AppConfig(
        DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/none"
    )
    result = probe_database(cfg)
    assert result is False
    assert db_module.db_available is False


def test_connect_timeout_args_for_postgres():
    args = db_module._connect_timeout_args("postgresql://x", seconds=2)
    assert args == {"connect_args": {"connect_timeout": 2}}


def test_connect_timeout_args_for_sqlite():
    assert db_module._connect_timeout_args("sqlite:///x.db") == {}


def test_run_history_in_memory_fallback(monkeypatch):
    # Force the in-memory path regardless of any real DB.
    monkeypatch.setattr(db_module, "db_available", False)
    history = RunHistory(capacity=3)
    history.record("combat", {"a": 1})
    history.record("loot", {"b": 2})
    recent = history.recent()
    assert len(recent) == 2
    # Most recent first.
    assert recent[0]["kind"] == "loot"
    assert recent[1]["kind"] == "combat"


def test_run_history_respects_capacity(monkeypatch):
    monkeypatch.setattr(db_module, "db_available", False)
    history = RunHistory(capacity=2)
    for i in range(5):
        history.record("xp", {"i": i})
    recent = history.recent()
    assert len(recent) == 2
    # Only the last two survive the ring buffer.
    assert recent[0]["summary"]["i"] == 4
    assert recent[1]["summary"]["i"] == 3


def test_run_history_record_never_raises(monkeypatch):
    monkeypatch.setattr(db_module, "db_available", True)

    # Force the DB path to fail deterministically (no real network) so we verify
    # record() swallows the error and still buffers in memory.
    def boom(*args, **kwargs):
        raise OSError("no database")

    monkeypatch.setattr(db_module, "get_db_manager", boom)
    history = RunHistory()
    history.record("combat", {"x": 1})
    # Should still be retrievable via the in-memory buffer.
    assert any(r["kind"] == "combat" for r in history.recent())


def test_run_history_keeps_a_fallback_copy_after_a_successful_db_write(monkeypatch):
    """A later DB outage must not make an already-recorded run disappear."""
    monkeypatch.setattr(db_module, "db_available", True)

    class Session:
        def add(self, value):
            self.value = value

        def commit(self):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

    class Manager:
        SessionLocal = Session

    monkeypatch.setattr(db_module, "get_db_manager", lambda *args: Manager())
    history = RunHistory()
    history.record("combat", {"seed": 7})

    monkeypatch.setattr(db_module, "db_available", False)
    assert history.recent() == [{"kind": "combat", "summary": {"seed": 7}}]


def test_sqlite_probe_then_alembic_upgrade_is_idempotent(tmp_path, monkeypatch):
    """Startup table creation must not make the first Alembic upgrade fail."""
    database_url = f"sqlite:///{tmp_path / 'fresh.db'}"
    config = AppConfig(DATABASE_URL=database_url)
    monkeypatch.setattr(db_module, "_db_manager", None)
    monkeypatch.setattr(db_module, "db_available", False)

    assert probe_database(config) is True

    environment = {**os.environ, "DATABASE_URL": database_url}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(Path(__file__).resolve().parent.parent),
        env=environment,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_alembic_offline_sql_generation_does_not_inspect_mock_connection(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'offline.db'}"
    environment = {**os.environ, "DATABASE_URL": database_url}

    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=str(Path(__file__).resolve().parent.parent),
        env=environment,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "CREATE TABLE simulation_runs" in result.stdout


def test_failed_db_write_updates_metadata_to_the_memory_backend(monkeypatch):
    monkeypatch.setattr(db_module, "db_available", True)

    def boom(*args, **kwargs):
        raise OSError("database went away")

    monkeypatch.setattr(db_module, "get_db_manager", boom)
    history = RunHistory()
    summary = {"metadata": {"backend": "sqlite"}}

    history.record("combat", summary)

    assert db_module.db_available is False
    assert summary["metadata"]["backend"] == "in-memory"
