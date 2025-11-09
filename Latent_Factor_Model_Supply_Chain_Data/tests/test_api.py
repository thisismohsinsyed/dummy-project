from __future__ import annotations

import json
import os
from typing import List

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from app.main import app
import os


client = TestClient(app)


def _maybe_set_data_dir():
    data_dir = os.environ.get("DATA_DIR")
    if data_dir:
        headers = {}
        token = os.environ.get("API_TOKEN", "")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        r = client.put("/v1/config", json={"data_dir": data_dir}, headers=headers)
        assert r.status_code == 200, f"Failed to set data_dir: {r.text}"


def _post_build():
    _maybe_set_data_dir()
    r = client.post("/v1/build")
    if r.status_code == 401:
        token = os.environ.get("API_TOKEN", "")
        assert token, "API_TOKEN required for admin endpoints during tests"
        r = client.post("/v1/build", headers={"Authorization": f"Bearer {token}"})
    return r


def test_build_then_health_and_sizes():
    # Trigger build (admin route)
    r = _post_build()
    assert r.status_code == 200, r.text
    meta = r.json()
    assert "build_id" in meta
    assert meta["n_firms"] >= 1

    # Health after build
    r = client.get("/v1/health")
    assert r.status_code == 200
    h = r.json()
    assert h["status"] == "ok"
    assert h["build_id"] == meta["build_id"]

    # Sizes
    r = client.get("/v1/matrix/sizes")
    assert r.status_code == 200
    sizes = r.json()
    assert sizes["n"] >= 1
    assert sizes["p"] >= 1
    assert sizes["nnz_A"] >= 0
    assert sizes["nnz_S"] >= 0


def _get_some_company_ids(limit: int = 3) -> List[int]:
    r = client.get(f"/v1/companies?limit={limit}")
    assert r.status_code == 200
    items = r.json().get("items", [])
    ids = [it["company_id"] for it in items]
    # fallback to 0..limit-1 if index list is empty
    if not ids:
        ids = list(range(limit))
    return ids


def test_companies_and_matrices_and_metrics():
    # Ensure built
    _ = _post_build()
    ids = _get_some_company_ids(3)

    # Company detail
    r = client.get(f"/v1/companies/{ids[0]}")
    assert r.status_code == 200
    detail = r.json()
    assert detail["company_id"] == ids[0]
    assert isinstance(detail.get("names", []), list)

    # A row (suppliers)
    r = client.get(f"/v1/matrix/A/row/{ids[0]}?top=10")
    assert r.status_code == 200
    row = r.json()
    assert row["company_id"] == ids[0]
    assert "suppliers" in row

    # A col (users)
    r = client.get(f"/v1/matrix/A/col/{ids[0]}?top=10")
    assert r.status_code == 200
    col = r.json()
    assert col["company_id"] == ids[0]
    assert "users" in col

    # S row (similar)
    r = client.get(f"/v1/matrix/S/row/{ids[0]}?top=10")
    assert r.status_code == 200
    sims = r.json()
    assert sims["company_id"] == ids[0]
    assert "similar" in sims

    # Portfolio metrics (equal weights for 2-3 ids)
    weights = [{"company_id": int(i), "weight": 1.0} for i in ids]
    r = client.post("/v1/portfolio/metrics", json={"weights": weights, "normalize": True})
    assert r.status_code == 200, r.text
    res = r.json()
    for key in ["fragility", "R", "R0", "H_div_bits", "N_eff", "rho_top", "v"]:
        assert key in res


def test_visualization_endpoints():
    _ = _post_build()
    # A–S scatter
    r = client.get("/v1/vis/as-scatter?y=psi1")
    assert r.status_code == 200
    payload = r.json()
    assert "points" in payload
    assert isinstance(payload["points"], list)

    # S-layout
    r = client.get("/v1/vis/s-layout")
    assert r.status_code == 200
    layout = r.json()
    assert "nodes" in layout and "edges" in layout
    assert isinstance(layout["nodes"], list)
    assert isinstance(layout["edges"], list)


def test_geo_endpoints_smoke():
    _ = _post_build()
    # These endpoints may return empty lists depending on CSV content.
    # Use a company name and input product from the CSVs if available.
    base = os.path.join(os.getcwd(), "supply_chain_data")
    cp = pd.read_csv(os.path.join(base, "tier_1_locations_data.csv"), dtype=str)
    t2 = pd.read_csv(os.path.join(base, "tier_2_locations_data.csv"), dtype=str)

    if not cp.empty:
        if "Company" in cp.columns:
            company_q = cp["Company"].iloc[0]
        elif "Company Name" in cp.columns:
            company_q = cp["Company Name"].iloc[0]
        else:
            company_q = ""
    else:
        company_q = "A"
    if not t2.empty:
        if "Input Product" in t2.columns:
            input_q = t2["Input Product"].iloc[0]
        elif "Product Name" in t2.columns:
            input_q = t2["Product Name"].iloc[0]
        else:
            input_q = ""
    else:
        input_q = "A"

    r = client.get(f"/v1/geo/tier1", params={"company": company_q})
    assert r.status_code == 200
    body = r.json()
    assert "locations" in body

    r = client.get(f"/v1/geo/tier2", params={"input_product": input_q})
    assert r.status_code == 200
    body = r.json()
    assert "locations" in body
