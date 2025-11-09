from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


# Column contracts (names in CSVs)
COMPANY_PRODUCTS_COLS = [
    "Ticker",
    "Company",
    "HS Code",
    "Product Name",
    "Industry",
    "NAICS Code",
]

T1_INPUTS_REQUIRED = [
    "Main Product Name",
    "HS Code",  # HS code of input product (k)
    "Input Product",
    "Percentage Cost",
]
T1_INPUTS_OPTIONAL = ["Input Industry", "NAICS Code"]

T2_INPUTS_REQUIRED = [
    "Main Product Name",  # in T2, this is actually a T1 input product
    "HS Code",            # HS code for tier-2 input
    "Input Product",
    "Percentage Cost",
]
T2_INPUTS_OPTIONAL = ["Input Industry", "NAICS Code"]

LOC_T1_COLS = [
    "Company",
    "Product Name",
    "Location",
    "Latitude",
    "Longitude",
]

LOC_T2_COLS = [
    "Input Product",
    "Location",
    "Latitude",
    "Longitude",
]


@dataclass
class BuildPaths:
    company_products: str
    t1_inputs: str
    t2_inputs: str
    t1_locations: Optional[str] = None
    t2_locations: Optional[str] = None
