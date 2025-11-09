from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, RootModel


class ServiceHealth(BaseModel):
    status: str
    version: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class ScenarioInfo(BaseModel):
    target_mean: float
    target_spread: float
    description: str
    semantic_category: str
    total_paths: int


class SummaryStatistics(BaseModel):
    average_annual_return: float
    average_max_drawdown: float
    min_annual_return: float
    max_annual_return: float
    average_lost_decades: float
    total_paths_in_scenario: int
    return_category: str
    risk_category: str
    spread_range: str


class EnvelopeChartData(BaseModel):
    years: List[int]
    p05_path: List[float]
    p50_path: List[float]
    p95_path: List[float]


class PathDetail(BaseModel):
    path_id: int
    actual_annual_return: float
    max_drop: float
    lost_decades: int
    return_category: str
    drawdown_category: str


class ScenarioDataResponse(BaseModel):
    scenario_info: ScenarioInfo
    summary_statistics: SummaryStatistics
    envelope_chart_data: EnvelopeChartData
    path_details_table: List[PathDetail]
    model_config = ConfigDict(extra="allow")


class ShortTermLevel(BaseModel):
    param_set_id: str
    category: str
    level_rank: int
    drawdown: float
    t_down: int
    t_up: int
    envelope_asym: float
    annual_vol: float
    df_returns: int
    tanh_scale: float
    max_daily_return: float
    min_crisis_len: int


class ShortTermBaselineRow(BaseModel):
    month: int
    mean_normal: float
    p10_normal: float
    p90_normal: float
    mean_fragile: float
    p10_fragile: float
    p90_fragile: float


class ShortTermDemoResponse(BaseModel):
    param_set: Dict[str, Any]
    stats: List[Dict[str, Any]]
    monthly_table: List[Dict[str, Any]]


class LatentConfig(BaseModel):
    beta: float
    d: int
    k_sim: int
    prune_A: float
    sparsify_S: bool
    scale_C_rows: bool
    topK_A_per_row: int
    data_dir: str
    artifacts_dir: str
    artifacts_history_dir: str
    keep_last_builds: int
    model_config = ConfigDict(extra="allow")


class LatentHealth(BaseModel):
    status: str
    build_id: Optional[str] = None
    n_firms: Optional[int] = None
    p_products: Optional[int] = None
    d: Optional[int] = None
    beta: Optional[float] = None


class CompanySummary(BaseModel):
    company_id: int
    name: str


class CompanyIndexList(BaseModel):
    items: List[CompanySummary]
    total: int


class CompanyDetail(BaseModel):
    company_id: int
    names: List[str]


class MatrixEntry(BaseModel):
    company_id: int = Field(..., description="Related company id")
    weight: float | None = None
    similarity: float | None = None
    supplier_id: Optional[int] = None
    user_id: Optional[int] = None
    name: Optional[str] = None
    model_config = ConfigDict(extra="allow")


class MatrixEntries(BaseModel):
    company_id: int
    suppliers: Optional[List[MatrixEntry]] = None
    users: Optional[List[MatrixEntry]] = None
    similar: Optional[List[MatrixEntry]] = None
    model_config = ConfigDict(extra="allow")


class PsiVectorResponse(BaseModel):
    company_id: int
    psi: List[float]


class CompanyRanking(BaseModel):
    company_id: int
    fragility: Optional[float] = None
    H_div_bits: Optional[float] = None
    N_eff: Optional[float] = None


class CompanyRankingList(BaseModel):
    by: str
    items: List[CompanyRanking]


class CompanyMetricsList(BaseModel):
    items: List[CompanyRanking]


class ScatterPoint(BaseModel):
    company_id: int
    x_adj_intensity: float
    y_similarity: float
    fragility: float
    N_eff: float


class ScatterPoints(BaseModel):
    points: List[ScatterPoint]


class GraphNode(BaseModel):
    id: int
    x: float
    y: float


class GraphEdge(BaseModel):
    source: int
    target: int
    weight: float


class LayoutGraph(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]


class GeoLocation(BaseModel):
    model_config = ConfigDict(extra="allow")
    Company: Optional[str] = None
    Product_Name: Optional[str] = None
    Location: Optional[str] = None
    Latitude: Optional[float] = None
    Longitude: Optional[float] = None


class GeoLocations(BaseModel):
    locations: List[Dict[str, Any]]


class Producer(BaseModel):
    company_id: int
    share: Optional[float] = None
    name: Optional[str] = None


class User(BaseModel):
    company_id: int
    weight: Optional[float] = None
    name: Optional[str] = None


class ProductDetail(BaseModel):
    product_hs: str
    product_label: str
    producers: List[Producer]
    users: List[User]


class StockHistoryResponse(BaseModel):
    sub_type: str
    prices: List[Dict[str, Any]]
    xKey: str
    yKey: str
    ticker: str
    period: str
    interval: str


class ProductsResponse(BaseModel):
    products: List[Dict[str, Any]]


class TraceResponse(BaseModel):
    product: str
    trace_depth: str | int
    results: Optional[List[Dict[str, Any]]] = None
    tier_1_locations: Optional[List[Dict[str, Any]]] = None
    main_product_locations: Optional[List[Dict[str, Any]]] = None
    tier_2_product: Optional[str] = None
    main_products_info: Optional[List[Dict[str, Any]]] = None
    model_config = ConfigDict(extra="allow")


class ScenarioTraceResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    status: Optional[str] = None
    narrative_summary: Optional[str] = None


class LLMFunctionDefinition(BaseModel):
    name: str
    description: Optional[str]
    parameters: Dict[str, Any]


class LLMFunctionList(RootModel[List[LLMFunctionDefinition]]):
    pass


class ErrorDetail(BaseModel):
    code: str
    message: str
    path: str
    timestamp: float
    details: Optional[Dict[str, Any]] = None


class ErrorEnvelope(BaseModel):
    error: ErrorDetail
