from __future__ import annotations

from typing import List

import sys
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

project_root = Path(__file__).resolve().parents[2]
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

long_term_root = project_root / "Fast_Api_Short_Term_Long_Term_Model_Project"
if str(long_term_root) not in sys.path:
    sys.path.append(str(long_term_root))

from Fast_Api_Short_Term_Long_Term_Model_Project import main as long_term_module

from merged_fastapi_gateway.models.request_models import ScenarioQuery, ShortTermDemoQuery
from merged_fastapi_gateway.models.response_models import (
    ScenarioDataResponse,
    ScenarioInfo,
    ServiceHealth,
    ShortTermBaselineRow,
    ShortTermDemoResponse,
    ShortTermLevel,
)


long_term_data_dir = long_term_root / "data"
if long_term_data_dir.exists():
    long_term_module.DATA_DIR = long_term_data_dir
    long_term_module.LIBRARY_FILE = long_term_data_dir / "final_path_statistics_library.csv"
    long_term_module.PARAM_FILE = long_term_data_dir / "param_library.csv"
    long_term_module.SHORT_TERM_BASELINE_FILE = long_term_data_dir / "normal_vs_fragile_table.csv"
    if hasattr(long_term_module.load_data, "cache_clear"):
        long_term_module.load_data.cache_clear()
    if hasattr(long_term_module.load_short_term_baseline, "cache_clear"):
        long_term_module.load_short_term_baseline.cache_clear()


router = APIRouter(prefix="/api/v1/models", tags=["Models"])


@router.get("/scenarios", response_model=List[ScenarioInfo])
async def list_scenarios():
    return await long_term_module.get_scenarios()


@router.get("/scenario-data", response_model=ScenarioDataResponse)
async def get_scenario_data(params: ScenarioQuery = Depends()):
    return await long_term_module.get_scenario_data(mean=params.mean, spread=params.spread)


@router.get("/short-term/levels", response_model=List[ShortTermLevel])
async def short_term_levels():
    return await long_term_module.get_short_term_levels()


@router.get("/short-term/baseline", response_model=List[ShortTermBaselineRow])
async def short_term_baseline():
    return await long_term_module.get_short_term_baseline()


@router.get("/short-term/demo", response_model=ShortTermDemoResponse)
async def short_term_demo(params: ShortTermDemoQuery = Depends()):
    return await long_term_module.short_term_demo_summary(
        level=params.level,
        n_paths=params.n_paths,
        random_state=params.random_state,
    )


@router.get("/health", response_model=ServiceHealth)
async def models_health():
    data = await long_term_module.health_check()
    if isinstance(data, dict) and "status" in data:
        return data
    raise HTTPException(status_code=502, detail="Invalid health response from models service")
