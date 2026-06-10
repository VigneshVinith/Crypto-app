import numpy as np
import pandas as pd

from services.strategy.base import BaseStrategy, StrategyResult


class MACrossoverStrategy(BaseStrategy):
    """
    Moving Average Crossover strategy.

    Logic:
      - Compute short MA (e.g. 5 periods) and long MA (e.g. 20 periods)
      - BUY  → short MA just crossed ABOVE long MA (prev: short < long, now: short > long)
      - SELL → short MA just crossed BELOW long MA (prev: short > long, now: short < long)
      - HOLD → no crossover
    """

    name = "ma_crossover"

    def __init__(self, window_short: int = 5, window_long: int = 20) -> None:
        self.window_short = window_short
        self.window_long = window_long

    def run(self, df: pd.DataFrame) -> StrategyResult:
        prices: pd.Series = df["price_usd"].reset_index(drop=True)

        if len(prices) < self.window_long:
            return StrategyResult(
                signal="HOLD",
                reasoning=f"Insufficient data: need {self.window_long} points, got {len(prices)}",
            )

        short_ma_series = prices.rolling(window=self.window_short).mean()
        long_ma_series = prices.rolling(window=self.window_long).mean()

        short_now = float(short_ma_series.iloc[-1])
        long_now = float(long_ma_series.iloc[-1])
        short_prev = float(short_ma_series.iloc[-2])
        long_prev = float(long_ma_series.iloc[-2])

        # Crossover detection
        bullish_cross = short_prev <= long_prev and short_now > long_now
        bearish_cross = short_prev >= long_prev and short_now < long_now

        if bullish_cross:
            return StrategyResult(
                signal="BUY",
                reasoning=(
                    f"MA{self.window_short} ({short_now:.4f}) crossed ABOVE "
                    f"MA{self.window_long} ({long_now:.4f})"
                ),
                short_ma=round(short_now, 6),
                long_ma=round(long_now, 6),
            )

        if bearish_cross:
            return StrategyResult(
                signal="SELL",
                reasoning=(
                    f"MA{self.window_short} ({short_now:.4f}) crossed BELOW "
                    f"MA{self.window_long} ({long_now:.4f})"
                ),
                short_ma=round(short_now, 6),
                long_ma=round(long_now, 6),
            )

        gap_pct = (short_now - long_now) / long_now * 100
        direction = "above" if short_now > long_now else "below"
        return StrategyResult(
            signal="HOLD",
            reasoning=(
                f"No crossover. MA{self.window_short} is {abs(gap_pct):.2f}% {direction} "
                f"MA{self.window_long}"
            ),
            short_ma=round(short_now, 6),
            long_ma=round(long_now, 6),
        )
