from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import pandas as pd

@dataclass
class Signal:
    symbol: str
    direction: str  # 'BUY' or 'SELL'
    sl_points: float  # Stop Loss in points (pips*10)
    tp_points: float  # Take Profit in points
    comment: str = ""

class BaseStrategy(ABC):
    """Abstract base class for all trading strategies."""

    def __init__(self, symbol: str, params: dict = None):
        self.symbol = symbol
        self.params = params or {}
        self.df = pd.DataFrame()  # Will be set by on_data

    def on_data(self, df: pd.DataFrame):
        """Receive updated OHLCV data."""
        self.df = df

    @abstractmethod
    def generate_signal(self) -> Optional[Signal]:
        """Check conditions and return a Signal, or None."""
        pass