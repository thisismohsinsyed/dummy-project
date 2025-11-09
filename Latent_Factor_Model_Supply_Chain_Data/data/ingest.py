from __future__ import annotations

import os
import pandas as pd
from typing import Tuple

from core.utils import canonical_hs
from data.contracts import (
    COMPANY_PRODUCTS_COLS,
    T1_INPUTS_REQUIRED,
    T1_INPUTS_OPTIONAL,
    T2_INPUTS_REQUIRED,
    T2_INPUTS_OPTIONAL,
    LOC_T1_COLS,
    LOC_T2_COLS,
)


def _read_csv(path: str, expected_cols: list[str], optional_cols: list[str] | None = None) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    # normalize whitespace
    df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)
    missing = [c for c in expected_cols if c not in df.columns]
    if missing:
        raise ValueError(f"CSV {os.path.basename(path)} missing columns: {missing}")
    # Add optional columns if absent
    optional_cols = optional_cols or []
    for c in optional_cols:
        if c not in df.columns:
            df[c] = ""
    return df


def load_company_products(path: str) -> pd.DataFrame:
    df = _read_csv(path, COMPANY_PRODUCTS_COLS)
    # Canonicalize HS
    df["HS Code"] = df["HS Code"].map(canonical_hs)
    df = df[df["HS Code"].notna()]
    return df


def load_tier1_inputs(path: str) -> pd.DataFrame:
    df = _read_csv(path, T1_INPUTS_REQUIRED, optional_cols=T1_INPUTS_OPTIONAL)
    df["HS Code"] = df["HS Code"].map(canonical_hs)
    # Convert percentage cost to 0..1 float
    def to_share(x):
        try:
            return float(str(x).replace("%", "").strip()) / 100.0
        except Exception:
            return 0.0

    df["Percentage Cost"] = df["Percentage Cost"].map(to_share)
    return df


def load_tier2_inputs(path: str) -> pd.DataFrame:
    df = _read_csv(path, T2_INPUTS_REQUIRED, optional_cols=T2_INPUTS_OPTIONAL)
    df["HS Code"] = df["HS Code"].map(canonical_hs)
    def to_share(x):
        try:
            return float(str(x).replace("%", "").strip()) / 100.0
        except Exception:
            return 0.0
    df["Percentage Cost"] = df["Percentage Cost"].map(to_share)
    return df


def load_locations_t1(path: str) -> pd.DataFrame:
    # More forgiving loader that accepts 'Company Name' instead of 'Company'
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)
    if "Company" not in df.columns and "Company Name" in df.columns:
        df = df.rename(columns={"Company Name": "Company"})
    # Ensure required columns exist
    for c in LOC_T1_COLS:
        if c not in df.columns:
            df[c] = ""
    return df[LOC_T1_COLS]


def load_locations_t2(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)
    if "Input Product" not in df.columns and "Product Name" in df.columns:
        df = df.rename(columns={"Product Name": "Input Product"})
    for c in LOC_T2_COLS:
        if c not in df.columns:
            df[c] = ""
    return df[LOC_T2_COLS]
