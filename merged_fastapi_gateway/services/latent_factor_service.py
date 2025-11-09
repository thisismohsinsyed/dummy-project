from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import Request

from merged_fastapi_gateway.config import settings
from merged_fastapi_gateway.services.base_service import BaseService


BUILD_TIMEOUT_SECONDS = 120


class LatentFactorService(BaseService):
    def __init__(self) -> None:
        super().__init__(
            base_url=str(settings.SERVICE_2_URL),
            service_name="latent_factor",
            health_path="/v1/health",
        )

    def _admin_headers(self) -> Dict[str, str]:
        if not settings.LATENT_ADMIN_TOKEN:
            return {}
        return {"Authorization": f"Bearer {settings.LATENT_ADMIN_TOKEN}"}

    async def health(self, request: Request):
        return await self.get("/v1/health", request=request)

    async def get_config(self, request: Request):
        return await self.get("/v1/config", request=request)

    async def update_config(self, request: Request, payload: Dict[str, Any]):
        headers = self._admin_headers()
        return await self.put("/v1/config", request=request, json=payload, headers=headers)

    async def trigger_build(self, request: Request, payload: Optional[Dict[str, Any]] = None):
        headers = self._admin_headers()
        return await self.post(
            "/v1/build",
            request=request,
            json=payload or {},
            headers=headers,
            timeout=BUILD_TIMEOUT_SECONDS,
        )

    async def build_status(self, request: Request):
        return await self.get("/v1/build/status", request=request)

    async def update_ingest(self, request: Request, payload: Optional[Dict[str, Any]] = None):
        headers = self._admin_headers()
        return await self.post(
            "/v1/ingest",
            request=request,
            json=payload or {},
            headers=headers,
        )

    async def list_companies(self, request: Request, params: Dict[str, Any]):
        return await self.get("/v1/companies", request=request, params=params)

    async def get_company(self, request: Request, company_id: int):
        return await self.get(f"/v1/companies/{company_id}", request=request)

    async def matrix_sizes(self, request: Request):
        return await self.get("/v1/matrix/sizes", request=request)

    async def top_suppliers(self, request: Request, company_id: int, top: Optional[int] = None):
        params = {"top": top} if top is not None else None
        return await self.get(f"/v1/matrix/A/row/{company_id}", request=request, params=params)

    async def top_users(self, request: Request, company_id: int, top: Optional[int] = None):
        params = {"top": top} if top is not None else None
        return await self.get(f"/v1/matrix/A/col/{company_id}", request=request, params=params)

    async def top_similar(self, request: Request, company_id: int, top: Optional[int] = None):
        params = {"top": top} if top is not None else None
        return await self.get(f"/v1/matrix/S/row/{company_id}", request=request, params=params)

    async def psi_vector(self, request: Request, company_id: int):
        return await self.get(f"/v1/matrix/Psi/col/{company_id}", request=request)

    async def portfolio_metrics(self, request: Request, payload: Dict[str, Any]):
        return await self.post("/v1/portfolio/metrics", request=request, json=payload)

    async def rankings(self, request: Request, params: Dict[str, Any]):
        return await self.get("/v1/rankings/companies", request=request, params=params)

    async def batch_metrics(self, request: Request, payload: Dict[str, Any]):
        return await self.post("/v1/companies/batch-metrics", request=request, json=payload)

    async def vis_scatter(self, request: Request, params: Dict[str, Any]):
        return await self.get("/v1/vis/as-scatter", request=request, params=params)

    async def vis_layout(self, request: Request):
        return await self.get("/v1/vis/s-layout", request=request)

    async def geo_tier1(self, request: Request, params: Dict[str, Any]):
        return await self.get("/v1/geo/tier1", request=request, params=params)

    async def geo_tier2(self, request: Request, params: Dict[str, Any]):
        return await self.get("/v1/geo/tier2", request=request, params=params)

    async def product_details(self, request: Request, hs: str):
        return await self.get(f"/v1/products/{hs}", request=request)


latent_factor_service = LatentFactorService()
