"""Offline runtime defaults and optional-integration adapter contracts."""

from src.config import AppConfig


def test_default_runtime_is_credential_free_sqlite_and_celery_eager():
    config = AppConfig()

    assert config.DATABASE_URL.startswith("sqlite:///")
    assert config.CELERY_TASK_ALWAYS_EAGER is True
    assert config.CELERY_TASK_EAGER_PROPAGATES is True


def test_disabled_redis_adapter_is_network_free_and_reports_offline(monkeypatch):
    from src.runtime import RedisAdapter

    adapter = RedisAdapter("redis://unreachable.example:6379/0", enabled=False)
    assert adapter.ping() is False
    assert adapter.is_enabled is False


def test_runtime_protocols_preserve_the_local_adapter_boundaries():
    from src import runtime

    assert runtime.Settings is not None
    assert runtime.HealthChecker is not None
    assert runtime.RunRecorder is not None
    assert runtime.TelemetryPublisher is not None
