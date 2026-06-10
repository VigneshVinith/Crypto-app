from typing import Literal

import pandas as pd
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from models import Asset, PriceSnapshot, StrategySignal
from schemas import SignalOut, StrategyRunRequest, StrategyRunResponse
from services.strategy.base import BaseStrategy
from services.strategy.ma_crossover import MACrossoverStrategy
from services.strategy.momentum import MomentumStrategy


def _build_strategy(req: StrategyRunRequest) -> BaseStrategy:
    """Factory — returns the correct strategy instance from a validated request."""
    if req.strategy == "ma_crossover":
        return MACrossoverStrategy(window_short=req.window_short, window_long=req.window_long)
    if req.strategy == "momentum":
        return MomentumStrategy(window=req.window_short, threshold=req.momentum_threshold)
    raise ValueError(f"Unknown strategy: {req.strategy}")


async def run_strategy(db: AsyncSession, req: StrategyRunRequest) -> StrategyRunResponse:
    """
    For every asset:
      1. Pull all price history from DB
      2. Run strategy
      3. Wipe previous signals for this strategy on this asset
      4. Persist new signal
    """
    strategy = _build_strategy(req)

    # Load all assets
    assets = (await db.execute(select(Asset).order_by(Asset.rank))).scalars().all()
    signal_outs: list[SignalOut] = []

    for asset in assets:
        # Fetch history for this asset, ascending
        stmt = (
            select(PriceSnapshot)
            .where(PriceSnapshot.asset_id == asset.id)
            .order_by(PriceSnapshot.timestamp)
        )
        snapshots = (await db.execute(stmt)).scalars().all()

        if not snapshots:
            continue

        df = pd.DataFrame(
            [{"timestamp": s.timestamp, "price_usd": s.price_usd} for s in snapshots]
        )

        result = strategy.run(df)

        # Replace previous signals for this asset + strategy
        await db.execute(
            delete(StrategySignal).where(
                StrategySignal.asset_id == asset.id,
                StrategySignal.strategy_name == strategy.name,
            )
        )

        sig = StrategySignal(
            asset_id=asset.id,
            signal=result.signal,
            strategy_name=strategy.name,
            reasoning=result.reasoning,
            short_ma=result.short_ma,
            long_ma=result.long_ma,
        )
        db.add(sig)
        await db.flush()

        signal_outs.append(
            SignalOut(
                symbol=asset.symbol,
                name=asset.name,
                signal=result.signal,
                strategy_name=strategy.name,
                reasoning=result.reasoning,
                short_ma=result.short_ma,
                long_ma=result.long_ma,
                created_at=sig.created_at,
            )
        )

    await db.commit()

    return StrategyRunResponse(
        strategy=strategy.name,
        signals_generated=len(signal_outs),
        results=signal_outs,
    )


async def get_strategy_results(
    db: AsyncSession,
    symbol: str | None = None,
) -> list[SignalOut]:
    """Return latest signals, optionally filtered by symbol."""
    stmt = (
        select(StrategySignal, Asset)
        .join(Asset, Asset.id == StrategySignal.asset_id)
        .order_by(StrategySignal.created_at.desc())
    )
    if symbol:
        stmt = stmt.where(Asset.symbol == symbol.upper())

    rows = (await db.execute(stmt)).all()

    return [
        SignalOut(
            symbol=asset.symbol,
            name=asset.name,
            signal=sig.signal,
            strategy_name=sig.strategy_name,
            reasoning=sig.reasoning,
            short_ma=sig.short_ma,
            long_ma=sig.long_ma,
            created_at=sig.created_at,
        )
        for sig, asset in rows
    ]
