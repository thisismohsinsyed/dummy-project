# Data Models Design

Gateway models wrap inbound validation and ensure consistent OpenAPI documentation. Downstream payloads are largely proxied, but critical fields are typed to catch regressions.

## Base Types
- `ServiceHealth`: `{ status: Literal["healthy", "degraded", "unhealthy"], version: str | None, details: dict[str, Any] | None }`
- `ErrorEnvelope`: error section used in all failures.

## Models Router
- **Requests**
  - `ScenarioQuery`: `mean: float` (0 ≤ mean ≤ 0.20), `spread: float` (0.5 ≤ spread ≤ 5.0)
  - `ShortTermDemoQuery`: `level: int` (1..7), `n_paths: int` (10..200), `random_state: int | None`
- **Responses** (mirrors upstream models)
  - `ScenarioInfo`: fields from API 1 (`target_mean`, `target_spread`, `description`, `semantic_category`, `total_paths`)
  - `ScenarioDataResponse`: `scenario_info: ScenarioInfo`, `summary_statistics: SummaryStatistics`, `envelope_chart_data: EnvelopeChartData`, `path_details_table: list[PathDetail]`
  - `ShortTermLevel`: replicate upstream structure (param set metadata)
  - `ShortTermBaselineRow`: same as upstream
  - `ShortTermDemoResponse`: typed for `param_set`, `stats: list[dict[str, Any]]`, `monthly_table: list[dict[str, Any]]`

## Latent Router
- **Requests**
  - `LatentConfigUpdate`: partial dict with optional numeric fields (beta, d, k_sim, prune thresholds, directories)
  - `LatentBuildRequest`: optional overrides (e.g., `force_recompute: bool`)
  - `LatentIngestRequest`: optional `data_dir`, `artifacts_dir`
  - `PortfolioMetricsRequest`: `weights: list[WeightItem]`, `normalize: bool`
  - `WeightItem`: `company_id: int | None`, `ticker: str | None`, `weight: float`
  - `CompanyBatchRequest`: `company_ids: list[int]`
- **Responses**
  - `LatentConfig`: align with `AppConfig.to_public_dict()` (beta, d, k_sim, etc.)
  - `LatentHealth`: `status: str`, `build_id: str | None`, `n_firms: int | None`, `p_products: int | None`, `d: int | None`, `beta: float | None`
  - `LatentBuildStatus`: free-form metadata dictionary (use `dict[str, Any]`)
  - `CompanyIndexList`: `items: list[CompanySummary]`, `total: int`
  - `CompanySummary`: `company_id: int`, `name: str`
  - `CompanyDetail`: `company_id: int`, `names: list[str]`
  - `MatrixEntries`: `company_id: int`, `entries: list[MatrixEntry]`
  - `MatrixEntry`: `related_id: int`, `weight: float`, dynamic key (`supplier_id`/`user_id`/`similarity`), represent as union typed dataclass.
  - `PsiVectorResponse`: `company_id: int`, `psi: list[float]`
  - `PortfolioMetricsResponse`: structure from upstream (expected keys `fragility`, `H_div_bits`, etc.) typed as `dict[str, float]`
  - `CompanyRankingList`: `by: str`, `items: list[CompanyRanking]`
  - `CompanyRanking`: `company_id: int`, `fragility: float`, `H_div_bits: float`, `N_eff: float`
  - `CompanyMetricsList`: `items: list[CompanyMetric]`
  - `CompanyMetric`: same as ranking but per input
  - `ScatterPoints`: `points: list[ScatterPoint]`
  - `ScatterPoint`: metrics fields (`company_id`, `x_adj_intensity`, `y_similarity`, `fragility`, `N_eff`)
  - `LayoutGraph`: `nodes: list[GraphNode]`, `edges: list[GraphEdge]`
  - `GraphNode`: `id: int`, `x: float`, `y: float`
  - `GraphEdge`: `source: int`, `target: int`, `weight: float`
  - `GeoLocations`: `locations: list[GeoLocation]`
  - `GeoLocation`: typed columns per CSV (strings + lat/long float)
  - `ProductDetail`: `product_hs: str`, `product_label: str`, `producers: list[Producer]`, `users: list[User]`
  - `Producer/User`: `company_id: int`, `name: str`, `share | weight: float`

## Supply Chain Router
- **Requests**
  - `StockHistoryQuery`: `ticker: constr(strip_whitespace=True)`, `period: Enum([...])`, `interval: Enum([...])`
  - `TraceQuery`: `product: str`, `depth: conint(ge=1, le=5)`
  - `ScenarioTraceRequest`: supports two inputs
    - JSON body: `query: str`, `depth: conint(ge=1, le=5)`, `portfolio_path: HttpUrl | None`
    - Multipart: `query: str`, `depth: conint(ge=1, le=5)`, `portfolio: UploadFile`
- **Responses**
  - `StockHistoryResponse`: as defined upstream (reuse `schema.StockHistoryResponse`)
  - `ProductsResponse`: same as upstream
  - `TraceResponse`: same as upstream (`product`, `trace_depth`, `results`, `tier_1_locations`, etc.)
  - `ScenarioTraceResponse`: maintain upstream JSON structure (narrative summary, causal chains) typed as `Dict[str, Any]` with top-level metadata fields.

## Error Models
- `GatewayError`: `error: ErrorDetail`
- `ErrorDetail`: `code: str`, `message: str`, `details: dict[str, Any] | None`, `path: str`, `timestamp: datetime`

## Validation Rules
- All floats validated with `StrictFloat` where appropriate to avoid silent coercion.
- Query enums for stock history ensure only supported ranges (matching yfinance support).
- Company IDs validated as non-negative ints.
- HS codes validated using regex `^[0-9]{2,10}$` before forwarding (prevent invalid fetches).

## Serialization Considerations
- Use `model_config = ConfigDict(extra="allow")` on response models that pass through data to maintain compatibility with evolving downstream payloads.
- For large arrays (e.g., psi vectors) rely on standard JSON list, but consider streaming/compression in future iterations.
