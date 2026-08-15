from src.internal.vendor_core.config import BaseAppConfig


class AppConfig(BaseAppConfig):
    """Project-specific configuration extending the shared core settings."""

    APP_NAME: str = "game-systems-sandbox"

    # --- TypeScript bridge -------------------------------------------------
    # Command used to execute the .ts simulator runners. Empty = auto-detect the
    # fastest available runner (project-local node_modules/.bin/tsx, else
    # `npx tsx`). Override (e.g. to a built node bundle) via the TSX_COMMAND env.
    TSX_COMMAND: str = ""
    # Per-call subprocess timeout, in seconds.
    SIM_TIMEOUT_SECONDS: int = 30

    # --- Telemetry ---------------------------------------------------------
    # Real-time-analytics-stack ingest base URL. Events POST to {URL}/events.
    TELEMETRY_ENDPOINT: str = "http://localhost:8000"
    # Off by default so the offline/test experience makes no network calls.
    TELEMETRY_ENABLED: bool = False

    # --- Presets -----------------------------------------------------------
    # Directory holding JSON preset configs (load/list/save).
    PRESETS_DIR: str = "configs"
