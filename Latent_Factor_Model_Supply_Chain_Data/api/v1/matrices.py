from __future__ import annotations

import os
import numpy as np
import scipy.sparse as sp
from fastapi import APIRouter, Depends, HTTPException, Query

from core.config import AppConfig, get_config
from model.cache import load_sparse_npz


router = APIRouter()


def _load_matrix(cfg: AppConfig, name: str) -> sp.csr_matrix:
    path = os.path.join(cfg.artifacts_dir, f"{name}.npz")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail=f"Matrix {name} not available; run /v1/build")
    return load_sparse_npz(path)


@router.get("/matrix/sizes")
def matrix_sizes(cfg: AppConfig = Depends(get_config)):
    A = _load_matrix(cfg, "A")
    S = _load_matrix(cfg, "S")
    R = _load_matrix(cfg, "R")
    n, p = R.shape
    return {
        "n": int(n),
        "p": int(p),
        "nnz_A": int(A.nnz),
        "nnz_S": int(S.nnz),
    }


@router.get("/matrix/A/row/{company_id}")
def top_suppliers(company_id: int, top: int = Query(50, ge=1, le=500), cfg: AppConfig = Depends(get_config)):
    A = _load_matrix(cfg, "A")
    if company_id < 0 or company_id >= A.shape[0]:
        raise HTTPException(status_code=400, detail="Invalid company_id")
    row = A.getrow(company_id)
    idx = np.argsort(row.data)[::-1][:top]
    suppliers = [
        {"supplier_id": int(row.indices[i]), "weight": float(row.data[i])} for i in idx
    ]
    return {"company_id": company_id, "suppliers": suppliers}


@router.get("/matrix/A/col/{company_id}")
def top_users(company_id: int, top: int = Query(50, ge=1, le=500), cfg: AppConfig = Depends(get_config)):
    A = _load_matrix(cfg, "A").tocsc()
    if company_id < 0 or company_id >= A.shape[1]:
        raise HTTPException(status_code=400, detail="Invalid company_id")
    col = A.getcol(company_id)
    data = col.data
    indices = col.indices
    idx = np.argsort(data)[::-1][:top]
    users = [{"user_id": int(indices[i]), "weight": float(data[i])} for i in idx]
    return {"company_id": company_id, "users": users}


@router.get("/matrix/S/row/{company_id}")
def top_similar(company_id: int, top: int = Query(50, ge=1, le=500), cfg: AppConfig = Depends(get_config)):
    S = _load_matrix(cfg, "S")
    if company_id < 0 or company_id >= S.shape[0]:
        raise HTTPException(status_code=400, detail="Invalid company_id")
    row = S.getrow(company_id)
    idx = np.argsort(row.data)[::-1][:top]
    sims = [{"company_id": int(row.indices[i]), "similarity": float(row.data[i])} for i in idx]
    return {"company_id": company_id, "similar": sims}


@router.get("/matrix/Psi/col/{company_id}")
def psi_vector(company_id: int, cfg: AppConfig = Depends(get_config)):
    import os
    from model.cache import load_npy

    path = os.path.join(cfg.artifacts_dir, "Psi.npy")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="Psi not available; run /v1/build")
    Psi = load_npy(path)
    if company_id < 0 or company_id >= Psi.shape[1]:
        raise HTTPException(status_code=400, detail="Invalid company_id")
    vec = Psi[:, company_id].tolist()
    return {"company_id": company_id, "psi": vec}
