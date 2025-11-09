from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile

project_root = Path(__file__).resolve().parents[2]
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

supply_chain_root = project_root / "supplychain_service_Fast_Api"
if str(supply_chain_root) not in sys.path:
    sys.path.append(str(supply_chain_root))

supply_chain_pkg = supply_chain_root / "supplychain_service"
if str(supply_chain_pkg) not in sys.path:
    sys.path.insert(0, str(supply_chain_pkg))

from supplychain_service_Fast_Api.supplychain_service import config as sc_config

from supplychain_service_Fast_Api.supplychain_service.helpers import (
    FUNCTION_DEFINITIONS,
    DB_PATH,
    get_products_by_company,
    get_stock_history,
    scenario_trace as sc_scenario_trace,
    trace_supply_chain as sc_trace_supply_chain,
)

from merged_fastapi_gateway.models.request_models import (
    ScenarioTraceJSON,
    StockHistoryQuery,
    TraceQuery,
)
from merged_fastapi_gateway.models.response_models import (
    LLMFunctionList,
    ProductsResponse,
    ScenarioTraceResponse,
    ServiceHealth,
    StockHistoryResponse,
    TraceResponse,
)


data_root = supply_chain_pkg / "data" / "supply_chain_data"
if data_root.exists():
    sc_config.SUPPLY_CHAIN_DATA_DIR = data_root
    sc_config.COMPANY_MAIN_PRODUCTS_FILE = data_root / "company_main_products.csv"
    sc_config.TIER_1_INPUT_PRODUCTS_FILE = data_root / "tier_1_input_products_data.csv"
    sc_config.TIER_2_INPUT_PRODUCTS_FILE = data_root / "tier_2_input_products_data.csv"
    sc_config.TIER_1_LOCATIONS_FILE = data_root / "tier_1_locations_data.csv"
    sc_config.TIER_2_LOCATIONS_FILE = data_root / "tier_2_locations_data.csv"


router = APIRouter(prefix="/api/v1/supply-chain", tags=["Supply Chain"])


@router.get("/health", response_model=ServiceHealth)
async def health():
    status = "healthy" if os.path.exists(DB_PATH) else "degraded"
    return {"status": status, "version": "1.0.0"}


@router.get("/functions", response_model=LLMFunctionList)
async def list_functions():
    return FUNCTION_DEFINITIONS


@router.get("/stock-history", response_model=StockHistoryResponse)
async def stock_history(params: StockHistoryQuery = Depends()):
    try:
        return get_stock_history(
            ticker=params.ticker,
            period=params.period,
            interval=params.interval,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/products", response_model=ProductsResponse)
async def company_products(ticker: str):
    try:
        df = get_products_by_company(ticker.upper())
        return ProductsResponse(products=df.to_dict(orient="records"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/trace", response_model=TraceResponse)
async def trace_supply_chain(params: TraceQuery = Depends()):
    try:
        return sc_trace_supply_chain(params.product, params.depth)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/scenario-trace", response_model=ScenarioTraceResponse)
async def scenario_trace(
    request: Request,
    portfolio: UploadFile | None = File(None),
    query: Optional[str] = Form(None),
    depth: Optional[int] = Form(None),
):
    content_type = request.headers.get("content-type", "")
    portfolio_path: Optional[str] = None

    if content_type.startswith("application/json"):
        payload = ScenarioTraceJSON.model_validate(await request.json())
        query = payload.query
        depth = payload.depth
        portfolio_path = payload.portfolio_path
    else:
        if query is None:
            raise HTTPException(status_code=400, detail="query is required")
        depth = depth if depth is not None else 2

        if portfolio:
            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tmp:
                    tmp.write(await portfolio.read())
                    portfolio_path = tmp.name
            except Exception as exc:
                raise HTTPException(status_code=500, detail=f"Error saving uploaded file: {exc}") from exc

    if depth is None:
        depth = 2
    if depth < 1 or depth > 5:
        raise HTTPException(status_code=422, detail="depth must be between 1 and 5")

    try:
        result = sc_scenario_trace(query, depth=depth, portfolio_path=portfolio_path)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Scenario trace unavailable: {exc}") from exc
    finally:
        if portfolio_path and os.path.exists(portfolio_path) and (not content_type.startswith("application/json")):
            try:
                os.remove(portfolio_path)
            except OSError:
                pass

    return result
