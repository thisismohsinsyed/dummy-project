from __future__ import annotations

from fastapi import Request

from merged_fastapi_gateway.config import settings
from merged_fastapi_gateway.services.base_service import BaseService


class ShortLongTermService(BaseService):
    def __init__(self) -> None:
        super().__init__(
            base_url=str(settings.SERVICE_1_URL),
            service_name="short_long_term",
            health_path="/health",
        )

    async def list_scenarios(self, request: Request):
        return await self.get("/long_term/scenarios", request=request)

    async def get_scenario(self, request: Request, *, mean: float, spread: float):
        params = {"mean": mean, "spread": spread}
        return await self.get("/long_term/paths", request=request, params=params)

    async def short_term_levels(self, request: Request):
        return await self.get("/short_term/levels", request=request)

    async def short_term_baseline(self, request: Request):
        return await self.get("/short_term/baseline", request=request)

    async def short_term_demo(self, request: Request, *, level: int, n_paths: int, random_state: int | None):
        params = {"level": level, "n_paths": n_paths}
        if random_state is not None:
            params["random_state"] = random_state
        return await self.get("/short_term/demo_summary", request=request, params=params)

    async def health(self, request: Request):
        return await self.get("/health", request=request)


short_long_term_service = ShortLongTermService()
