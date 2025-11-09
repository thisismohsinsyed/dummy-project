from __future__ import annotations

import os
import numpy as np
from fastapi import APIRouter, Depends, Query

from core.config import AppConfig, get_config
from model.cache import load_sparse_npz, load_npy
from model.risk import per_company_metrics


router = APIRouter()


@router.get("/vis/as-scatter")
def as_scatter(
    y: str = Query("psi1", pattern="^(psi1|Sww)$"),
    cfg: AppConfig = Depends(get_config),
):
    A = load_sparse_npz(os.path.join(cfg.artifacts_dir, "A.npz"))
    S = load_sparse_npz(os.path.join(cfg.artifacts_dir, "S.npz"))
    Psi = load_npy(os.path.join(cfg.artifacts_dir, "Psi.npy"))
    eigvals = load_npy(os.path.join(cfg.artifacts_dir, "eigvals.npy"))

    n = A.shape[0]
    # x: adjacency intensity
    x = np.asarray(A.sum(axis=1)).ravel()
    # default portfolio equal weights
    w = np.ones(n) / max(1, n)
    if y == "psi1":
        # per-firm first coordinate of embedding
        y_vals = Psi[0, :]
    else:
        y_vals = (S @ w)
        y_vals = np.array(y_vals).ravel()

    # Per-company metrics for color/size
    metrics = per_company_metrics(Psi, eigvals, A, beta=cfg.beta)
    fragility = metrics["fragility"]
    Neff = metrics["N_eff"]

    points = [
        {
            "company_id": int(i),
            "x_adj_intensity": float(x[i]),
            "y_similarity": float(y_vals[i]),
            "fragility": float(fragility[i]),
            "N_eff": float(Neff[i]),
        }
        for i in range(n)
    ]
    return {"points": points}


@router.get("/vis/s-layout")
def s_layout(cfg: AppConfig = Depends(get_config)):
    coords = load_npy(os.path.join(cfg.artifacts_dir, "layout.npy"))
    A = load_sparse_npz(os.path.join(cfg.artifacts_dir, "A.npz"))
    nodes = [
        {"id": int(i), "x": float(coords[i, 0]), "y": float(coords[i, 1])}
        for i in range(coords.shape[0])
    ]
    coo = A.tocoo()
    edges = [
        {"source": int(j), "target": int(i), "weight": float(w)}
        for i, j, w in zip(coo.row, coo.col, coo.data)
    ]
    return {"nodes": nodes, "edges": edges}
