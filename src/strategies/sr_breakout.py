import pandas as pd
from .base_strategy import BaseStrategy, Signal

class SRBreakoutStrategy(BaseStrategy):
    """Support/Resistance breakout using previous day high/low (or session)."""

    def __init__(self, symbol, period=24, sl_atr_mult=2, tp_atr_mult=4):
        super().__init__(symbol, {'period': period})
        self.period = period  # number of candles for session
        self.sl_atr_mult = sl_atr_mult
        self.tp_atr_mult = tp_atr_mult

    def generate_signal(self) -> Signal:
        if len(self.df) < self.period + 1:
            return None
        # Use last `period` candles as a session range
        session = self.df.iloc[-self.period-1:-1]  # exclude current candle
        if session.empty:
            return None
        session_high = session['high'].max()
        session_low = session['low'].min()
        current_close = self.df['close'].iloc[-1]
        current_open = self.df['open'].iloc[-1]

        atr = (self.df['high'] - self.df['low']).rolling(14).mean().iloc[-1] or 0.0001

        # Breakout above resistance
        if current_close > session_high:
            return Signal(self.symbol, 'BUY', atr*self.sl_atr_mult, atr*self.tp_atr_mult, 'SR breakout up')
        # Breakout below support
        elif current_close < session_low:
            return Signal(self.symbol, 'SELL', atr*self.sl_atr_mult, atr*self.tp_atr_mult, 'SR breakout down')
        return None