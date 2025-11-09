from __future__ import annotations

import uuid
from typing import Callable, Awaitable

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Ensure every request has a stable request identifier."""

    def __init__(self, app, header_name: str = "X-Request-ID") -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self.header_name = header_name

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable]):  # type: ignore[override]
        request_id = request.headers.get(self.header_name)
        if not request_id:
            request_id = uuid.uuid4().hex
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers[self.header_name] = request_id
        return response
