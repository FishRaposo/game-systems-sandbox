"""Tests for the Celery worker.

The Celery app must import with no broker running, and tasks must dispatch
through the bridge (mocked here).
"""

from __future__ import annotations

import sys
from unittest.mock import patch


def test_celery_app_imports_without_broker():
    from src.worker import celery_app

    assert celery_app is not None
    assert celery_app.main == "game-systems-sandbox"


def test_registered_tasks_present():
    from src.worker import celery_app

    assert "simulate_monte_carlo_batch" in celery_app.tasks
    assert "compare_balance_batch" in celery_app.tasks


def test_worker_uses_broker_free_eager_defaults():
    from src.worker import celery_app

    assert celery_app.conf.task_always_eager is True
    assert celery_app.conf.task_eager_propagates is True


def test_offline_celery_config_supports_attributes_and_mapping(monkeypatch):
    from src.internal.vendor_core.tasks import create_celery_app

    monkeypatch.setitem(sys.modules, "celery", None)
    app = create_celery_app("offline-test", eager=True, eager_propagates=True)

    assert app.conf.task_always_eager is True
    assert app.conf.task_eager_propagates is True
    assert app.conf["task_always_eager"] is True


def test_monte_carlo_batch_task_calls_bridge():
    from src import worker

    fake = {"win_rate_f1": 0.6}
    with patch("src.bridge.simulate_monte_carlo", return_value=fake) as m:
        result = worker.simulate_monte_carlo_batch(
            {"name": "A"}, {"name": "B"}, 100, seed=1
        )
    assert result == fake
    m.assert_called_once()


def test_balance_batch_task_calls_bridge():
    from src import worker

    fake = {"verdict": "favors f1"}
    with patch("src.bridge.compare_balance", return_value=fake) as m:
        result = worker.compare_balance_batch(
            {"label": "a"}, {"label": "b"}, 100, seed=1
        )
    assert result == fake
    m.assert_called_once()
