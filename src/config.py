from pydantic import Field

from src.internal.vendor_core.config import BaseAppConfig


class AppConfig(BaseAppConfig):
    """Project-specific configuration extending the shared core settings."""

    APP_NAME: str = "game-systems-sandbox"

    # Local SQLite keeps the default runnable with neither credentials nor a
    # network service. PostgreSQL remains an explicit environment opt-in.
    DATABASE_URL: str = "sqlite:///./game_systems_sandbox.db"
    # Eager tasks use no broker. Operators can opt into Redis/Celery workers by
    # overriding these settings in their environment.
    CELERY_BROKER_URL: str = "memory://"
    CELERY_RESULT_BACKEND: str = "cache+memory://"
    CELERY_TASK_ALWAYS_EAGER: bool = True
    CELERY_TASK_EAGER_PROPAGATES: bool = True
    REDIS_ENABLED: bool = False

    # --- TypeScript bridge -------------------------------------------------
    # Command used to execute the .ts simulator runners. Empty = auto-detect the
    # fastest available runner (project-local node_modules/.bin/tsx, else
    # `npx tsx`). Override (e.g. to a built node bundle) via the TSX_COMMAND env.
    TSX_COMMAND: str = ""
    # Per-call subprocess timeout, in seconds.
    SIM_TIMEOUT_SECONDS: int = Field(default=30, ge=1, le=120)

    # --- Telemetry ---------------------------------------------------------
    # Real-time-analytics-stack ingest base URL. Events POST to {URL}/events.
    TELEMETRY_ENDPOINT: str = "http://localhost:8000"
    # Off by default so the offline/test experience makes no network calls.
    TELEMETRY_ENABLED: bool = False

    # --- Presets -----------------------------------------------------------
    # Directory holding JSON preset configs (load/list/save).
    PRESETS_DIR: str = "configs"
