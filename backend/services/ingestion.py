import logging
import random
from datetime import datetime, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models import Asset, PriceSnapshot
from schemas import CoinGeckoMarketItem

logger = logging.getLogger(__name__)

# Realistic seed prices for mock data generation
_MOCK_COINS = [
    ("bitcoin",     "BTC",  "Bitcoin",          67000.0, 35_000_000_000, 1_320_000_000_000, 1),
    ("ethereum",    "ETH",  "Ethereum",           3500.0, 18_000_000_000,   420_000_000_000, 2),
    ("tether",      "USDT", "Tether",                1.0, 55_000_000_000,   110_000_000_000, 3),
    ("binancecoin", "BNB",  "BNB",                 600.0,  1_800_000_000,    92_000_000_000, 4),
    ("solana",      "SOL",  "Solana",              175.0,  3_200_000_000,    80_000_000_000, 5),
    ("usd-coin",    "USDC", "USD Coin",              1.0,  7_000_000_000,    44_000_000_000, 6),
    ("ripple",      "XRP",  "XRP",                  0.62,  2_100_000_000,    34_000_000_000, 7),
    ("staked-ether","STETH","Lido Staked Ether",  3480.0,    180_000_000,    33_000_000_000, 8),
    ("dogecoin",    "DOGE", "Dogecoin",              0.18,  1_600_000_000,    25_000_000_000, 9),
    ("cardano",     "ADA",  "Cardano",               0.45,    900_000_000,    16_000_000_000, 10),
]


def _make_mock_coins() -> list[CoinGeckoMarketItem]:
    """Generate mock CoinGecko data with slight random variation so analytics has signal."""
    coins = []
    for cg_id, symbol, name, base_price, base_vol, base_cap, rank in _MOCK_COINS:
        noise_p = random.uniform(-0.03, 0.03)
        noise_v = random.uniform(-0.05, 0.05)
        coins.append(CoinGeckoMarketItem(
            id=cg_id,
            symbol=symbol,
            name=name,
            current_price=round(base_price * (1 + noise_p), 6),
            total_volume=round(base_vol * (1 + noise_v), 2),
            market_cap=round(base_cap * (1 + noise_p), 2),
            market_cap_rank=rank,
        ))
    return coins


async def fetch_top_coins() -> list[CoinGeckoMarketItem]:
    """
    Fetch top N coins from CoinGecko /coins/markets.
    Falls back to mock data if the API is unreachable.
    """
    url = f"{settings.coingecko_base_url}/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": settings.top_n_coins,
        "page": 1,
        "sparkline": False,
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            raw: list[dict] = response.json()
        return [CoinGeckoMarketItem.model_validate(item) for item in raw]
    except Exception as exc:
        logger.warning("CoinGecko unavailable (%s) — using mock data", exc)
        return _make_mock_coins()


async def upsert_asset(db: AsyncSession, coin: CoinGeckoMarketItem) -> Asset:
    """Insert or update an Asset row, return the ORM object."""
    result = await db.execute(select(Asset).where(Asset.coingecko_id == coin.id))
    asset = result.scalar_one_or_none()

    if asset is None:
        asset = Asset(
            coingecko_id=coin.id,
            symbol=coin.symbol.upper(),
            name=coin.name,
            rank=coin.market_cap_rank,
            last_updated=datetime.now(timezone.utc),
        )
        db.add(asset)
    else:
        asset.rank = coin.market_cap_rank
        asset.last_updated = datetime.now(timezone.utc)

    await db.flush()
    return asset


async def store_snapshot(db: AsyncSession, asset: Asset, coin: CoinGeckoMarketItem) -> None:
    """Append a new PriceSnapshot row for this asset."""
    snapshot = PriceSnapshot(
        asset_id=asset.id,
        price_usd=coin.current_price,
        volume_24h=coin.total_volume,
        market_cap=coin.market_cap,
        timestamp=datetime.now(timezone.utc),
    )
    db.add(snapshot)


async def ingest_market_data(db: AsyncSession) -> int:
    """
    Full ingestion pipeline:
      1. Fetch top coins from CoinGecko (or mock)
      2. Upsert Asset rows
      3. Append PriceSnapshot rows
      4. Commit

    Returns number of coins ingested.
    """
    coins = await fetch_top_coins()

    for coin in coins:
        asset = await upsert_asset(db, coin)
        await store_snapshot(db, asset, coin)

    await db.commit()
    logger.info("Ingested %d coins", len(coins))
    return len(coins)
