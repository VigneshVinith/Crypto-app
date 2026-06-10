from datetime import datetime, timezone, timedelta

import numpy as np
import pandas as pd
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from models import Asset, PriceSnapshot
from schemas import AssetAnalytics, AnalyticsResponse


def _pct_change(series: pd.Series) -> float:
    """Percentage change from first to last value in a series. Returns 0.0 if insufficient data."""
    if len(series) < 2 or series.iloc[0] == 0:
        return 0.0
    return float((series.iloc[-1] - series.iloc[0]) / series.iloc[0] * 100)


def _momentum_score(prices: pd.Series, window: int) -> float:
    """
    Momentum = current_price / SMA(window).
    > 1.0 → price is above average (bullish)
    < 1.0 → price is below average (bearish)
    Returns 1.0 if insufficient data.
    """
    if len(prices) < window:
        sma = float(np.mean(prices.values))
    else:
        sma = float(np.mean(prices.values[-window:]))
    if sma == 0:
        return 1.0
    return float(prices.iloc[-1] / sma)


async def compute_analytics(db: AsyncSession, window_days: int = 7) -> AnalyticsResponse:
    """
    For each asset compute over the last `window_days`:
      - price_change_pct
      - volume_change_pct
      - momentum_score
    """
    since = datetime.now(timezone.utc) - timedelta(days=window_days)

    # Single join query — asset + snapshots in window
    stmt = (
        select(Asset, PriceSnapshot)
        .join(PriceSnapshot, PriceSnapshot.asset_id == Asset.id)
        .where(PriceSnapshot.timestamp >= since)
        .order_by(Asset.rank, PriceSnapshot.timestamp)
    )
    rows = (await db.execute(stmt)).all()

    if not rows:
        return AnalyticsResponse(
            window_days=window_days,
            computed_at=datetime.now(timezone.utc),
            assets=[],
        )

    # Build a DataFrame for vectorised computation
    records = [
        {
            "symbol": asset.symbol,
            "name": asset.name,
            "rank": asset.rank,
            "price_usd": snap.price_usd,
            "volume_24h": snap.volume_24h,
            "timestamp": snap.timestamp,
        }
        for asset, snap in rows
    ]
    df = pd.DataFrame(records)

    asset_analytics: list[AssetAnalytics] = []

    for symbol, group in df.groupby("symbol", sort=False):
        group = group.sort_values("timestamp")
        prices = group["price_usd"]
        volumes = group["volume_24h"]

        asset_analytics.append(
            AssetAnalytics(
                symbol=symbol,
                name=group["name"].iloc[0],
                rank=int(group["rank"].iloc[0]),
                price_change_pct=round(_pct_change(prices), 4),
                volume_change_pct=round(_pct_change(volumes), 4),
                momentum_score=round(_momentum_score(prices, window=window_days), 6),
                current_price=float(prices.iloc[-1]),
                current_volume=float(volumes.iloc[-1]),
            )
        )

    # Sort by rank
    asset_analytics.sort(key=lambda x: x.rank)

    return AnalyticsResponse(
        window_days=window_days,
        computed_at=datetime.now(timezone.utc),
        assets=asset_analytics,
    )
