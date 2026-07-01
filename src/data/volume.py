import pandas as pd
import numpy as np

def volume_spike(df: pd.DataFrame, factor=2.0, lookback=20):
    """Return True if last candle volume > factor * average of lookback."""
    if len(df) < lookback+1:
        return False
    avg = df['volume'].iloc[-lookback-1:-1].mean()
    return df['volume'].iloc[-1] > factor * avg

def volume_trend(df: pd.DataFrame, period=20):
    """Return +1 if volume rising, -1 falling, 0 flat."""
    if len(df) < period:
        return 0
    recent = df['volume'].iloc[-period:]
    slope = np.polyfit(range(period), recent, 1)[0]
    if slope > 0.02:
        return 1
    elif slope < -0.02:
        return -1
    return 0