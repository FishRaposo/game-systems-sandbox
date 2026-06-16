"""Error types — re-exported from shared-core to avoid duplication.

The simulator bridge raises ``ExternalServiceError`` (mapped to HTTP 502) when a
TypeScript runner fails, and ``ValidationError`` / ``NotFoundError`` for bad
preset/config input. The shared ``application_error_handler`` turns all of these
into structured JSON responses.
"""

from shared_core.errors import (  # noqa: F401
    BaseApplicationError,
    ExternalServiceError,
    NotFoundError,
    ValidationError,
    application_error_handler,
)
