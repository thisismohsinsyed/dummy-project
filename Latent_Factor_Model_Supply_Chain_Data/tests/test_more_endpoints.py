from __future__ import annotations

import os
from fastapi.testclient import TestClient
from app.main import app


client = TestClient(app)


def _ensure_build():
    r = client.post("/v1/build")
    if r.status_code == 401:
        token = os.environ.get("API_TOKEN", "")
        assert token
        r = client.post("/v1/build", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200


def test_products_and_rankings_and_psi():
    _ensure_build()
    # Psi vector
    r = client.get("/v1/matrix/Psi/col/0")
    assert r.status_code == 200
    body = r.json()
    assert "psi" in body and isinstance(body["psi"], list)

    # Rankings
    r = client.get("/v1/rankings/companies?by=fragility&limit=10")
    assert r.status_code == 200
    items = r.json().get("items", [])
    assert isinstance(items, list)

    # Products (grab one HS key from product_index)
    import json

    with open(os.path.join(os.getcwd(), "artifacts", "product_index.json"), "r", encoding="utf-8") as f:
        pidx = json.load(f)
    hs = next(iter(pidx.keys()))
    r = client.get(f"/v1/products/{hs}")
    assert r.status_code == 200
    body = r.json()
    assert body["product_hs"] == hs

