from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import Request, UploadFile

from merged_fastapi_gateway.config import settings
from merged_fastapi_gateway.services.base_service import BaseService


class SupplyChainService(BaseService):
    def __init__(self) -> None:
        super().__init__(
            base_url=str(settings.SERVICE_3_URL),
            service_name="supply_chain",
            health_path="/supply-chain/health",
        )

    def _auth_headers(self) -> Dict[str, str]:
        if not settings.SUPPLY_CHAIN_API_KEY:
            return {}
        return {"X-API-Key": settings.SUPPLY_CHAIN_API_KEY}

    async def health(self, request: Request):
        return await self.get("/supply-chain/health", request=request, headers=self._auth_headers())

    async def list_functions(self, request: Request):
        return await self.get("/supply-chain/functions", request=request, headers=self._auth_headers())

    async def stock_history(self, request: Request, params: Dict[str, Any]):
        return await self.get("/supply-chain/stock-history", request=request, params=params, headers=self._auth_headers())

    async def company_products(self, request: Request, params: Dict[str, Any]):
        return await self.get("/supply-chain/products", request=request, params=params, headers=self._auth_headers())

    async def trace_supply_chain(self, request: Request, params: Dict[str, Any]):
        return await self.get("/supply-chain/trace", request=request, params=params, headers=self._auth_headers())

    async def scenario_trace(
        self,
        request: Request,
        *,
        json_body: Optional[Dict[str, Any]] = None,
        form_data: Optional[Dict[str, Any]] = None,
        upload: Optional[UploadFile] = None,
    ):
        headers = self._auth_headers()
        files = None
        data = form_data
        if upload is not None:
            files = {"portfolio": (upload.filename, await upload.read(), upload.content_type or "application/json")}
        return await self.post(
            "/supply-chain/scenario-trace",
            request=request,
            json=json_body,
            data=data,
            files=files,
            headers=headers,
        )


supply_chain_service = SupplyChainService()
