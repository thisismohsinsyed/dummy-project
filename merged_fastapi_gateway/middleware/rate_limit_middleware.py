from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Callable, Deque, Dict, Tuple, Awaitable

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from merged_fastapi_gateway.utils.exceptions import RateLimitExceeded
from merged_fastapi_gateway.utils.helpers import get_client_identifier


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory sliding window rate limiter."""

    def __init__(
        self,
        app,  # type: ignore[no-untyped-def]
        *,
        limit: int,
        window_seconds: int,
    ) -> None:
        super().__init__(app)
        self.limit = limit
        self.window = window_seconds
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable]):  # type: ignore[override]
        identifier = get_client_identifier(request)
        now = time.time()

        bucket = self._hits[identifier]
        # purge old entries
        while bucket and now - bucket[0] > self.window:
            bucket.popleft()

        if len(bucket) >= self.limit:
            retry_after = int(max(1, self.window - (now - bucket[0]))) if bucket else self.window
            raise RateLimitExceeded(
                "Too many requests", retry_after=retry_after
            )

        bucket.append(now)
        return await call_next(request)
