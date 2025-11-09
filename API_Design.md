# Unified API Design

## Versioning & Base URLs
- Gateway base path: `/api/v1`
- OpenAPI docs at `/docs`, ReDoc at `/redoc`
- Health endpoints outside version prefix: `/health`, `/health/detailed`, `/ready`

## Error Contract
- Success responses mirror downstream payloads when possible.
- Errors use unified envelope:
  ```json
  {
    "error": {
      "code": "SERVICE_UNAVAILABLE",
      "message": "Latent factor service timed out",
      "details": {...},
      "path": "/api/v1/latent/matrix/sizes",
      "timestamp": "ISO-8601"
    }
  }
  ```
- Standard codes: 400 (validation), 401 (auth), 404 (not found), 422 (schema validation), 502 (bad gateway), 503 (service unavailable), 504 (timeout).

## Routers & Endpoints

### 1. Models Router (`/api/v1/models`)
| Method | Path | Gateway Handler | Downstream Target | Request Schema | Response Schema | Notes |
|--------|------|-----------------|-------------------|----------------|-----------------|-------|
| GET | `/scenarios` | `list_scenarios` | `GET /long_term/scenarios` | None | `ScenarioInfo[]` | Returns cached scenario metadata |
| GET | `/scenario-data` | `get_scenario_data` | `GET /long_term/paths` | `ScenarioQuery` (mean, spread) | `ScenarioDataResponse` | Validates query params before proxy |
| GET | `/short-term/levels` | `list_short_term_levels` | `GET /short_term/levels` | None | `ShortTermLevel[]` | Requires optional generator package |
| GET | `/short-term/baseline` | `get_short_term_baseline` | `GET /short_term/baseline` | None | `ShortTermBaselineRow[]` | CSV-driven response |
| GET | `/short-term/demo` | `get_short_term_demo` | `GET /short_term/demo_summary` | `ShortTermDemoQuery` | `ShortTermDemoResponse` | Handles optional query params / error translation |
| GET | `/health` | `models_health` | `GET /health` | None | `ServiceHealth` | Used in aggregated health check |

### 2. Latent Factor Router (`/api/v1/latent`)
| Method | Path | Gateway Handler | Downstream Target | Request Schema | Response Schema | Notes |
|--------|------|-----------------|-------------------|----------------|-----------------|-------|
| GET | `/health` | `latent_health` | `GET /v1/health` | None | `LatentHealth` | Exposes build metadata |
| GET | `/config` | `get_config` | `GET /v1/config` | None | `LatentConfig` | Public config snapshot |
| PUT | `/config` | `update_config` | `PUT /v1/config` | `LatentConfigUpdate` | `LatentConfig` | Adds bearer token from settings |
| POST | `/build` | `trigger_build` | `POST /v1/build` | `LatentBuildRequest` | `LatentBuildResponse` | Protected by admin token |
| GET | `/build/status` | `build_status` | `GET /v1/build/status` | None | `LatentBuildStatus` | |
| POST | `/ingest` | `update_ingest` | `POST /v1/ingest` | `LatentIngestRequest` | `LatentIngestResponse` | Optional payload |
| GET | `/companies` | `search_companies` | `GET /v1/companies` | Query params (`query`, `limit`) | `CompanyIndexList` | |
| GET | `/companies/{company_id}` | `get_company` | `GET /v1/companies/{company_id}` | Path param | `CompanyDetail` | |
| GET | `/matrix/sizes` | `matrix_sizes` | `GET /v1/matrix/sizes` | None | `MatrixSizeResponse` | |
| GET | `/matrix/A/row/{company_id}` | `matrix_top_suppliers` | `GET /v1/matrix/A/row/{company_id}` | Query `top` | `MatrixEntries` | |
| GET | `/matrix/A/col/{company_id}` | `matrix_top_users` | `GET /v1/matrix/A/col/{company_id}` | Query `top` | `MatrixEntries` | |
| GET | `/matrix/S/row/{company_id}` | `matrix_top_similar` | `GET /v1/matrix/S/row/{company_id}` | Query `top` | `MatrixEntries` | |
| GET | `/matrix/Psi/col/{company_id}` | `psi_vector` | `GET /v1/matrix/Psi/col/{company_id}` | None | `PsiVectorResponse` | |
| POST | `/portfolio/metrics` | `portfolio_metrics` | `POST /v1/portfolio/metrics` | `PortfolioMetricsRequest` | `PortfolioMetricsResponse` | Validates weight list |
| GET | `/rankings/companies` | `rankings_companies` | `GET /v1/rankings/companies` | Query `by`, `limit` | `CompanyRankingList` | |
| POST | `/companies/batch-metrics` | `companies_batch_metrics` | `POST /v1/companies/batch-metrics` | `CompanyBatchRequest` | `CompanyMetricsList` | |
| GET | `/vis/as-scatter` | `vis_scatter` | `GET /v1/vis/as-scatter` | Query `y` | `ScatterPoints` | |
| GET | `/vis/s-layout` | `vis_layout` | `GET /v1/vis/s-layout` | None | `LayoutGraph` | |
| GET | `/geo/tier1` | `geo_tier1` | `GET /v1/geo/tier1` | Query `company` | `GeoLocations` | |
| GET | `/geo/tier2` | `geo_tier2` | `GET /v1/geo/tier2` | Query `input_product` | `GeoLocations` | |
| GET | `/products/{hs}` | `product_details` | `GET /v1/products/{hs}` | Path param | `ProductDetail` | |

