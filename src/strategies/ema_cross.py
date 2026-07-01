import pandas as pd
from .base_strategy import BaseStrategy, Signal

class EmaCrossStrategy(BaseStrategy):
    """EMA crossover: fast EMA crosses above slow EMA -> BUY, below -> SELL."""

    def __init__(self, symbol: str, fast=9, slow=21, sl_atr_mult=2, tp_atr_mult=4):
        super().__init__(symbol, {'fast': fast, 'slow': slow})
        self.fast = fast
        self.slow = slow
        self.sl_atr_mult = sl_atr_mult
        self.tp_atr_mult = tp_atr_mult

    def generate_signal(self) -> Signal:
        if len(self.df) < self.slow + 1:
            return None
        # Compute EMAs
        df = self.df.copy()
        df['ema_fast'] = df['close'].ewm(span=self.fast, adjust=False).mean()
        df['ema_slow'] = df['close'].ewm(span=self.slow, adjust=False).mean()
        # Crossover
        prev_fast = df['ema_fast'].iloc[-2]
        prev_slow = df['ema_slow'].iloc[-2]
        curr_fast = df['ema_fast'].iloc[-1]
        curr_slow = df['ema_slow'].iloc[-1]

        # ATR for SL/TP (simple range)
        atr = (df['high'] - df['low']).rolling(14).mean().iloc[-1]
        if atr == 0:
            atr = 0.001  # fallback

        if prev_fast <= prev_slow and curr_fast > curr_slow:
            return Signal(
                symbol=self.symbol,
                direction='BUY',
                sl_points=atr * self.sl_atr_mult,
                tp_points=atr * self.tp_atr_mult,
                comment='EMA cross buy'
            )
        elif prev_fast >= prev_slow and curr_fast < curr_slow:
            return Signal(
                symbol=self.symbol,
                direction='SELL',
                sl_points=atr * self.sl_atr_mult,
                tp_points=atr * self.tp_atr_mult,
                comment='EMA cross sell'
            )
        return None