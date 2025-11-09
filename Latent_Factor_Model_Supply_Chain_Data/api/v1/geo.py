from __future__ import annotations

import os
import pandas as pd
from fastapi import APIRouter, Depends, Query

from core.config import AppConfig, get_config
from data.ingest import load_locations_t1, load_locations_t2


router = APIRouter()


@router.get("/geo/tier1")
def geo_tier1(company: str = Query(...), cfg: AppConfig = Depends(get_config)):
    path = os.path.join(cfg.data_dir, "tier_1_locations_data.csv")
    if not os.path.exists(path):
        return {"locations": []}
    df = load_locations_t1(path)
    out = df[df["Company"].str.contains(company, case=False, na=False)][
        ["Company", "Product Name", "Location", "Latitude", "Longitude"]
    ]
    return {"locations": out.to_dict(orient="records")}


@router.get("/geo/tier2")
def geo_tier2(input_product: str = Query(...), cfg: AppConfig = Depends(get_config)):
    path = os.path.join(cfg.data_dir, "tier_2_locations_data.csv")
    if not os.path.exists(path):
        return {"locations": []}
    df = load_locations_t2(path)
    out = df[df["Input Product"].str.contains(input_product, case=False, na=False)][
        ["Input Product", "Location", "Latitude", "Longitude"]
    ]
    return {"locations": out.to_dict(orient="records")}

