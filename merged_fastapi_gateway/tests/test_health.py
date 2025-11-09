from __future__ import annotations

from unittest.mock import AsyncMock

import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

project_root = Path(__file__).resolve().parents[2]
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

from merged_fastapi_gateway import main as gateway_main
from merged_fastapi_gateway.main import app


@pytest.fixture(autouse=True)
def mock_health_checks(monkeypatch):
    monkeypatch.setattr(gateway_main, "get_models_health", AsyncMock(return_value={"status": "healthy"}))
    monkeypatch.setattr(gateway_main, "get_latent_health_status", lambda: {"status": "healthy"})
    monkeypatch.setattr(gateway_main, "get_supply_chain_health_status", lambda: {"status": "healthy"})


@pytest.mark.asyncio
async def test_health_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_health_detailed(monkeypatch):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health/detailed")
    data = response.json()
    assert response.status_code == 200
    assert data["status"] == "healthy"
    assert set(data["services"].keys()) == {"models", "latent", "supply_chain"}


@pytest.mark.asyncio
async def test_readiness_unhealthy(monkeypatch):
    monkeypatch.setattr(gateway_main, "get_latent_health_status", lambda: {"status": "unhealthy"})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/ready")

    assert response.status_code == 503
    data = response.json()
    assert data["error"]["code"] == "HTTP_503"
