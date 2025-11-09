from __future__ import annotations

import numpy as np
import scipy.sparse as sp
from typing import Dict, Any


def compute_M_sym(Psi: np.ndarray, A: sp.csr_matrix, beta: float) -> np.ndarray:
    # M = Psi (I + beta A) Psi^T = Psi Psi^T + beta Psi A Psi^T
    term0 = Psi @ Psi.T  # d x d = Λ
    term1 = Psi @ (A @ Psi.T)  # d x d
    M = term0 + beta * term1
    return 0.5 * (M + M.T)


def portfolio_metrics(
    w: np.ndarray,
    Psi: np.ndarray,
    eigvals_S: np.ndarray,
    A: sp.csr_matrix,
    beta: float,
) -> Dict[str, Any]:
    # Normalize weights to sum=1 if positive
    w = np.asarray(w, dtype=float).ravel()
    if w.sum() > 0:
        w = w / w.sum()

    # Embedding portfolio
    v = Psi @ w  # d

    # R0 = v^T (Psi Psi^T) v = sum_i lambda_i * v_i^2
    R0 = float(np.dot(eigvals_S, v * v))

    # R via M_sym
    M_sym = compute_M_sym(Psi, A, beta)
    R = float(v.T @ (M_sym @ v))

    fragility = R / R0 if R0 > 0 else float("nan")

    # Diversification via eigenmodes of M_sym
    lam, Q = np.linalg.eigh(M_sym)
    lam = np.clip(lam, 0.0, None)
    # Sort descending
    idx = np.argsort(lam)[::-1]
    lam = lam[idx]
    Q = Q[:, idx]
    proj = Q.T @ v  # mode coordinates
    power = lam * (proj ** 2)
    denom = power.sum()
    if denom <= 0:
        H_bits = 0.0
        N_eff = 1.0
        rho_top = []
    else:
        rho = power / denom
        # Shannon entropy in bits
        mask = rho > 1e-18
        H_bits = float(-(rho[mask] * np.log2(rho[mask])).sum())
        N_eff = float(2 ** H_bits)
        k = min(3, rho.shape[0])
        rho_top = [{"mode": int(i + 1), "rho": float(rho[i])} for i in range(k)]

    return {
        "fragility": float(fragility),
        "R": float(R),
        "R0": float(R0),
        "H_div_bits": float(H_bits),
        "N_eff": float(N_eff),
        "rho_top": rho_top,
        "v": v.tolist(),
    }


def per_company_metrics(
    Psi: np.ndarray,
    eigvals_S: np.ndarray,
    A: sp.csr_matrix,
    beta: float,
) -> dict:
    # Compute once
    M_sym = compute_M_sym(Psi, A, beta)
    lam, Q = np.linalg.eigh(M_sym)
    lam = np.clip(lam, 0.0, None)
    order = np.argsort(lam)[::-1]
    lam = lam[order]
    Q = Q[:, order]

    # Precompute for all firms
    V = Psi  # d x n, with columns v_i for one-name portfolios
    # R0_i = sum eigvals_S * v^2 per column
    R0 = (eigvals_S[:, None] * (V ** 2)).sum(axis=0)  # shape (n,)
    # R_i = v^T M_sym v for each column v
    # Using matrix form: diag(V^T M_sym V)
    RV = M_sym @ V  # d x n
    R = (V * RV).sum(axis=0)
    frag = np.divide(R, R0, out=np.full_like(R, np.nan), where=R0 > 0)

    # Diversification: per column v, rho_i ~ lam * (Q^T v)^2
    Proj = Q.T @ V  # d x n
    Power = lam[:, None] * (Proj ** 2)
    denom = Power.sum(axis=0)
    # entropy bits per name
    with np.errstate(divide='ignore', invalid='ignore'):
        rho = np.divide(Power, denom[None, :], where=denom[None, :] > 0)
        mask = rho > 1e-18
        H_bits = -np.where(mask, rho * np.log2(rho), 0.0).sum(axis=0)
    N_eff = np.power(2.0, H_bits)

    return {
        "fragility": frag.astype(float),
        "H_div_bits": H_bits.astype(float),
        "N_eff": N_eff.astype(float),
    }
