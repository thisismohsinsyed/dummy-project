# Supply-Chain Structural Risk API (FastAPI)

FastAPI service implementing the PRD for the latent factor model on supply-chain data.

## Quickstart

- Python 3.11+
- Install dependencies: `pip install -r requirements.txt`
- Run dev server: `uvicorn app.main:app --reload`
- Build artifacts (admin): `POST /v1/build` (add `Authorization: Bearer $API_TOKEN` if configured)
- Explore: `GET /v1/health`, `GET /v1/matrix/sizes`, `POST /v1/portfolio/metrics`

## Data Layout

Place CSVs under `supply_chain_data/` (default) or set `data_dir` via `PUT /v1/config` or env var during tests.

Required files:
- `company_main_products.csv`
- `tier_1_input_products_data.csv`
- `tier_2_input_products_data.csv`
- `tier_1_locations_data.csv` (column `Company` or `Company Name`)
- `tier_2_locations_data.csv` (column `Input Product` or `Product Name`)

## Endpoints (v1)

- Admin: `/build`, `/build/status`, `/config` (GET/PUT), `/ingest` (set dirs)
- Entities: `/companies`, `/companies/{id}`, `/products/{hs}`
- Matrices: `/matrix/sizes`, `/matrix/A/row/{id}`, `/matrix/A/col/{id}`, `/matrix/S/row/{id}`, `/matrix/Psi/col/{id}`
- Portfolio: `/portfolio/metrics`, `/rankings/companies`, `/companies/batch-metrics`
- Visualization: `/vis/as-scatter` (y=psi1|Sww), `/vis/s-layout`
- Geo: `/geo/tier1`, `/geo/tier2`

## Build Artifacts

Written to `artifacts/` (current build) and archived under `artifacts_history/{build_id}/` with retention (default last 5 builds):

- R/C/Pi/A/S matrices (`.npz`), `Psi.npy`, `eigvals.npy`, `layout.npy`
- `company_index.json`, `product_index.json`, `meta.json` (includes warnings)

## Docker

Build: `docker build -t scrisk .`
Run: `docker run -p 8000:8000 -e API_TOKEN= -v $(pwd):/app scrisk`

## Testing

- Run all: `pytest -q`
- Tests build artifacts then exercise all endpoints.

