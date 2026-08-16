"""Celery worker for long-running / batched simulations.

Heavy Monte-Carlo sweeps and balance experiments can be pushed onto a Celery
queue instead of blocking an HTTP request. The app is built with
:func:`src.internal.vendor_core.tasks.create_celery_app`, which is importable with **no
broker running** (the broker is only contacted when a task is actually
dispatched), so this module imports cleanly in tests and offline.

Run a worker (requires Redis):
    celery -A src.worker.celery_app worker --loglevel=info
"""

from __future__ import annotations

from typing import Any

from src.config import AppConfig
from src.internal.vendor_core.tasks import create_celery_app

config = AppConfig()

celery_app = create_celery_app(
    service_name=config.APP_NAME,
    broker_url=config.CELERY_BROKER_URL,
    backend_url=config.CELERY_RESULT_BACKEND,
    eager=config.CELERY_TASK_ALWAYS_EAGER,
    eager_propagates=config.CELERY_TASK_EAGER_PROPAGATES,
)


@celery_app.task(name="simulate_monte_carlo_batch")
def simulate_monte_carlo_batch(
    f1: dict, f2: dict, iterations: int, seed: int | None = None
) -> dict[str, Any]:
    """Run a Monte-Carlo battle sweep as a background task."""
    from src.bridge import simulate_monte_carlo

    return simulate_monte_carlo(
        f1,
        f2,
        iterations,
        seed=seed,
        tsx_command=config.TSX_COMMAND or None,
        timeout=config.SIM_TIMEOUT_SECONDS,
    )


@celery_app.task(name="compare_balance_batch")
def compare_balance_batch(
    a: dict, b: dict, iterations: int, seed: int | None = None
) -> dict[str, Any]:
    """Run an A/B balance comparison as a background task."""
    from src.bridge import compare_balance

    return compare_balance(
        a,
        b,
        iterations,
        seed=seed,
        tsx_command=config.TSX_COMMAND or None,
        timeout=config.SIM_TIMEOUT_SECONDS,
    )
