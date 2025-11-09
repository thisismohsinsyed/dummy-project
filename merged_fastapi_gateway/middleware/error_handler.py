from __future__ import annotations

import logging
import time
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from merged_fastapi_gateway.utils.exceptions import (
    GatewayConfigurationError,
    GatewayServiceError,
    RateLimitExceeded,
    ServiceUnavailableError,
)


logger = logging.getLogger("gateway.error")


def error_payload(code: str, message: str, *, path: str, details: Any = None, status: int = 500):
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
                "path": path,
                "timestamp": time.time(),
            }
        },
    )


def add_exception_handlers(app: FastAPI) -> None:
    """Register custom exception handlers."""

    @app.exception_handler(GatewayServiceError)
    async def gateway_service_error_handler(request: Request, exc: GatewayServiceError):  # type: ignore[override]
        logger.warning(
            "downstream.error",
            extra={
                "service": exc.service,
                "status_code": exc.status_code,
                "path": request.url.path,
                "request_id": getattr(request.state, "request_id", None),
            },
        )
        return error_payload(
            code="BAD_GATEWAY",
            message=exc.message,
            path=str(request.url.path),
            details=exc.details,
            status=exc.status_code,
        )

    @app.exception_handler(ServiceUnavailableError)
    async def service_unavailable_handler(request: Request, exc: ServiceUnavailableError):  # type: ignore[override]
        code = "GATEWAY_TIMEOUT" if exc.timeout else "SERVICE_UNAVAILABLE"
        status = 504 if exc.timeout else 503
        return error_payload(
            code=code,
            message=exc.message,
            path=str(request.url.path),
            details={"service": exc.service},
            status=status,
        )

    @app.exception_handler(GatewayConfigurationError)
    async def configuration_error_handler(request: Request, exc: GatewayConfigurationError):  # type: ignore[override]
        logger.error("gateway.configuration", extra={"message": exc.message})
        return error_payload(
            code="CONFIGURATION_ERROR",
            message=exc.message,
            path=str(request.url.path),
            status=500,
        )

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):  # type: ignore[override]
        response = error_payload(
            code="RATE_LIMIT_EXCEEDED",
            message=exc.message,
            path=str(request.url.path),
            status=429,
        )
        if exc.retry_after:
            response.headers["Retry-After"] = str(exc.retry_after)
        return response

    @app.exception_handler(StarletteHTTPException)
    async def starlette_http_exception_handler(request: Request, exc: StarletteHTTPException):  # type: ignore[override]
        return error_payload(
            code=f"HTTP_{exc.status_code}",
            message=str(exc.detail),
            path=str(request.url.path),
            status=exc.status_code,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):  # type: ignore[override]
        logger.exception(
            "gateway.unhandled",
            extra={
                "path": request.url.path,
                "request_id": getattr(request.state, "request_id", None),
            },
        )
        return error_payload(
            code="INTERNAL_ERROR",
            message="An unexpected error occurred",
            path=str(request.url.path),
            status=500,
        )
