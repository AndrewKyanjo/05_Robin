import pandas as pd
from datetime import datetime
from typing import Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class OHLCVProcessor:
    """Converts raw ticks into OHLCV bars for multiple symbols and timeframes."""

    def __init__(self, symbols, timeframe: str = "M5"):
        self.symbols = symbols
        self.timeframe = timeframe
        self.timeframe_minutes = self._timeframe_to_minutes(timeframe)
        # Internal storage: dict[symbol] -> pd.DataFrame with columns [time, open, high, low, close, volume]
        self.bars: Dict[str, pd.DataFrame] = {sym: pd.DataFrame(columns=['time','open','high','low','close','volume']) for sym in symbols}
        self.last_candle_time: Dict[str, datetime] = {sym: None for sym in symbols}

    def update_tick(self, symbol: str, tick) -> Optional[pd.DataFrame]:
        """Process an incoming tick. Returns complete candle DataFrame if new candle formed, else None."""
        if symbol not in self.bars:
            return None
        now = tick.time  # timestamp in seconds
        if now == 0:
            return None
        dt = datetime.fromtimestamp(now)
        candle_start = self._candle_start(dt)
        df = self.bars[symbol]

        if self.last_candle_time[symbol] != candle_start:
            # New candle: save previous candle if exists
            new_candle = None
            if not df.empty:
                # finalise previous candle row
                prev_candle = df.iloc[-1].copy()
                prev_candle['time'] = self.last_candle_time[symbol]
                # If we want to emit the completed candle, we'll return it
                new_candle = prev_candle
                # Start a new candle
            # Create new row
            new_row = {
                'time': candle_start,
                'open': tick.bid,
                'high': tick.bid,
                'low': tick.bid,
                'close': tick.bid,
                'volume': 0
            }
            self.bars[symbol] = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            self.last_candle_time[symbol] = candle_start
            return new_candle
        else:
            # Update existing candle
            if not df.empty:
                last_idx = len(df)-1
                if tick.bid > df.at[last_idx, 'high']:
                    df.at[last_idx, 'high'] = tick.bid
                if tick.bid < df.at[last_idx, 'low']:
                    df.at[last_idx, 'low'] = tick.bid
                df.at[last_idx, 'close'] = tick.bid
                df.at[last_idx, 'volume'] += 1
            return None

    def _candle_start(self, dt: datetime) -> datetime:
        """Calculate the starting time of the current candle."""
        minute = (dt.minute // self.timeframe_minutes) * self.timeframe_minutes
        return dt.replace(minute=minute, second=0, microsecond=0)

    def _timeframe_to_minutes(self, tf: str) -> int:
        mapping = {'M1':1, 'M5':5, 'M15':15, 'M30':30, 'H1':60, 'H4':240, 'D1':1440}
        return mapping.get(tf, 5)

    def get_dataframe(self, symbol: str) -> pd.DataFrame:
        """Return the current OHLCV DataFrame for a symbol."""
        return self.bars.get(symbol, pd.DataFrame())