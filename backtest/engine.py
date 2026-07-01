import pandas as pd
import numpy as np
from src.strategies.base_strategy import BaseStrategy

class BacktestEngine:
    """Simple vectorized backtester for a single strategy."""

    def __init__(self, strategy: BaseStrategy, initial_balance=10000, spread_points=2, commission=0.0):
        self.strategy = strategy
        self.initial_balance = initial_balance
        self.balance = initial_balance
        self.spread_cost = spread_points * 0.0001  # approx cost per trade
        self.commission = commission
        self.trades = []

    def run(self, df: pd.DataFrame):
        """Run strategy over historical OHLCV data."""
        self.strategy.on_data(df)
        for i in range(1, len(df)):
            # Run on each candle
            self.strategy.df = df.iloc[:i+1]
            signal = self.strategy.generate_signal()
            if signal:
                self._execute_signal(signal, df.iloc[i], i)

    def _execute_signal(self, signal, candle, idx):
        # Simulate market order at next open with spread
        if signal.direction == 'BUY':
            entry = candle['open'] + self.spread_cost
            sl = entry - signal.sl_points * 0.0001
            tp = entry + signal.tp_points * 0.0001
        else:
            entry = candle['open'] - self.spread_cost
            sl = entry + signal.sl_points * 0.0001
            tp = entry - signal.tp_points * 0.0001

        # Very simplistic: assume trade closes at either SL or TP or end of data
        # For vectorized, we can check future candles
        # Here we'll just record and later check outcome with a simple loop
        self.trades.append({
            'entry_idx': idx,
            'direction': signal.direction,
            'entry': entry,
            'sl': sl,
            'tp': tp,
            'closed': False,
            'exit_idx': None,
            'pnl': 0.0
        })

    def get_statistics(self):
        # Not fully implemented, a skeleton
        return {"total_trades": len(self.trades)}