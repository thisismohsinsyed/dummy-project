from __future__ import annotations

from typing import Any, Dict

from fastapi import Request


def get_client_identifier(request: Request) -> str:
    """Return a best-effort identifier for rate limiting."""

    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def inject_trace_headers(headers: Dict[str, str], request: Request, request_id_header: str) -> Dict[str, str]:
    """Attach trace or user headers to downstream request."""

    trace_id = getattr(request.state, "request_id", None)
    if trace_id:
        headers[request_id_header] = trace_id

    if hasattr(request.state, "user_id"):
        headers["X-User-Id"] = str(request.state.user_id)
    if hasattr(request.state, "user_role"):
        headers["X-User-Role"] = str(request.state.user_role)
    return headers


def sanitize_headers(headers: Dict[str, str]) -> Dict[str, str]:
    """Remove hop-by-hop headers not safe for proxying."""

    excluded = {
        "host",
        "content-length",
        "connection",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "te",
        "trailers",
        "transfer-encoding",
        "upgrade",
    }
    return {k: v for k, v in headers.items() if k.lower() not in excluded}