### 3. Supply Chain Router (`/api/v1/supply-chain`)
| Method | Path | Gateway Handler | Downstream Target | Request Schema | Response Schema | Notes |
|--------|------|-----------------|-------------------|----------------|-----------------|-------|
| GET | `/health` | `supply_chain_health` | `GET /supply-chain/health` | None | `ServiceHealth` | |
| GET | `/functions` | `list_functions` | `GET /supply-chain/functions` | None | `LLMFunctionList` | |
| GET | `/stock-history` | `stock_history` | `GET /supply-chain/stock-history` | `StockHistoryQuery` | `StockHistoryResponse` | Query validated before proxy |
| GET | `/products` | `company_products` | `GET /supply-chain/products` | Query `ticker` | `ProductsResponse` | |
| GET | `/trace` | `trace_supply_chain` | `GET /supply-chain/trace` | `TraceQuery` | `TraceResponse` | Handles 404 translation |
| POST | `/scenario-trace` | `scenario_trace` | `POST /supply-chain/scenario-trace` | `ScenarioTraceRequest` (multipart or JSON) | `ScenarioTraceResponse` | Injects auth token, manages temp files |

### 4. Operational Endpoints
| Method | Path | Purpose | Payload |
|--------|------|---------|---------|
| GET | `/health` | Gateway heartbeat | None |
| GET | `/health/detailed` | Aggregated downstream health report | Collates models/latent/supply-chain |
| GET | `/ready` | Readiness (ensures downstream health + HTTP client usable) | None |
| GET | `/` | Landing metadata (name, version, docs links) | None |

## Rate Limiting & Authentication
- Gateway enforces optional API-key header (`X-API-Key`) to reach the supply-chain scenario endpoint; mapping to downstream auth once replacement dependency is available.
- Admin endpoints in latent service (`/config`, `/build`, `/ingest`) forward bearer token from gateway settings.
- Rate limiting middleware configured as token bucket per IP (default 120 req/min) – configurable via environment variables in `config.py`.

## Response Normalization
- Gateway wraps downstream payloads untouched when 2xx.
- Non-2xx responses are intercepted and converted into standard error envelope retaining downstream status and message details.

## Pagination & Filtering
- Company listing (`/latent/companies`) retains `query` + `limit` semantics from source service.
- Additional cross-service pagination not introduced at this stage to avoid breaking existing consumers; revisit post-integration.
