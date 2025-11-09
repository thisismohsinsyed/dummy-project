from __future__ import annotations

import os
import json
import numpy as np
import scipy.sparse as sp
from fastapi import APIRouter, Depends, HTTPException

from core.config import AppConfig, get_config
from model.cache import load_sparse_npz


router = APIRouter()


def _load_indices(cfg: AppConfig):
    base = cfg.artifacts_dir
    pth_c = os.path.join(base, "company_index.json")
    pth_p = os.path.join(base, "product_index.json")
    if not (os.path.exists(pth_c) and os.path.exists(pth_p)):
        raise HTTPException(status_code=404, detail="No build available")
    with open(pth_c, "r", encoding="utf-8") as f:
        company_index = json.load(f)
    with open(pth_p, "r", encoding="utf-8") as f:
        product_index = json.load(f)
    # reverse maps for display
    company_names = {}
    for name, cid in company_index.items():
        # prefer longer names where multiple aliases map to same id
        if cid not in company_names or len(name) > len(company_names[cid]):
            company_names[cid] = name
    product_names = {v: k for k, v in product_index.items()}
    return company_index, product_index, company_names, product_names


@router.get("/products/{hs}")
def product_details(hs: str, cfg: AppConfig = Depends(get_config)):
    R = load_sparse_npz(os.path.join(cfg.artifacts_dir, "R.npz"))
    C = load_sparse_npz(os.path.join(cfg.artifacts_dir, "C.npz"))
    company_index, product_index, company_names, product_names = _load_indices(cfg)
    if hs not in product_index:
        raise HTTPException(status_code=404, detail="Unknown product HS")
    k = product_index[hs]

    # Producers: companies with R[i,k] > 0
    col = R.getcol(k)
    prod_idx = np.argsort(col.data)[::-1]
    producers = [
        {"company_id": int(col.indices[i]), "share": float(col.data[i]), "name": company_names.get(int(col.indices[i]), str(col.indices[i]))}
        for i in prod_idx[:100]
    ]

    # Users: firms whose outputs use product k as an input
    # u[i] ≈ sum_p R[i,p] * C[p,k]
    C_col = C.getcol(k)
    # For each product p that uses k, distribute weight to firms by R[:,p]
    u = np.zeros(R.shape[0], dtype=float)
    for p_idx, w in zip(C_col.indices, C_col.data):
        R_col = R.getcol(int(p_idx))
        if R_col.nnz:
            u[R_col.indices] += w * R_col.data
    top = np.argsort(u)[::-1][:100]
    users = [
        {"company_id": int(i), "weight": float(u[i]), "name": company_names.get(int(i), str(i))}
        for i in top if u[i] > 0
    ]

    return {
        "product_hs": hs,
        "product_label": hs,
        "producers": producers,
        "users": users,
    }

