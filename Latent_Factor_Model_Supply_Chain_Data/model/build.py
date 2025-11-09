from __future__ import annotations

import os
import time
from typing import Dict, Any

import numpy as np
import pandas as pd

from core.config import AppConfig
from core.utils import timer, dict_hash
from core.ids import build_indices, save_indices
from data.ingest import (
    load_company_products,
    load_tier1_inputs,
    load_tier2_inputs,
)
from data.clean import build_product_name_to_hs, equal_share_R
from model import matrices as mx
from model import layout as mlayout
from model.cache import (
    ensure_dir,
    save_sparse_npz,
    save_json,
    save_npy,
    copy_tree,
)


def run_build(cfg: AppConfig) -> Dict[str, Any]:
    t0 = time.time()
    ensure_dir(cfg.artifacts_dir)

    # Load CSVs
    cp_path = os.path.join(cfg.data_dir, "company_main_products.csv")
    t1_path = os.path.join(cfg.data_dir, "tier_1_input_products_data.csv")
    t2_path = os.path.join(cfg.data_dir, "tier_2_input_products_data.csv")

    with timer("load_csvs"):
        cp = load_company_products(cp_path)
        t1 = load_tier1_inputs(t1_path)
        t2 = load_tier2_inputs(t2_path)

    # Indices
    with timer("indices"):
        name_to_hs = build_product_name_to_hs(cp)
        cp_eq = equal_share_R(cp)
        product_keys = sorted(set(cp_eq["HS Code"].dropna().astype(str).tolist()) | set(name_to_hs.keys()))
        company_index, product_index = build_indices(cp_eq, product_keys, name_to_hs)

    # Matrices
    with timer("build_R"):
        R = mx.build_R(cp_eq, company_index, product_index)
    # Mapping: input product name -> HS from T1
    from core.utils import canonical_hs

    inp_name_to_hs = {}
    for _, r in t1.iterrows():
        name = str(r["Input Product"]).strip()
        hs = canonical_hs(r["HS Code"]) or ""
        if name and hs:
            inp_name_to_hs[name] = hs

    with timer("build_C"):
        C = mx.build_C(
            t1,
            t2,
            product_index,
            scale_rows=cfg.scale_C_rows,
            product_name_to_hs=name_to_hs,
            input_name_to_hs=inp_name_to_hs,
        )
    with timer("build_Pi"):
        Pi = mx.build_Pi(R)
    with timer("build_A"):
        A = mx.build_A(R, C, Pi, prune=cfg.prune_A, topk_per_row=cfg.topK_A_per_row)
    with timer("build_S"):
        S = mx.build_S(R, k_sim=cfg.k_sim, sparsify=cfg.sparsify_S)
    with timer("build_Psi"):
        Psi, eigvals = mx.build_Psi(S, d=cfg.d)
    with timer("layout"):
        coords = mlayout.compute_layout_from_S(S, k=cfg.k_sim)

    # Save artifacts
    build_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    build_meta = {
        "build_id": build_id,
        "n_firms": int(R.shape[0]),
        "p_products": int(R.shape[1]),
        "d": int(Psi.shape[0]),
        "beta": cfg.beta,
        "config_hash": dict_hash(cfg.to_public_dict()),
        "timings_sec": round(time.time() - t0, 3),
    }

    # Warnings: HS codes used as inputs with no producers; firms with single product; T1 sums pre-scale
    warnings: list[str] = []
    # Products used as inputs
    used_input_cols = set(np.unique(C.nonzero()[1]).tolist())
    # Col sums of R
    R_csc = R.tocsc()
    col_sums = np.asarray(R_csc.sum(axis=0)).ravel()
    for k in used_input_cols:
        if col_sums[k] <= 0:
            warnings.append(f"Input HS index {k} used in C but no producers in R")
    # Single-product firms
    r_nnz = np.diff(R.indptr)
    single = int((r_nnz == 1).sum())
    if single:
        warnings.append(f"Firms with a single product in R: {single}")
    # T1 row sums using raw t1 table
    try:
        t1_sums = t1.groupby("Main Product Name")["Percentage Cost"].sum()
        low = (t1_sums < 0.99).sum()
        high = (t1_sums > 1.01).sum()
        if low or high:
            warnings.append(f"T1 row sums before rescale — below 1: {int(low)}, above 1: {int(high)}")
    except Exception:
        pass
    build_meta["warnings"] = warnings

    # Write to history dir
    hist_dir = os.path.join(cfg.artifacts_history_dir, build_id)
    ensure_dir(hist_dir)
    save_sparse_npz(os.path.join(hist_dir, "R.npz"), R)
    save_sparse_npz(os.path.join(hist_dir, "C.npz"), C)
    save_sparse_npz(os.path.join(hist_dir, "Pi.npz"), Pi)
    save_sparse_npz(os.path.join(hist_dir, "A.npz"), A)
    save_sparse_npz(os.path.join(hist_dir, "S.npz"), S)
    save_npy(os.path.join(hist_dir, "Psi.npy"), Psi)
    save_npy(os.path.join(hist_dir, "eigvals.npy"), eigvals)
    save_npy(os.path.join(hist_dir, "layout.npy"), coords)
    save_indices(os.path.join(hist_dir, "company_index.json"), company_index)
    save_indices(os.path.join(hist_dir, "product_index.json"), product_index)
    save_json(os.path.join(hist_dir, "meta.json"), build_meta)

    # Sync 'current' artifacts directory
    copy_tree(hist_dir, cfg.artifacts_dir)

    # Retain only last N builds
    try:
        from glob import glob
        builds = sorted(glob(os.path.join(cfg.artifacts_history_dir, "*")))
        if len(builds) > cfg.keep_last_builds:
            import shutil
            for old in builds[: len(builds) - cfg.keep_last_builds]:
                shutil.rmtree(old, ignore_errors=True)
    except Exception:
        pass

    return build_meta
