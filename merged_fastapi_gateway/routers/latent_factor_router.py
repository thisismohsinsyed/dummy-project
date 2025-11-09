from __future__ import annotations

import sys
from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import JSONResponse

project_root = Path(__file__).resolve().parents[2]
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

latent_root = project_root / "Latent_Factor_Model_Supply_Chain_Data"
if str(latent_root) not in sys.path:
    sys.path.append(str(latent_root))

from Latent_Factor_Model_Supply_Chain_Data.api.v1 import (
    admin,
    companies,
    geo,
    matrices,
    portfolio,
    products,
    vis,
)
from Latent_Factor_Model_Supply_Chain_Data.core.config import AppConfig, get_config, set_config


router = APIRouter()

latent_router = APIRouter(prefix="/api/v1/latent")


@latent_router.get("/health")
def latent_health(cfg: AppConfig = Depends(get_config)):
    meta = cfg.read_meta()
    return JSONResponse(
        {
            "status": "ok" if meta else "degraded",
            "build_id": meta.get("build_id"),
            "n_firms": meta.get("n_firms"),
            "p_products": meta.get("p_products"),
            "d": meta.get("d"),
            "beta": meta.get("beta"),
        }
    )


@latent_router.get("/config")
def get_cfg(cfg: AppConfig = Depends(get_config)):
    return cfg.to_public_dict()


@latent_router.put("/config")
def put_cfg(
    new_cfg: dict,
    authorization: str | None = Header(default=None),
    cfg: AppConfig = Depends(get_config),
):
    if not cfg.check_admin_auth(authorization):
        raise HTTPException(status_code=401, detail="Unauthorized")
    updated = cfg.update_from_dict(new_cfg)
    set_config(updated)
    return updated.to_public_dict()

latent_router.include_router(admin.router, prefix="/v1", tags=["Latent Admin"])
latent_router.include_router(companies.router, prefix="/v1", tags=["Latent Companies"])
latent_router.include_router(matrices.router, prefix="/v1", tags=["Latent Matrices"])
latent_router.include_router(portfolio.router, prefix="/v1", tags=["Latent Portfolio"])
latent_router.include_router(vis.router, prefix="/v1", tags=["Latent Visualization"])
latent_router.include_router(geo.router, prefix="/v1", tags=["Latent Geo"])
latent_router.include_router(products.router, prefix="/v1", tags=["Latent Products"])

router.include_router(latent_router)
