from __future__ import annotations

from typing import Dict, Tuple
import pandas as pd

from core.utils import canonical_hs


def build_product_name_to_hs(company_products: pd.DataFrame) -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    for _, row in company_products.iterrows():
        name = str(row["Product Name"]).strip()
        hs = canonical_hs(row["HS Code"])
        if name and hs:
            mapping[name] = hs
    return mapping


def equal_share_R(company_products: pd.DataFrame) -> pd.DataFrame:
    # Compute equal shares per company across its products
    counts = (
        company_products.groupby("Company")["HS Code"].nunique().rename("n_products").reset_index()
    )
    df = company_products.merge(counts, on="Company", how="left")
    df["Share"] = 1.0 / df["n_products"].clip(lower=1)
    return df[["Company", "Ticker", "HS Code", "Product Name", "Share"]]


def normalize_row_sums(values: pd.Series) -> pd.Series:
    s = float(values.sum())
    if s <= 0:
        return values
    return values / s

