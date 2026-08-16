from typing import Any

from loguru import logger


class _OfflineInspector:
    """Celery-control shape used when the optional worker extra is absent."""

    def ping(self) -> None:
        return None


class _OfflineControl:
    def inspect(self) -> _OfflineInspector:
        return _OfflineInspector()


class EagerConfig(dict[str, Any]):
    """Celery-like config supporting mapping and attribute access."""

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


class OfflineCeleryApp:
    """Small import-safe task registry for the synchronous offline mode."""

    def __init__(self, service_name: str, eager: bool, eager_propagates: bool) -> None:
        self.main = service_name
        self.tasks: dict[str, Any] = {}
        self.control = _OfflineControl()
        self.conf = EagerConfig(
            task_always_eager=eager,
            task_eager_propagates=eager_propagates,
        )

    def task(self, name: str | None = None, **_: Any):
        def register(function: Any) -> Any:
            self.tasks[name or function.__name__] = function
            return function

        return register


def create_celery_app(
    service_name: str,
    broker_url: str = "redis://localhost:6379/0",
    backend_url: str = "redis://localhost:6379/0",
    eager: bool = True,
    eager_propagates: bool = True,
) -> Any:
    """Dynamically bootstraps a Celery application with unified logging and settings."""
    try:
        from celery import Celery  # type: ignore
    except ImportError:
        logger.info("Celery is not installed; using the offline task registry.")
        return OfflineCeleryApp(service_name, eager, eager_propagates)

    app = Celery(
        service_name,
        broker=broker_url,
        backend=backend_url,
    )

    # Apply configuration defaults
    app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
        task_track_started=True,
        task_time_limit=3600,
        task_always_eager=eager,
        task_eager_propagates=eager_propagates,
    )

    from celery.signals import task_failure, task_postrun, task_prerun  # type: ignore

    @task_prerun.connect
    def on_task_prerun(task_id: str, task: Any, *args: Any, **kwargs: Any) -> None:
        logger.info(f"Celery task started: {task.name}[{task_id}]")

    @task_postrun.connect
    def on_task_postrun(
        task_id: str,
        task: Any,
        retval: Any,
        state: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        logger.info(f"Celery task completed: {task.name}[{task_id}] - State: {state}")

    @task_failure.connect
    def on_task_failure(
        task_id: str,
        exception: Exception,
        traceback: Any,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        logger.error(
            f"Celery task failed: task_id={task_id} - Exception: {str(exception)}"
        )

    return app
