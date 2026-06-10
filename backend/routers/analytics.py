from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas import AnalyticsResponse
from services.analytics import compute_analytics

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("", response_model=AnalyticsResponse)
async def get_analytics(
    window: int = Query(default=7, ge=1, le=90, description="Analysis window in days"),
    db: AsyncSession = Depends(get_db),
):
    """
    Compute per-asset analytics over the given window:
    - price_change_pct
    - volume_change_pct
    - momentum_score  (price / SMA; >1 bullish)
    """
    return await compute_analytics(db, window_days=window)
