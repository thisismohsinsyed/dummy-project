from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException
from typing import Optional

from core.config import AppConfig, get_config
from model.build import run_build


router = APIRouter()


@router.post("/build")
def build_endpoint(
    authorization: Optional[str] = Header(None),
    cfg: AppConfig = Depends(get_config),
):
    if not cfg.check_admin_auth(authorization):
        raise HTTPException(status_code=401, detail="Unauthorized")
    meta = run_build(cfg)
    return meta


@router.get("/build/status")
def build_status(cfg: AppConfig = Depends(get_config)):
    return cfg.read_meta()


@router.post("/ingest")
def ingest(
    body: Optional[dict] = None,
    authorization: Optional[str] = Header(None),
    cfg: AppConfig = Depends(get_config),
):
    if not cfg.check_admin_auth(authorization):
        raise HTTPException(status_code=401, detail="Unauthorized")
    body = body or {}
    updates = {}
    # Allow overriding data_dir or individual paths (future)
    if "data_dir" in body:
        updates["data_dir"] = body["data_dir"]
    if "artifacts_dir" in body:
        updates["artifacts_dir"] = body["artifacts_dir"]
    if updates:
        from core.config import set_config

        set_config(cfg.update_from_dict(updates))
    return {"message": "ingest config updated", "config": cfg.to_public_dict()}
