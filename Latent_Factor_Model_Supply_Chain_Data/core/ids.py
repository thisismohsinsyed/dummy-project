from __future__ import annotations

import json
import os
from typing import Dict, Tuple


def build_indices(company_rows, product_hs_list, product_name_to_hs: Dict[str, str] | None = None) -> Tuple[Dict[str, int], Dict[str, int]]:
    company_index: Dict[str, int] = {}
    product_index: Dict[str, int] = {}

    # Company index by name (and optionally ticker alias)
    for name in company_rows["Company"].astype(str).tolist():
        if name not in company_index:
            company_index[name] = len(company_index)

    # Also index by ticker where present
    if "Ticker" in company_rows.columns:
        for _, row in company_rows.iterrows():
            ticker = str(row.get("Ticker", "")).strip()
            name = str(row.get("Company", "")).strip()
            if ticker and ticker not in company_index:
                company_index[ticker] = company_index.get(name, len(company_index))

    # Product index by HS and (optionally) product name
    for hs in product_hs_list:
        if hs and hs not in product_index:
            product_index[hs] = len(product_index)

    if product_name_to_hs:
        for name, hs in product_name_to_hs.items():
            key = hs or name
            if key not in product_index:
                product_index[key] = len(product_index)

    return company_index, product_index


def save_indices(path: str, name_to_id: Dict[str, int]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(name_to_id, f, ensure_ascii=False, indent=2)


def load_indices(path: str) -> Dict[str, int]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

