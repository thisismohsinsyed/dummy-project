from __future__ import annotations

from typing import Dict, Tuple
import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import eigsh

from core.utils import canonical_hs


def build_R(company_products: pd.DataFrame, company_index: Dict[str, int], product_index: Dict[str, int]) -> csr_matrix:
    rows = []
    cols = []
    data = []
    for _, row in company_products.iterrows():
        company = str(row["Company"]).strip()
        hs = canonical_hs(row["HS Code"]) or str(row["Product Name"]).strip()
        share = float(row["Share"]) if "Share" in row else 0.0
        if company in company_index and hs in product_index:
            rows.append(company_index[company])
            cols.append(product_index[hs])
            data.append(share)
    n = len({v for v in company_index.values()})
    p = len({v for v in product_index.values()})
    R = csr_matrix((data, (rows, cols)), shape=(n, p), dtype=np.float64)
    # Row-normalize to sum=1
    row_sums = np.asarray(R.sum(axis=1)).ravel()
    row_sums[row_sums == 0] = 1.0
    inv = sp.diags(1.0 / row_sums)
    return inv @ R


def build_C(
    t1_inputs: pd.DataFrame,
    t2_inputs: pd.DataFrame,
    product_index: Dict[str, int],
    scale_rows: bool = True,
    product_name_to_hs: Dict[str, str] | None = None,
    input_name_to_hs: Dict[str, str] | None = None,
) -> csr_matrix:
    # Build C1 (product p -> input k)
    rows, cols, data = [], [], []
    # Map main product name to HS via product_index keys that are HS; if not present, keep name
    for _, r in t1_inputs.iterrows():
        p_name = str(r["Main Product Name"]).strip()
        # Resolve main product HS via mapping if possible
        p_hs = None
        if product_name_to_hs:
            p_hs = product_name_to_hs.get(p_name)
        p_key = p_hs if (p_hs and p_hs in product_index) else (p_name if p_name in product_index else None)

        k_hs = canonical_hs(r["HS Code"])  # input product (HS)
        share = float(r["Percentage Cost"]) if "Percentage Cost" in r else 0.0
        if p_key is None or k_hs is None or (k_hs not in product_index):
            continue
        rows.append(product_index[p_key])
        cols.append(product_index[k_hs])
        data.append(share)
    p_size = len(product_index)
    C1 = csr_matrix((data, (rows, cols)), shape=(p_size, p_size), dtype=np.float64)

    # Build C2 (k -> j) from T2 where main product is actually a T1 input
    rows2, cols2, data2 = [], [], []
    for _, r in t2_inputs.iterrows():
        k_name = str(r["Main Product Name"]).strip()  # this is a T1 input name
        # Resolve k (T1 input) to its HS via mapping derived from T1
        k_hs = None
        if input_name_to_hs:
            k_hs = input_name_to_hs.get(k_name)
        k_key = k_hs if (k_hs and k_hs in product_index) else (k_name if k_name in product_index else None)

        j_hs = canonical_hs(r["HS Code"])  # tier-2 input (HS)
        share = float(r["Percentage Cost"]) if "Percentage Cost" in r else 0.0
        if k_key is None or j_hs is None or j_hs not in product_index:
            continue
        rows2.append(product_index[k_key])
        cols2.append(product_index[j_hs])
        data2.append(share)
    C2 = csr_matrix((data2, (rows2, cols2)), shape=(p_size, p_size), dtype=np.float64)

    # Fold: C_eff = C1 + C1 @ C2
    C_eff = C1 + (C1 @ C2)

    if scale_rows:
        row_sums = np.asarray(C_eff.sum(axis=1)).ravel()
        row_sums[row_sums == 0] = 1.0
        inv = sp.diags(1.0 / row_sums)
        C_eff = inv @ C_eff

    # prune tiny values
    C_eff.data[C_eff.data < 1e-12] = 0.0
    C_eff.eliminate_zeros()
    return C_eff


def build_Pi(R: csr_matrix) -> csr_matrix:
    # Π ∈ R^{p x n} where Π[k,i] = R[i,k] / sum_i R[i,k]
    R_csc = R.tocsc()
    colsums = np.asarray(R_csc.sum(axis=0)).ravel()  # sum over i for each k
    colsums[colsums == 0] = 1.0
    inv = sp.diags(1.0 / colsums)
    Pi = inv @ R_csc.T  # shape p x n
    return Pi.tocsr()


def build_A(R: csr_matrix, C: csr_matrix, Pi: csr_matrix, prune: float = 1e-6, topk_per_row: int | None = None) -> csr_matrix:
    # A = R C Π
    A = (R @ C) @ Pi
    A = A.tocsr()
    if prune is not None and prune > 0:
        A.data[A.data < prune] = 0.0
        A.eliminate_zeros()
    if topk_per_row:
        A = keep_topk_per_row(A, topk_per_row)
    return A


def keep_topk_per_row(A: csr_matrix, k: int) -> csr_matrix:
    A = A.tocsr()
    rows, cols, data = [], [], []
    for i in range(A.shape[0]):
        start, end = A.indptr[i], A.indptr[i + 1]
        idx = np.argsort(A.data[start:end])[::-1][:k]
        for j in idx:
            rows.append(i)
            cols.append(A.indices[start:end][j])
            data.append(A.data[start:end][j])
    return csr_matrix((data, (rows, cols)), shape=A.shape)


def build_S(R: csr_matrix, k_sim: int | None = 50, sparsify: bool = True) -> csr_matrix:
    # Cosine similarity on rows
    row_norms = np.sqrt(np.asarray(R.multiply(R).sum(axis=1)).ravel())
    row_norms[row_norms == 0] = 1.0
    Dinv = sp.diags(1.0 / row_norms)
    Rn = Dinv @ R
    S = (Rn @ Rn.T).tocsr()
    if sparsify and k_sim:
        S = keep_topk_per_row(S, k_sim)
        # symmetrize by max
        S = S.maximum(S.T)
    return S


def build_Psi(S: csr_matrix, d: int = 20) -> tuple[np.ndarray, np.ndarray]:
    # Compute top-d eigenpairs of S (symmetric)
    n = S.shape[0]
    # eigsh requires 1 <= k < n
    if n <= 1:
        vals = np.array([1.0])
        vecs = np.ones((n, 1)) if n == 1 else np.zeros((0, 1))
        Psi = (np.sqrt(vals)[None, :1] * vecs.T)
        return Psi, vals[:1]

    k = min(max(1, d), n - 1)
    try:
        vals, vecs = eigsh(S, k=k, which="LM")
        # eigsh returns in ascending order sometimes; sort descending
        idx = np.argsort(vals)[::-1]
        vals = np.clip(vals[idx], 0.0, None)
        vecs = vecs[:, idx]
    except Exception:
        # Fall back to dense
        Sd = S.toarray()
        vals, vecs = np.linalg.eigh(Sd)
        idx = np.argsort(vals)[::-1][:k]
        vals = np.clip(vals[idx], 0.0, None)
        vecs = vecs[:, idx]

    Psi = (np.sqrt(vals)[:, None] * vecs.T)  # d x n
    return Psi, vals
