# Service Client Specifications

All clients subclass `BaseService`, which manages:
- Async HTTPX client (shared connection pool, timeout from settings)
- Automatic header injection (trace IDs, auth tokens)
- Unified error translation raising `GatewayServiceError`
- Circuit-breaker friendly hooks (retry/backoff wrappers if needed later)

## Common Behaviors
- `BaseService.request(method, path, **kwargs)` utility centralizes HTTP verbs.
- On `httpx.HTTPStatusError`, wrap into `GatewayServiceError` with `status_code`, `service_name`, `detail`.
- On `httpx.RequestError`, raise `ServiceUnavailableError` (mapped to 503/504).
- `health_check()` issues GET `<base_url>/health` (or service-specific path override) returning boolean plus optional payload.
- Clients expose `close()` for graceful shutdown (called in FastAPI lifespan shutdown).

## ShortLongTermService
- **Base URL**: `settings.SERVICE_1_URL`
- **Health Path**: `/health`
- **Headers**: none beyond defaults

| Method | HTTP Call | Parameters | Response | Notes |
|--------|-----------|------------|----------|-------|
| `list_scenarios()` | GET `/long_term/scenarios` | None | `List[ScenarioInfo]` | Cached on gateway side for 5 min via in-memory cache |
| `get_scenario(mean, spread)` | GET `/long_term/paths` | Query params (`mean`, `spread`) | `ScenarioDataResponse` | Validate floats before call |
| `get_short_term_levels()` | GET `/short_term/levels` | None | `List[ShortTermLevel]` | Handle 500 when generator absent |
| `get_short_term_baseline()` | GET `/short_term/baseline` | None | `List[ShortTermBaselineRow]` | |
| `get_short_term_demo(level, n_paths, random_state)` | GET `/short_term/demo_summary` | Query params | `ShortTermDemoResponse` | 404 -> passthrough |

## LatentFactorService
- **Base URL**: `settings.SERVICE_2_URL`
- **Health Path**: `/v1/health`
- **Headers**:
  - `Authorization: Bearer <settings.LATENT_ADMIN_TOKEN>` for admin-only calls (`config` PUT, `build`, `ingest`).
- **Retry Policy**: enable limited retries (3 attempts, exponential backoff starting 200ms) due to long-running matrix operations.

| Method | HTTP Call | Parameters | Response | Notes |
|--------|-----------|------------|----------|-------|
| `get_health()` | GET `/v1/health` | None | `LatentHealth` | |
| `get_config()` | GET `/v1/config` | None | `LatentConfig` | |
| `update_config(payload)` | PUT `/v1/config` | JSON body | `LatentConfig` | Requires admin token |
| `trigger_build(payload)` | POST `/v1/build` | JSON body (optional) | `LatentBuildResponse` | Expect long latency; set timeout override (120s) |
| `get_build_status()` | GET `/v1/build/status` | None | `LatentBuildStatus` | |
| `update_ingest(payload)` | POST `/v1/ingest` | JSON body | `LatentIngestResponse` | |
| `list_companies(query, limit)` | GET `/v1/companies` | Query params | `CompanyIndexList` | |
| `get_company(company_id)` | GET `/v1/companies/{id}` | Path | `CompanyDetail` | |
| `matrix_sizes()` | GET `/v1/matrix/sizes` | None | `MatrixSizeResponse` | |
| `top_suppliers(company_id, top)` | GET `/v1/matrix/A/row/{id}` | Query | `MatrixEntries` | |
| `top_users(company_id, top)` | GET `/v1/matrix/A/col/{id}` | Query | `MatrixEntries` | |
| `top_similar(company_id, top)` | GET `/v1/matrix/S/row/{id}` | Query | `MatrixEntries` | |
| `psi_vector(company_id)` | GET `/v1/matrix/Psi/col/{id}` | None | `PsiVectorResponse` | |
| `portfolio_metrics(payload)` | POST `/v1/portfolio/metrics` | JSON | `PortfolioMetricsResponse` | Validate request weights before call |
| `rankings(by, limit)` | GET `/v1/rankings/companies` | Query | `CompanyRankingList` | |
| `batch_metrics(company_ids)` | POST `/v1/companies/batch-metrics` | JSON | `CompanyMetricsList` | |
| `vis_scatter(y)` | GET `/v1/vis/as-scatter` | Query | `ScatterPoints` | |
| `vis_layout()` | GET `/v1/vis/s-layout` | None | `LayoutGraph` | |
| `geo_tier1(company)` | GET `/v1/geo/tier1` | Query | `GeoLocations` | |
| `geo_tier2(input_product)` | GET `/v1/geo/tier2` | Query | `GeoLocations` | |
| `product_details(hs)` | GET `/v1/products/{hs}` | Path | `ProductDetail` | |

## SupplyChainService
- **Base URL**: `settings.SERVICE_3_URL`
- **Health Path**: `/supply-chain/health`
- **Headers**:
  - `X-API-Key` from `settings.SUPPLY_CHAIN_API_KEY` (gateway-managed replacement for missing `login_required`).
- **Special Handling**: multipart upload + JSON support for scenario trace.

| Method | HTTP Call | Parameters | Response | Notes |
|--------|-----------|------------|----------|-------|
| `get_health()` | GET `/supply-chain/health` | None | `ServiceHealth` | |
| `list_functions()` | GET `/supply-chain/functions` | None | `LLMFunctionList` | Cache 15 min |
| `stock_history(query)` | GET `/supply-chain/stock-history` | Query (`ticker`, `period`, `interval`) | `StockHistoryResponse` | Input validation for allowed enums before forwarding |
| `company_products(ticker)` | GET `/supply-chain/products` | Query | `ProductsResponse` | |
| `trace_supply_chain(query)` | GET `/supply-chain/trace` | Query (`product`, `depth`) | `TraceResponse` | Translate 404 string errors to HTTPException |
| `scenario_trace(payload)` | POST `/supply-chain/scenario-trace` | JSON or multipart | `ScenarioTraceResponse` | Support streaming upload & cleanup of temp files |

## Error Handling Strategy
- Map downstream 4xx to `GatewayHTTPException` with same code and message.
- Map downstream 5xx to `GatewayServiceError` (502) unless timeout (504) or explicitly flagged `SERVICE_UNAVAILABLE`.
- On missing dependency (e.g., `login_required`), service client raises `GatewayConfigurationError` surfaced as 500 until resolved.

## Telemetry Hooks
- Record per-call metrics (`service_name`, `endpoint`, `status_code`, `latency_ms`) via logging middleware context.
- Attach request IDs to outgoing headers (`X-Request-ID`).

## Shutdown Semantics
- Gateway lifespan shutdown awaits `short_long_term.close()`, `latent_factor.close()`, `supply_chain.close()` to release connections.
