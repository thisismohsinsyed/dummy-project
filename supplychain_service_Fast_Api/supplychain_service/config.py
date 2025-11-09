from pathlib import Path


# ──────────────────────────── Supply Chain Data Files ────────────────────────────────
# Use module location as base instead of cwd
_MODULE_DIR = Path(__file__).parent
SUPPLY_CHAIN_DATA_DIR = _MODULE_DIR / "data" / "supply_chain_data"
COMPANY_MAIN_PRODUCTS_FILE = SUPPLY_CHAIN_DATA_DIR / "company_main_products.csv"
TIER_1_INPUT_PRODUCTS_FILE = SUPPLY_CHAIN_DATA_DIR / "tier_1_input_products_data.csv"
TIER_2_INPUT_PRODUCTS_FILE = SUPPLY_CHAIN_DATA_DIR / "tier_2_input_products_data.csv"
TIER_1_LOCATIONS_FILE = SUPPLY_CHAIN_DATA_DIR / "tier_1_locations_data.csv"
TIER_2_LOCATIONS_FILE = SUPPLY_CHAIN_DATA_DIR / "tier_2_locations_data.csv"
