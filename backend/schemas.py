from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


# ── CoinGecko raw API DTO ────────────────────────────────────────────────────

class CoinGeckoMarketItem(BaseModel):
    """Maps directly to one item from CoinGecko /coins/markets response."""
    id: str
    symbol: str
    name: str
    current_price: float
    total_volume: float
    market_cap: float
    market_cap_rank: int


# ── Market Data responses ────────────────────────────────────────────────────

class AssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    coingecko_id: str
    symbol: str
    name: str
    rank: int
    last_updated: datetime


class PriceSnapshotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    price_usd: float
    volume_24h: float
    market_cap: float
    timestamp: datetime


class MarketSummary(BaseModel):
    """Latest snapshot merged with asset metadata — used in GET /markets."""
    model_config = ConfigDict(from_attributes=True)

    symbol: str
    name: str
    rank: int
    price_usd: float
    volume_24h: float
    market_cap: float
    timestamp: datetime


class PriceResponse(BaseModel):
    """Single asset latest price — used in GET /prices."""
    symbol: str
    name: str
    price_usd: float
    volume_24h: float
    market_cap: float
    timestamp: datetime


class HistoryPoint(BaseModel):
    price_usd: float
    volume_24h: float
    timestamp: datetime


class HistoryResponse(BaseModel):
    symbol: str
    limit: int
    data: list[HistoryPoint]


# ── Analytics responses ──────────────────────────────────────────────────────

class AssetAnalytics(BaseModel):
    symbol: str
    name: str
    rank: int
    price_change_pct: float
    volume_change_pct: float
    momentum_score: float     # price_now / SMA(window); >1 = bullish
    current_price: float
    current_volume: float


class AnalyticsResponse(BaseModel):
    window_days: int
    computed_at: datetime
    assets: list[AssetAnalytics]


# ── Strategy request / response ──────────────────────────────────────────────

class StrategyRunRequest(BaseModel):
    strategy: Literal["ma_crossover", "momentum"] = "ma_crossover"
    window_short: int = Field(default=5, ge=2, le=50)
    window_long: int = Field(default=20, ge=5, le=200)
    momentum_threshold: float = Field(default=0.02, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def short_must_be_less_than_long(self) -> "StrategyRunRequest":
        if self.strategy == "ma_crossover" and self.window_short >= self.window_long:
            raise ValueError("window_short must be strictly less than window_long")
        return self


class SignalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    symbol: str
    name: str
    signal: Literal["BUY", "SELL", "HOLD"]
    strategy_name: str
    reasoning: str
    short_ma: float | None
    long_ma: float | None
    created_at: datetime


class StrategyRunResponse(BaseModel):
    strategy: str
    signals_generated: int
    results: list[SignalOut]


class StrategyResultsResponse(BaseModel):
    symbol: str | None
    results: list[SignalOut]
