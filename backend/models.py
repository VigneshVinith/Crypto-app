from datetime import datetime
from sqlalchemy import Integer, String, Float, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    coingecko_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    symbol: Mapped[str] = mapped_column(String, index=True)
    name: Mapped[str] = mapped_column(String)
    rank: Mapped[int] = mapped_column(Integer)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    snapshots: Mapped[list["PriceSnapshot"]] = relationship("PriceSnapshot", back_populates="asset")
    signals: Mapped[list["StrategySignal"]] = relationship("StrategySignal", back_populates="asset")


class PriceSnapshot(Base):
    __tablename__ = "price_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asset_id: Mapped[int] = mapped_column(Integer, ForeignKey("assets.id"), index=True)
    price_usd: Mapped[float] = mapped_column(Float)
    volume_24h: Mapped[float] = mapped_column(Float)
    market_cap: Mapped[float] = mapped_column(Float)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=func.now(), index=True)

    asset: Mapped["Asset"] = relationship("Asset", back_populates="snapshots")


class StrategySignal(Base):
    __tablename__ = "strategy_signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asset_id: Mapped[int] = mapped_column(Integer, ForeignKey("assets.id"), index=True)
    signal: Mapped[str] = mapped_column(String)        # BUY | SELL | HOLD
    strategy_name: Mapped[str] = mapped_column(String)
    reasoning: Mapped[str] = mapped_column(String)
    short_ma: Mapped[float | None] = mapped_column(Float, nullable=True)
    long_ma: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), index=True)

    asset: Mapped["Asset"] = relationship("Asset", back_populates="signals")
