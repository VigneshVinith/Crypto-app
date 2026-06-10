from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas import StrategyRunRequest, StrategyRunResponse, StrategyResultsResponse
from services.strategy.runner import run_strategy, get_strategy_results

router = APIRouter(prefix="/strategy", tags=["strategy"])


@router.post("/run", response_model=StrategyRunResponse)
async def strategy_run(
    req: StrategyRunRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Execute a strategy against stored historical data.
    Returns BUY / SELL / HOLD signals for each tracked asset.
    """
    return await run_strategy(db, req)


@router.get("/results", response_model=StrategyResultsResponse)
async def strategy_results(
    symbol: str | None = Query(default=None, description="Filter by symbol e.g. BTC"),
    db: AsyncSession = Depends(get_db),
):
    """Return the latest strategy signals, optionally filtered by asset symbol."""
    results = await get_strategy_results(db, symbol=symbol)
    return StrategyResultsResponse(symbol=symbol, results=results)
