from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

LATENT_ROOT = PROJECT_ROOT / "Latent_Factor_Model_Supply_Chain_Data"
if str(LATENT_ROOT) not in sys.path:
    sys.path.append(str(LATENT_ROOT))

SUPPLY_ROOT = PROJECT_ROOT / "supplychain_service_Fast_Api"
if str(SUPPLY_ROOT) not in sys.path:
    sys.path.append(str(SUPPLY_ROOT))

SUPPLY_PKG = SUPPLY_ROOT / "supplychain_service"
if str(SUPPLY_PKG) not in sys.path:
    sys.path.insert(0, str(SUPPLY_PKG))

from merged_fastapi_gateway.config import settings
from merged_fastapi_gateway.middleware.error_handler import add_exception_handlers
from merged_fastapi_gateway.middleware.logging_middleware import LoggingMiddleware
from merged_fastapi_gateway.middleware.rate_limit_middleware import RateLimitMiddleware
from merged_fastapi_gateway.middleware.request_id_middleware import RequestIDMiddleware
from merged_fastapi_gateway.routers import latent_factor_router, models_router, supply_chain_router

from Fast_Api_Short_Term_Long_Term_Model_Project.main import health_check as long_term_health_check
from Latent_Factor_Model_Supply_Chain_Data.core.config import get_config
from supplychain_service_Fast_Api.supplychain_service.helpers import DB_PATH


logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("gateway")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Gateway starting up")
    try:
        yield
    finally:
        logger.info("Gateway shutdown complete")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Unified API Gateway for supply chain analytics",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS configuration
if settings.CORS_ORIGINS:
    allow_origins = settings.CORS_ORIGINS
else:
    allow_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=settings.CORS_CREDENTIALS,
    allow_methods=settings.CORS_METHODS,
    allow_headers=settings.CORS_HEADERS,
)

app.add_middleware(RequestIDMiddleware, header_name=settings.REQUEST_ID_HEADER)
app.add_middleware(LoggingMiddleware)
if settings.ENABLE_RATE_LIMIT:
    app.add_middleware(
        RateLimitMiddleware,
        limit=settings.RATE_LIMIT_REQUESTS,
        window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
    )

add_exception_handlers(app)

# Routers
app.include_router(models_router.router)
app.include_router(latent_factor_router.router)
app.include_router(supply_chain_router.router)


async def get_models_health() -> Dict[str, str]:
    return await long_term_health_check()


def get_latent_health_status() -> Dict[str, str | Dict[str, str | int]]:
    cfg = get_config()
    meta = cfg.read_meta()
    status = "healthy" if meta else "degraded"
    return {
        "status": status,
        "details": meta,
    }


def get_supply_chain_health_status() -> Dict[str, str]:
    status = "healthy" if os.path.exists(DB_PATH) else "degraded"
    return {"status": status}


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health():
    models_health = await get_models_health()
    latent_status = get_latent_health_status()
    supply_status = get_supply_chain_health_status()

    overall = "healthy"
    for entry in (models_health.get("status"), latent_status.get("status"), supply_status.get("status")):
        if entry != "healthy":
            overall = "degraded"
            break

    return {
        "status": overall,
        "version": settings.APP_VERSION,
    }


@app.get("/health/detailed")
async def health_detailed():
    services: Dict[str, str] = {}

    try:
        models_health = await get_models_health()
        services["models"] = models_health.get("status", "unknown")
    except Exception as exc:  # pragma: no cover
        services["models"] = f"error: {exc}"

    latent_health = get_latent_health_status()
    services["latent"] = latent_health.get("status", "unknown")

    supply_health = get_supply_chain_health_status()
    services["supply_chain"] = supply_health.get("status", "unknown")

    unhealthy_count = sum(1 for s in services.values() if s != "healthy")
    status = "healthy"
    if unhealthy_count > 0:
        status = "degraded"
    if unhealthy_count > settings.ALLOWED_HEALTH_DEGRADATION:
        status = "unhealthy"

    return {
        "status": status,
        "services": services,
        "version": settings.APP_VERSION,
    }


@app.get("/ready")
async def readiness():
    from fastapi import HTTPException  # local import to avoid circular

    models_status = (await get_models_health()).get("status", "unknown")
    latent_status = get_latent_health_status().get("status", "unknown")
    supply_status = get_supply_chain_health_status().get("status", "unknown")

    unhealthy = [
        {"service": "models", "status": models_status},
        {"service": "latent", "status": latent_status},
        {"service": "supply_chain", "status": supply_status},
    ]

    failing = [entry for entry in unhealthy if entry["status"] != "healthy"]

    if failing:
        raise HTTPException(status_code=503, detail={"status": "unhealthy", "details": failing})

    return {"status": "ready"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("merged_fastapi_gateway.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
