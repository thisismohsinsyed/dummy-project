# Unified Supply Chain API Gateway

## Overview
This FastAPI application exposes a single entry point that orchestrates three existing services:

1. `Fast_Api_Short_Term_Long_Term_Model_Project` (financial simulations)
2. `Latent_Factor_Model_Supply_Chain_Data` (structural risk analytics)
3. `supplychain_service_Fast_Api` (supply chain tracing and LLM helpers)

Requests are validated, logged, and served by invoking the original project modules directly—no separate microservices need to run. All CSV/NPZ data that ships with the three source projects is consumed in-place.

## Getting Started

### 1. Install Dependencies
```bash
cd merged_fastapi_gateway
pip install -r requirements.txt
```

### 2. Configure Environment
Copy the example environment configuration and edit as needed:
```bash
cp .env.example .env
```
Only logging/rate-limit options are read in the merged build; `SERVICE_*` settings are ignored.

### 3. Start the Gateway
```bash
uvicorn merged_fastapi_gateway.main:app --reload
```

OpenAPI docs available at `http://localhost:8000/docs`.

## Health & Monitoring
- `GET /health` — gateway heartbeat
- `GET /health/detailed` — per-service status summary
- `GET /ready` — readiness (returns HTTP 503 when a service is unreachable)

Structured logs include request ID and latency. Rate limiting can be toggled via `.env` to protect downstream services.

## Project Structure
```
merged_fastapi_gateway/
├── main.py                 # unified FastAPI application
├── config.py               # gateway settings (rate-limit, logging)
├── routers/                # wrappers + imported routers from each project
├── middleware/             # logging, request-id, rate limit, error handling
├── models/                 # Pydantic schemas exposed by the gateway
├── utils/                  # shared helpers/exceptions
└── tests/                  # gateway-level tests
```

## Testing
```
cd merged_fastapi_gateway
pytest tests -q

# Optional: run the legacy suites if their datasets/artifacts are present
cd ../Fast_Api_Short_Term_Long_Term_Model_Project
set PYTHONPATH=.&& pytest -q

cd ../Latent_Factor_Model_Supply_Chain_Data
pytest -q

cd ../supplychain_service_Fast_Api/supplychain_service
pytest -q
```

## Manual Smoke Tests
- Gateway health: `curl http://localhost:8000/health`
- Aggregated health: `curl http://localhost:8000/health/detailed`
- Long-term scenarios: `curl "http://localhost:8000/api/v1/models/scenarios"`
- Latent factor companies: `curl "http://localhost:8000/api/v1/latent/v1/companies?limit=5"`
- Supply-chain products: `curl "http://localhost:8000/api/v1/supply-chain/products?ticker=TSLA"`

See the architecture and analysis reports in the repository root for detailed design rationale.
