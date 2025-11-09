from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional

from core.config import AppConfig, get_config, set_config


def create_app() -> FastAPI:
    app = FastAPI(title="Supply-Chain Structural Risk API", version="1.0.0")

    # Health
    @app.get("/v1/health")
    def health(cfg: AppConfig = Depends(get_config)):
        meta = cfg.read_meta()
        return JSONResponse(
            {
                "status": "ok",
                "build_id": meta.get("build_id"),
                "n_firms": meta.get("n_firms"),
                "p_products": meta.get("p_products"),
                "d": meta.get("d"),
                "beta": meta.get("beta"),
            }
        )

    # Config endpoints
    @app.get("/v1/config")
    def get_cfg(cfg: AppConfig = Depends(get_config)):
        return cfg.to_public_dict()

    @app.put("/v1/config")
    def put_cfg(
        new_cfg: dict,
        authorization: Optional[str] = Header(None),
        cfg: AppConfig = Depends(get_config),
    ):
        # Simple bearer token auth for admin routes
        if not cfg.check_admin_auth(authorization):
            raise HTTPException(status_code=401, detail="Unauthorized")
        set_config(cfg.update_from_dict(new_cfg))
        return get_cfg()

    # Routers (added after module imports to avoid circulars)
    from api.v1 import admin, companies, matrices, portfolio, vis, geo, products

    app.include_router(admin.router, prefix="/v1", tags=["admin"])
    app.include_router(companies.router, prefix="/v1", tags=["companies"])
    app.include_router(matrices.router, prefix="/v1", tags=["matrices"])
    app.include_router(portfolio.router, prefix="/v1", tags=["portfolio"])
    app.include_router(vis.router, prefix="/v1", tags=["visualization"])
    app.include_router(geo.router, prefix="/v1", tags=["geo"])
    app.include_router(products.router, prefix="/v1", tags=["products"])

    return app


app = create_app()
