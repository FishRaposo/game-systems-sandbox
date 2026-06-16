"""Shared pytest fixtures.

Most API tests mock the TypeScript bridge so they never spawn a Node process —
this keeps the suite fast and runnable with no Node toolchain. A separate marked
set of integration tests exercises the *real* tsx subprocess; they are skipped
automatically when Node/tsx is unavailable.
"""

from __future__ import annotations

import shutil

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def _fast_db_probe(monkeypatch):
    """Skip the real DB connectivity probe in the lifespan so each TestClient
    starts instantly. The probe + in-memory fallback are tested directly in
    test_db.py; here we just want the in-memory path without paying the
    ~2s connect timeout on every client fixture."""
    monkeypatch.setattr("src.main.probe_database", lambda *a, **k: False)


@pytest.fixture
def client():
    from src.main import app

    with TestClient(app) as c:
        yield c


def _node_available() -> bool:
    return shutil.which("node") is not None and shutil.which("npx") is not None


node_available = _node_available()

requires_node = pytest.mark.skipif(
    not node_available,
    reason="Node.js / npx not available — skipping real-subprocess integration test",
)
