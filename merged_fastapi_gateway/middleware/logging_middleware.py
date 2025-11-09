from __future__ import annotations

import logging
import time
from typing import Callable, Awaitable

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


logger = logging.getLogger("gateway.request")


class LoggingMiddleware(BaseHTTPMiddleware):
    """Log basic request/response telemetry."""

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable]):  # type: ignore[override]
        start = time.perf_counter()
        request_id = getattr(request.state, "request_id", None)
        try:
            response = await call_next(request)
            duration = (time.perf_counter() - start) * 1000
            logger.info(
                "request.completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": round(duration, 2),
                    "client": request.client.host if request.client else None,
                },
            )
            response.headers["X-Process-Time"] = f"{duration:.2f}"
            if request_id:
                response.headers["X-Request-ID"] = request_id
            return response
        except Exception:
            duration = (time.perf_counter() - start) * 1000
            logger.exception(
                "request.failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": round(duration, 2),
                },
            )
            raise
