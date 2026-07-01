import pandas as pd
from .base_strategy import BaseStrategy, Signal

class RsiReversalStrategy(BaseStrategy):
    """RSI overbought/oversold reversal with EMA trend filter."""

    def __init__(self, symbol, rsi_period=14, overbought=70, oversold=30, ema=50, sl_atr_mult=2, tp_atr_mult=4):
        super().__init__(symbol, locals())
        self.rsi_period = rsi_period
        self.overbought = overbought
        self.oversold = oversold
        self.ema = ema
        self.sl_atr_mult = sl_atr_mult
        self.tp_atr_mult = tp_atr_mult

    def generate_signal(self) -> Signal:
        if len(self.df) < max(self.rsi_period, self.ema) + 1:
            return None
        df = self.df.copy()
        delta = df['close'].diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)
        avg_gain = gain.rolling(self.rsi_period).mean()
        avg_loss = loss.rolling(self.rsi_period).mean()
        rs = avg_gain / avg_loss
        df['rsi'] = 100 - (100 / (1 + rs))
        df['ema'] = df['close'].ewm(span=self.ema, adjust=False).mean()

        curr_rsi = df['rsi'].iloc[-1]
        prev_rsi = df['rsi'].iloc[-2]
        curr_price = df['close'].iloc[-1]
        ema_val = df['ema'].iloc[-1]

        atr = (df['high'] - df['low']).rolling(14).mean().iloc[-1] or 0.0001

        # Buy: RSI leaves oversold, price above EMA
        if prev_rsi < self.oversold and curr_rsi > self.oversold and curr_price > ema_val:
            return Signal(self.symbol, 'BUY', atr*self.sl_atr_mult, atr*self.tp_atr_mult, 'RSI reversal buy')
        # Sell: RSI leaves overbought, price below EMA
        elif prev_rsi > self.overbought and curr_rsi < self.overbought and curr_price < ema_val:
            return Signal(self.symbol, 'SELL', atr*self.sl_atr_mult, atr*self.tp_atr_mult, 'RSI reversal sell')
        return None