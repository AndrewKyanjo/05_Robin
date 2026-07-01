import pandas as pd
from datetime import datetime
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)

class MultiTimeframeProcessor:
    """Manages OHLCV bars for multiple timeframes per symbol."""

    def __init__(self, symbols, primary_tf="M5", higher_tfs=["M15","H1"]):
        self.symbols = symbols
        self.timeframes = [primary_tf] + higher_tfs
        self.timeframe_minutes = {tf: self._tf_minutes(tf) for tf in self.timeframes}
        # Storage: dict[symbol][tf] = DataFrame
        self.bars: Dict[str, Dict[str, pd.DataFrame]] = {
            sym: {tf: pd.DataFrame(columns=['time','open','high','low','close','volume']) for tf in self.timeframes}
            for sym in symbols
        }
        self.last_candle_time: Dict[str, Dict[str, datetime]] = {
            sym: {tf: None for tf in self.timeframes} for sym in symbols
        }

    def update_tick(self, symbol, tick):
        """Process tick for all timeframes. Returns a dict of completed candles: {tf: candle_df or None}"""
        completed = {}
        for tf in self.timeframes:
            candle = self._update_single(symbol, tf, tick)
            completed[tf] = candle
        return completed

    def _update_single(self, symbol, tf, tick):
        minutes = self.timeframe_minutes[tf]
        now = tick.time
        if now == 0:
            return None
        dt = datetime.fromtimestamp(now)
        candle_start = dt.replace(minute=(dt.minute // minutes) * minutes, second=0, microsecond=0)

        df = self.bars[symbol][tf]
        last_start = self.last_candle_time[symbol][tf]

        if last_start != candle_start:
            # New candle
            prev = None
            if not df.empty:
                prev = df.iloc[-1].copy()
                prev['time'] = last_start
            new_row = {
                'time': candle_start,
                'open': tick.bid,
                'high': tick.bid,
                'low': tick.bid,
                'close': tick.bid,
                'volume': 0
            }
            self.bars[symbol][tf] = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            self.last_candle_time[symbol][tf] = candle_start
            return prev
        else:
            # Update current
            if not df.empty:
                last_idx = len(df)-1
                if tick.bid > df.at[last_idx, 'high']:
                    df.at[last_idx, 'high'] = tick.bid
                if tick.bid < df.at[last_idx, 'low']:
                    df.at[last_idx, 'low'] = tick.bid
                df.at[last_idx, 'close'] = tick.bid
                df.at[last_idx, 'volume'] += 1
            return None

    def get_dataframe(self, symbol, tf):
        return self.bars[symbol].get(tf, pd.DataFrame())

    def _tf_minutes(self, tf):
        mapping = {'M1':1,'M5':5,'M15':15,'M30':30,'H1':60,'H4':240,'D1':1440}
        return mapping.get(tf, 5)