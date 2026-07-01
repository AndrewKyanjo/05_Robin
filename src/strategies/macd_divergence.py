import pandas as pd
from .base_strategy import BaseStrategy, Signal

class MacdDivergenceStrategy(BaseStrategy):
    """MACD histogram divergence: divergence between price and MACD histogram peaks/troughs."""

    def __init__(self, symbol, fast=12, slow=26, signal=9, lookback=20, sl_atr_mult=2, tp_atr_mult=4):
        super().__init__(symbol, locals())
        self.fast = fast
        self.slow = slow
        self.signal = signal
        self.lookback = lookback
        self.sl_atr_mult = sl_atr_mult
        self.tp_atr_mult = tp_atr_mult

    def generate_signal(self) -> Signal:
        if len(self.df) < self.lookback + self.slow + self.signal:
            return None
        df = self.df.copy()
        ema_fast = df['close'].ewm(span=self.fast).mean()
        ema_slow = df['close'].ewm(span=self.slow).mean()
        df['macd'] = ema_fast - ema_slow
        df['signal'] = df['macd'].ewm(span=self.signal).mean()
        df['hist'] = df['macd'] - df['signal']

        # Find recent swing lows and highs in price and histogram
        atr = (df['high'] - df['low']).rolling(14).mean().iloc[-1] or 0.0001

        # Bearish divergence: price makes higher high, histogram makes lower high
        # We'll look for last two peaks within lookback
        # Simplified: compare highest high with previous highest high, and histogram peak
        window = df.iloc[-self.lookback:]
        price_highs = window['high']
        hist_vals = window['hist']

        # Find last two peaks (simplistic)
        if len(price_highs) < 5:
            return None
        # Simple check: if current price near recent high but histogram lower
        last_high_idx = price_highs.idxmax()
        last_high = price_highs.max()
        prev_highs = price_highs[:last_high_idx]
        if prev_highs.empty:
            return None
        prev_high = prev_highs.max()
        curr_hist = hist_vals.iloc[-1]
        # bearish divergence
        if last_high > prev_high and curr_hist < hist_vals.loc[prev_highs.idxmax()] and df['close'].iloc[-1] < df['ema'].iloc[-1] if 'ema' in df else True:
            return Signal(self.symbol, 'SELL', atr*self.sl_atr_mult, atr*self.tp_atr_mult, 'MACD bear div')
        # bullish divergence: price lower low, histogram higher low
        last_low_idx = window['low'].idxmin()
        last_low = window['low'].min()
        prev_lows = window['low'][:last_low_idx]
        if prev_lows.empty:
            return None
        prev_low = prev_lows.min()
        if last_low < prev_low and hist_vals.iloc[-1] > hist_vals.loc[prev_lows.idxmin()]:
            return Signal(self.symbol, 'BUY', atr*self.sl_atr_mult, atr*self.tp_atr_mult, 'MACD bull div')
        return None