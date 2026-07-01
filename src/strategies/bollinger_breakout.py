import pandas as pd
from .base_strategy import BaseStrategy, Signal

class BollingerBreakoutStrategy(BaseStrategy):
    """Bollinger Bands breakout with momentum confirmation (price closes outside band)."""

    def __init__(self, symbol, period=20, std=2, sl_atr_mult=2, tp_atr_mult=4):
        super().__init__(symbol, locals())
        self.period = period
        self.std = std
        self.sl_atr_mult = sl_atr_mult
        self.tp_atr_mult = tp_atr_mult

    def generate_signal(self) -> Signal:
        if len(self.df) < self.period + 1:
            return None
        df = self.df.copy()
        df['sma'] = df['close'].rolling(self.period).mean()
        df['std'] = df['close'].rolling(self.period).std()
        df['upper'] = df['sma'] + self.std * df['std']
        df['lower'] = df['sma'] - self.std * df['std']

        atr = (df['high'] - df['low']).rolling(14).mean().iloc[-1] or 0.0001

        # Breakout detection: previous close inside, current close outside
        prev_close = df['close'].iloc[-2]
        curr_close = df['close'].iloc[-1]
        prev_upper = df['upper'].iloc[-2]
        prev_lower = df['lower'].iloc[-2]

        if prev_close <= prev_upper and curr_close > df['upper'].iloc[-1]:
            return Signal(self.symbol, 'BUY', atr*self.sl_atr_mult, atr*self.tp_atr_mult, 'BB breakout up')
        elif prev_close >= prev_lower and curr_close < df['lower'].iloc[-1]:
            return Signal(self.symbol, 'SELL', atr*self.sl_atr_mult, atr*self.tp_atr_mult, 'BB breakout down')
        return None