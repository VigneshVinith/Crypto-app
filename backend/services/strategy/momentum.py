import numpy as np
import pandas as pd

from services.strategy.base import BaseStrategy, StrategyResult


class MomentumStrategy(BaseStrategy):
    """
    Momentum Threshold strategy.

    Logic:
      - Compute momentum = (price_now - price_N_ago) / price_N_ago
      - BUY  → momentum > +threshold
      - SELL → momentum < -threshold
      - HOLD → |momentum| <= threshold
    """

    name = "momentum"

    def __init__(self, window: int = 10, threshold: float = 0.02) -> None:
        self.window = window
        self.threshold = threshold

    def run(self, df: pd.DataFrame) -> StrategyResult:
        prices: pd.Series = df["price_usd"].reset_index(drop=True)

        if len(prices) < self.window + 1:
            return StrategyResult(
                signal="HOLD",
                reasoning=f"Insufficient data: need {self.window + 1} points, got {len(prices)}",
            )

        price_now = float(prices.iloc[-1])
        price_n_ago = float(prices.iloc[-self.window - 1])

        if price_n_ago == 0:
            return StrategyResult(signal="HOLD", reasoning="Reference price is zero")

        momentum = (price_now - price_n_ago) / price_n_ago

        if momentum > self.threshold:
            return StrategyResult(
                signal="BUY",
                reasoning=(
                    f"Momentum +{momentum * 100:.2f}% over {self.window} periods "
                    f"exceeds +{self.threshold * 100:.1f}% threshold"
                ),
            )

        if momentum < -self.threshold:
            return StrategyResult(
                signal="SELL",
                reasoning=(
                    f"Momentum {momentum * 100:.2f}% over {self.window} periods "
                    f"below -{self.threshold * 100:.1f}% threshold"
                ),
            )

        return StrategyResult(
            signal="HOLD",
            reasoning=(
                f"Momentum {momentum * 100:.2f}% is within ±{self.threshold * 100:.1f}% threshold"
            ),
        )
