from __future__ import annotations

from typing import List, Optional

from fastapi import Form
from pydantic import BaseModel, Field, confloat, conint, constr


class ScenarioQuery(BaseModel):
    mean: confloat(ge=0.0, le=0.2) = Field(..., description="Target mean annual return (0-0.2)")
    spread: confloat(ge=0.5, le=5.0) = Field(..., description="Target spread/risk level")


class ShortTermDemoQuery(BaseModel):
    level: conint(ge=1, le=7) = Field(3, description="Short-term crisis level")
    n_paths: conint(ge=10, le=200) = Field(50, description="Number of accepted crisis paths")
    random_state: Optional[int] = Field(None, description="Optional RNG seed")


class LatentConfigUpdate(BaseModel):
    beta: Optional[float] = None
    d: Optional[int] = Field(None, ge=1)
    k_sim: Optional[int] = Field(None, ge=1)
    prune_A: Optional[float] = Field(None, ge=0.0)
    sparsify_S: Optional[bool] = None
    scale_C_rows: Optional[bool] = None
    topK_A_per_row: Optional[int] = Field(None, ge=1)
    data_dir: Optional[str] = None
    artifacts_dir: Optional[str] = None
    artifacts_history_dir: Optional[str] = None
    keep_last_builds: Optional[int] = Field(None, ge=1)


class LatentBuildRequest(BaseModel):
    force_recompute: Optional[bool] = Field(False, description="Force rebuild even if artifacts exist")


class LatentIngestRequest(BaseModel):
    data_dir: Optional[str] = None
    artifacts_dir: Optional[str] = None


class WeightItem(BaseModel):
    company_id: Optional[int] = Field(None, ge=0)
    ticker: Optional[str] = None
    weight: float


class PortfolioMetricsRequest(BaseModel):
    weights: List[WeightItem]
    normalize: bool = True


class CompanyBatchRequest(BaseModel):
    company_ids: List[int]


class StockHistoryQuery(BaseModel):
    ticker: constr(strip_whitespace=True, min_length=1)
    period: constr(strip_whitespace=True) = Field("1y", pattern="^(1d|5d|1mo|3mo|6mo|1y|2y|5y|10y|ytd|max)$")
    interval: constr(strip_whitespace=True) = Field("1d", pattern="^(1d|1wk|1mo|1h|30m|15m)$")


class TraceQuery(BaseModel):
    product: constr(strip_whitespace=True, min_length=1)
    depth: conint(ge=1, le=5) = 2


class ScenarioTraceJSON(BaseModel):
    query: constr(strip_whitespace=True, min_length=1)
    depth: conint(ge=1, le=5) = 2
    portfolio_path: Optional[str] = None


class ScenarioTraceForm:
    """Form parser for multipart scenario trace submissions."""

    def __init__(
        self,
        query: str = Form(...),
        depth: int = Form(2),
    ) -> None:
        self.query = query
        self.depth = depth
