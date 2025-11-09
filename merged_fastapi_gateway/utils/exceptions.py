from __future__ import annotations

from typing import Any, Optional


class GatewayError(Exception):
    """Base exception for gateway-related failures."""

    def __init__(self, message: str, *, service: Optional[str] = None, details: Optional[Any] = None) -> None:
        super().__init__(message)
        self.message = message
        self.service = service
        self.details = details


class GatewayServiceError(GatewayError):
    """Raised when downstream service returns an error response."""

    def __init__(self, message: str, *, status_code: int, service: str, details: Optional[Any] = None) -> None:
        super().__init__(message, service=service, details=details)
        self.status_code = status_code


class ServiceUnavailableError(GatewayError):
    """Raised when downstream service cannot be reached or times out."""

    def __init__(self, message: str, *, service: str, timeout: bool = False, details: Optional[Any] = None) -> None:
        super().__init__(message, service=service, details=details)
        self.timeout = timeout


class GatewayConfigurationError(GatewayError):
    """Misconfiguration detected in gateway setup."""


class RateLimitExceeded(GatewayError):
    """Raised when the client exceeds configured rate limits."""

    def __init__(self, message: str, *, retry_after: Optional[int] = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after
