import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import settings
from database import AsyncSessionLocal
from services.ingestion import ingest_market_data

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler()


async def _scheduled_ingest() -> None:
    async with AsyncSessionLocal() as db:
        count = await ingest_market_data(db)
        logger.info("Scheduled ingestion: %d coins refreshed", count)


def start_scheduler() -> None:
    scheduler.add_job(
        _scheduled_ingest,
        trigger="interval",
        minutes=settings.fetch_interval_minutes,
        id="market_data_refresh",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started — refreshing every %d min", settings.fetch_interval_minutes)


def stop_scheduler() -> None:
    scheduler.shutdown(wait=False)
