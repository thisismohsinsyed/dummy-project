from __future__ import annotations

from unittest.mock import AsyncMock

import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

project_root = Path(__file__).resolve().parents[2]
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from merged_fastapi_gateway.main import app
from merged_fastapi_gateway.routers import latent_factor_router, models_router, supply_chain_router


@pytest.mark.asyncio
async def test_models_scenarios(monkeypatch):
    payload = [
        {
            "target_mean": 0.06,
            "target_spread": 1.5,
            "description": "Moderate",
            "semantic_category": "moderate",
            "total_paths": 100,
        }
    ]
    monkeypatch.setattr(models_router.long_term_module, "get_scenarios", AsyncMock(return_value=payload))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/models/scenarios")

    assert response.status_code == 200
    assert response.json()[0]["target_mean"] == 0.06


@pytest.mark.asyncio
async def test_latent_get_config(monkeypatch):
    config = {
        "beta": 0.3,
        "d": 20,
        "k_sim": 50,
        "prune_A": 1e-6,
        "sparsify_S": True,
        "scale_C_rows": True,
        "topK_A_per_row": 200,
        "data_dir": "./data",
        "artifacts_dir": "./artifacts",
        "artifacts_history_dir": "./artifacts_history",
        "keep_last_builds": 5,
    }
    monkeypatch.setattr(latent_factor_router, "get_cfg", lambda cfg=None: config)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/latent/config")

    assert response.status_code == 200
    body = response.json()
    assert body["beta"] == 0.3
    assert body["d"] == 20


@pytest.mark.asyncio
async def test_supply_chain_stock_history(monkeypatch):
    history = {
        "sub_type": "stock_chart",
        "prices": [],
        "xKey": "date",
        "yKey": "close",
        "ticker": "TSLA",
        "period": "1y",
        "interval": "1d",
    }
    monkeypatch.setattr(supply_chain_router, "get_stock_history", lambda ticker, period, interval: history)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/supply-chain/stock-history", params={"ticker": "TSLA"})

    assert response.status_code == 200
    assert response.json()["ticker"] == "TSLA"
