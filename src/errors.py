"""Error types — re-exported from the package-private vendored runtime.

The simulator bridge raises ``ExternalServiceError`` (mapped to HTTP 502) when a
TypeScript runner fails, and ``ValidationError`` / ``NotFoundError`` for bad
preset/config input. The shared ``application_error_handler`` turns all of these
into structured JSON responses.
"""

from src.internal.vendor_core.errors import (  # noqa: F401
    BaseApplicationError,
    ExternalServiceError,
    NotFoundError,
    ValidationError,
    application_error_handler,
)
