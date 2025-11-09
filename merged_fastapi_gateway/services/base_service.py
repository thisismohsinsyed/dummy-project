from __future__ import annotations

import logging
from typing import Any, Dict, Optional

import httpx

from merged_fastapi_gateway.config import settings
from merged_fastapi_gateway.utils.exceptions import (
    GatewayConfigurationError,
    GatewayServiceError,
    ServiceUnavailableError,
)
from merged_fastapi_gateway.utils.helpers import inject_trace_headers, sanitize_headers


logger = logging.getLogger("gateway.service")


class BaseService:
    """Base class encapsulating HTTP interactions with downstream services."""

    def __init__(self, base_url: str, service_name: str, *, timeout: Optional[int] = None, health_path: str = "/health") -> None:
        if not base_url:
            raise GatewayConfigurationError(f"Base URL missing for {service_name}")
        self.base_url = base_url.rstrip("/")
        self.service_name = service_name
        self.health_path = health_path
        self.timeout = timeout or settings.SERVICE_TIMEOUT
        self.client = httpx.AsyncClient(timeout=self.timeout, follow_redirects=True)

    async def close(self) -> None:
        await self.client.aclose()

    async def health_check(self, *, path: Optional[str] = None) -> Dict[str, Any]:
        try:
            response = await self.client.get(f"{self.base_url}{path or self.health_path}")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            logger.warning("service.health.bad_status", extra={"service": self.service_name, "status": exc.response.status_code})
            raise GatewayServiceError(
                f"{self.service_name} health check failed",
                status_code=exc.response.status_code,
                service=self.service_name,
                details=exc.response.text,
            ) from exc
        except httpx.RequestError as exc:
            logger.error("service.health.network_error", extra={"service": self.service_name, "error": str(exc)})
            raise ServiceUnavailableError(
                f"Unable to reach {self.service_name}",
                service=self.service_name,
                timeout=isinstance(exc, httpx.TimeoutException),
                details=str(exc),
            ) from exc

    async def _request(
        self,
        method: str,
        path: str,
        *,
        request,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        json: Optional[Any] = None,
        data: Optional[Any] = None,
        files: Optional[Any] = None,
        timeout: Optional[int] = None,
    ) -> Any:
        target_url = f"{self.base_url}{path}"
        merged_headers = sanitize_headers(dict(request.headers))
        if headers:
            merged_headers.update(headers)
        merged_headers = inject_trace_headers(merged_headers, request, settings.REQUEST_ID_HEADER)

        try:
            response = await self.client.request(
                method=method,
                url=target_url,
                params=params,
                json=json,
                data=data,
                files=files,
                headers=merged_headers,
                timeout=timeout or self.timeout,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "service.http_error",
                extra={
                    "service": self.service_name,
                    "status": exc.response.status_code,
                    "method": method,
                    "path": path,
                },
            )
            detail: Any
            try:
                detail = exc.response.json()
            except Exception:  # pragma: no cover - fallback path
                detail = exc.response.text
            raise GatewayServiceError(
                f"{self.service_name} responded with status {exc.response.status_code}",
                status_code=exc.response.status_code,
                service=self.service_name,
                details=detail,
            ) from exc
        except httpx.RequestError as exc:
            logger.error(
                "service.request_error",
                extra={"service": self.service_name, "error": str(exc), "method": method, "path": path},
            )
            raise ServiceUnavailableError(
                f"{self.service_name} is unavailable",
                service=self.service_name,
                timeout=isinstance(exc, httpx.TimeoutException),
                details=str(exc),
            ) from exc

        if "application/json" in response.headers.get("content-type", ""):
            return response.json()
        return response.text

    async def get(self, path: str, *, request, params: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None, timeout: Optional[int] = None) -> Any:
        return await self._request("GET", path, request=request, params=params, headers=headers, timeout=timeout)

    async def post(self, path: str, *, request, json: Optional[Any] = None, data: Optional[Any] = None, files: Optional[Any] = None, headers: Optional[Dict[str, str]] = None, timeout: Optional[int] = None) -> Any:
        return await self._request(
            "POST",
            path,
            request=request,
            json=json,
            data=data,
            files=files,
            headers=headers,
            timeout=timeout,
        )

    async def put(self, path: str, *, request, json: Optional[Any] = None, headers: Optional[Dict[str, str]] = None, timeout: Optional[int] = None) -> Any:
        return await self._request("PUT", path, request=request, json=json, headers=headers, timeout=timeout)
