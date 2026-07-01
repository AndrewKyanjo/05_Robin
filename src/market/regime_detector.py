import pandas as pd
import numpy as np

class MarketRegime:
    TRENDING_UP = "trending_up"
    TRENDING_DOWN = "trending_down"
    RANGING = "ranging"
    VOLATILE = "volatile"

def true_range(df):
    high = df['high']
    low = df['low']
    close = df['close']
    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    return pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

def atr(df, period=14):
    tr = true_range(df)
    return tr.ewm(span=period, adjust=False).mean()

def adx(df, period=14):
    high = df['high']
    low = df['low']
    close = df['close']
    plus_dm = high.diff()
    minus_dm = low.diff().abs() * -1
    plus_dm[plus_dm < 0] = 0
    minus_dm[minus_dm > 0] = 0
    tr = true_range(df)
    atr_val = tr.ewm(span=period, adjust=False).mean()
    plus_di = 100 * (plus_dm.ewm(span=period, adjust=False).mean() / atr_val)
    minus_di = 100 * (-minus_dm.ewm(span=period, adjust=False).mean() / atr_val)
    dx = 100 * (abs(plus_di - minus_di) / (plus_di + minus_di))
    adx_val = dx.ewm(span=period, adjust=False).mean()
    return adx_val, plus_di, minus_di

def detect_regime(df, adx_threshold=25):
    """Determine regime based on ADX and price relative to moving average."""
    if len(df) < 50:
        return MarketRegime.RANGING
    adx_series, plus_di, minus_di = adx(df, 14)
    current_adx = adx_series.iloc[-1]
    # Trend direction
    ma50 = df['close'].rolling(50).mean()
    if len(ma50) < 1:
        return MarketRegime.RANGING
    price_vs_ma = df['close'].iloc[-1] - ma50.iloc[-1]
    if current_adx > adx_threshold:
        if price_vs_ma > 0:
            return MarketRegime.TRENDING_UP
        else:
            return MarketRegime.TRENDING_DOWN
    # Volatility check (ATR relative to price)
    atr_val = atr(df, 14).iloc[-1]
    avg_price = df['close'].mean()
    if atr_val / avg_price > 0.005:  # adjust based on instrument
        return MarketRegime.VOLATILE
    return MarketRegime.RANGING