from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Asset, PriceSnapshot
from schemas import MarketSummary, PriceResponse, HistoryResponse, HistoryPoint

router = APIRouter(prefix="/markets", tags=["markets"])


@router.get("", response_model=list[MarketSummary])
async def get_markets(db: AsyncSession = Depends(get_db)):
    """Return latest snapshot for every tracked asset, sorted by rank."""
    # Subquery: max timestamp per asset
    latest_ts = (
        select(PriceSnapshot.asset_id, func.max(PriceSnapshot.timestamp).label("max_ts"))
        .group_by(PriceSnapshot.asset_id)
        .subquery()
    )
    stmt = (
        select(Asset, PriceSnapshot)
        .join(latest_ts, latest_ts.c.asset_id == Asset.id)
        .join(
            PriceSnapshot,
            (PriceSnapshot.asset_id == Asset.id)
            & (PriceSnapshot.timestamp == latest_ts.c.max_ts),
        )
        .order_by(Asset.rank)
    )
    rows = (await db.execute(stmt)).all()

    return [
        MarketSummary(
            symbol=asset.symbol,
            name=asset.name,
            rank=asset.rank,
            price_usd=snap.price_usd,
            volume_24h=snap.volume_24h,
            market_cap=snap.market_cap,
            timestamp=snap.timestamp,
        )
        for asset, snap in rows
    ]


@router.get("/prices", response_model=PriceResponse)
async def get_price(
    symbol: str = Query(..., description="e.g. BTC"),
    db: AsyncSession = Depends(get_db),
):
    """Return latest price for a single asset by symbol."""
    asset_row = (
        await db.execute(select(Asset).where(Asset.symbol == symbol.upper()))
    ).scalar_one_or_none()

    if asset_row is None:
        raise HTTPException(status_code=404, detail=f"Symbol '{symbol}' not found")

    snap = (
        await db.execute(
            select(PriceSnapshot)
            .where(PriceSnapshot.asset_id == asset_row.id)
            .order_by(PriceSnapshot.timestamp.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    if snap is None:
        raise HTTPException(status_code=404, detail="No price data available")

    return PriceResponse(
        symbol=asset_row.symbol,
        name=asset_row.name,
        price_usd=snap.price_usd,
        volume_24h=snap.volume_24h,
        market_cap=snap.market_cap,
        timestamp=snap.timestamp,
    )


@router.get("/history", response_model=HistoryResponse)
async def get_history(
    symbol: str = Query(..., description="e.g. BTC"),
    limit: int = Query(default=100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """Return last N price snapshots for a symbol."""
    asset_row = (
        await db.execute(select(Asset).where(Asset.symbol == symbol.upper()))
    ).scalar_one_or_none()

    if asset_row is None:
        raise HTTPException(status_code=404, detail=f"Symbol '{symbol}' not found")

    snaps = (
        await db.execute(
            select(PriceSnapshot)
            .where(PriceSnapshot.asset_id == asset_row.id)
            .order_by(PriceSnapshot.timestamp.desc())
            .limit(limit)
        )
    ).scalars().all()

    return HistoryResponse(
        symbol=asset_row.symbol,
        limit=limit,
        data=[
            HistoryPoint(
                price_usd=s.price_usd,
                volume_24h=s.volume_24h,
                timestamp=s.timestamp,
            )
            for s in reversed(snaps)   # oldest → newest
        ],
    )
