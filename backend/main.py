import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from database import init_db, AsyncSessionLocal
from scheduler import start_scheduler, stop_scheduler
from services.ingestion import ingest_market_data
from routers import markets, analytics, strategy

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────────────────
    logger.info("Initialising database…")
    await init_db()

    logger.info("Running initial data ingestion…")
    async with AsyncSessionLocal() as db:
        count = await ingest_market_data(db)
        logger.info("Initial ingestion complete — %d coins stored", count)

    start_scheduler()

    yield  # app is running

    # ── Shutdown ─────────────────────────────────────────────────────────────
    stop_scheduler()
    logger.info("Shutdown complete")


app = FastAPI(
    title="Crypto Market Analytics API",
    version="1.0.0",
    description="Market data ingestion, analytics, and strategy signals for top crypto assets.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(markets.router)
app.include_router(analytics.router)
app.include_router(strategy.router)


@app.get("/health", tags=["system"])
async def health():
    return {"status": "ok"}
