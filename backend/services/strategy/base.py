from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal

import pandas as pd


Signal = Literal["BUY", "SELL", "HOLD"]


@dataclass
class StrategyResult:
    signal: Signal
    reasoning: str
    short_ma: float | None = None
    long_ma: float | None = None


class BaseStrategy(ABC):
    """
    All strategies accept a price DataFrame and return a StrategyResult.
    DataFrame must have columns: [timestamp, price_usd]
    sorted ascending by timestamp.
    """

    name: str = "base"

    @abstractmethod
    def run(self, df: pd.DataFrame) -> StrategyResult:
        """
        df: price history sorted by timestamp ascending.
        Returns a StrategyResult with signal + human-readable reasoning.
        """
        ...
