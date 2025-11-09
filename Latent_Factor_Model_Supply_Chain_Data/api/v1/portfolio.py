from __future__ import annotations

import os
from typing import List, Optional

import numpy as np
import scipy.sparse as sp
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core.config import AppConfig, get_config
from model.cache import load_sparse_npz, load_npy
from model.risk import portfolio_metrics, per_company_metrics


router = APIRouter()


class WeightItem(BaseModel):
    company_id: Optional[int] = None
    ticker: Optional[str] = None
    weight: float


class PortfolioRequest(BaseModel):
    weights: List[WeightItem]
    normalize: bool = True


@router.post("/portfolio/metrics")
def portfolio_metrics_endpoint(req: PortfolioRequest, cfg: AppConfig = Depends(get_config)):
    # Load artifacts
    A = load_sparse_npz(os.path.join(cfg.artifacts_dir, "A.npz"))
    Psi = load_npy(os.path.join(cfg.artifacts_dir, "Psi.npy"))
    eigvals = load_npy(os.path.join(cfg.artifacts_dir, "eigvals.npy"))

    n = A.shape[0]
    w = np.zeros(n, dtype=float)

    # Map items to indices
    if os.path.exists(os.path.join(cfg.artifacts_dir, "company_index.json")):
        import json

        with open(os.path.join(cfg.artifacts_dir, "company_index.json"), "r", encoding="utf-8") as f:
            company_index = json.load(f)
    else:
        company_index = {}

    for item in req.weights:
        idx = None
        if item.company_id is not None:
            idx = int(item.company_id)
        elif item.ticker is not None and item.ticker in company_index:
            idx = int(company_index[item.ticker])
        if idx is None or idx < 0 or idx >= n:
            raise HTTPException(status_code=400, detail=f"Invalid company reference: {item}")
        w[idx] += float(item.weight)

    if req.normalize and w.sum() > 0:
        w = w / w.sum()

    res = portfolio_metrics(w, Psi, eigvals, A, beta=cfg.beta)
    return res


@router.get("/rankings/companies")
def rankings_companies(by: str = "fragility", limit: int = 200, cfg: AppConfig = Depends(get_config)):
    import os
    A = load_sparse_npz(os.path.join(cfg.artifacts_dir, "A.npz"))
    Psi = load_npy(os.path.join(cfg.artifacts_dir, "Psi.npy"))
    eigvals = load_npy(os.path.join(cfg.artifacts_dir, "eigvals.npy"))
    metrics = per_company_metrics(Psi, eigvals, A, beta=cfg.beta)
    key = "fragility" if by not in metrics else by
    vals = metrics[key]
    order = np.argsort(vals)[::-1]
    top = order[:limit]
    items = [
        {
            "company_id": int(i),
            "fragility": float(metrics["fragility"][i]),
            "H_div_bits": float(metrics["H_div_bits"][i]),
            "N_eff": float(metrics["N_eff"][i]),
        }
        for i in top
        if np.isfinite(metrics["fragility"][i])
    ]
    return {"by": key, "items": items}


class BatchMetricsRequest(BaseModel):
    company_ids: List[int]


@router.post("/companies/batch-metrics")
def batch_metrics(req: BatchMetricsRequest, cfg: AppConfig = Depends(get_config)):
    import os
    A = load_sparse_npz(os.path.join(cfg.artifacts_dir, "A.npz"))
    Psi = load_npy(os.path.join(cfg.artifacts_dir, "Psi.npy"))
    eigvals = load_npy(os.path.join(cfg.artifacts_dir, "eigvals.npy"))
    metrics = per_company_metrics(Psi, eigvals, A, beta=cfg.beta)
    out = []
    for cid in req.company_ids:
        i = int(cid)
        if i < 0 or i >= Psi.shape[1]:
            continue
        out.append(
            {
                "company_id": i,
                "fragility": float(metrics["fragility"][i]),
                "H_div_bits": float(metrics["H_div_bits"][i]),
                "N_eff": float(metrics["N_eff"][i]),
            }
        )
    return {"items": out}
