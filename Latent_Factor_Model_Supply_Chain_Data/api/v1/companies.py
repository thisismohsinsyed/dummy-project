from __future__ import annotations

import json
import os
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from core.config import AppConfig, get_config


router = APIRouter()


def _load_index(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/companies")
def list_companies(
    query: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=1000),
    cfg: AppConfig = Depends(get_config),
):
    path = os.path.join(cfg.artifacts_dir, "company_index.json")
    if not os.path.exists(path):
        return {"items": [], "total": 0}
    index = _load_index(path)
    items = []
    for name, cid in index.items():
        if query and query.lower() not in name.lower():
            continue
        items.append({"company_id": cid, "name": name})
    # Deduplicate by company_id keeping first name occurrence
    seen = set()
    dedup = []
    for it in items:
        if it["company_id"] not in seen:
            seen.add(it["company_id"])
            dedup.append(it)
    return {"items": dedup[:limit], "total": len(dedup)}


@router.get("/companies/{company_id}")
def get_company(company_id: int, cfg: AppConfig = Depends(get_config)):
    path = os.path.join(cfg.artifacts_dir, "company_index.json")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="No build available")
    index = _load_index(path)
    # Reverse map id -> names
    names = [k for k, v in index.items() if v == company_id]
    if not names:
        raise HTTPException(status_code=404, detail="Company not found")
    return {"company_id": company_id, "names": names}

