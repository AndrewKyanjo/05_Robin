import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import logging

logger = logging.getLogger(__name__)

class MT5Client:
    """Singleton wrapper around MetaTrader5 connection."""

    def __init__(self):
        self.connected = False

    def initialize(self, path: str = None) -> bool:
        """Initialize MT5 terminal connection."""
        if not mt5.initialize(path=path):
            logger.error(f"initialize() failed, error code = {mt5.last_error()}")
            self.connected = False
            return False
        self.connected = True
        return True

    def login(self, account: int, password: str, server: str) -> bool:
        """Log in to trading account."""
        if not self.connected:
            logger.error("MT5 not initialized")
            return False
        authorized = mt5.login(account, password=password, server=server)
        if not authorized:
            logger.error(f"Login failed, error code = {mt5.last_error()}")
            return False
        logger.info(f"Logged in as {account} on {server}")
        return True

    def shutdown(self):
        """Shutdown MT5 connection."""
        mt5.shutdown()
        self.connected = False

    def get_account_info(self):
        """Return current account info."""
        if not self.connected:
            return None
        return mt5.account_info()

    def get_positions(self, symbol: str = None) -> pd.DataFrame:
        """Fetch open positions as DataFrame."""
        if symbol:
            positions = mt5.positions_get(symbol=symbol)
        else:
            positions = mt5.positions_get()
        if positions is None:
            return pd.DataFrame()
        df = pd.DataFrame(list(positions), columns=positions[0]._asdict().keys())
        return df

    def get_historical_data(
        self, symbol: str, timeframe: int, start: datetime, end: datetime = None
    ) -> pd.DataFrame:
        """Download historical rates."""
        if end is None:
            end = datetime.now()
        rates = mt5.copy_rates_range(symbol, timeframe, start, end)
        if rates is None:
            logger.error(f"Failed to get rates for {symbol}, error: {mt5.last_error()}")
            return pd.DataFrame()
        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        return df

    def get_tick(self, symbol: str) -> Optional[mt5.Tick]:
        """Get latest tick for a symbol."""
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            logger.debug(f"Failed to get tick for {symbol}")
        return tick

    def place_order(
        self,
        symbol: str,
        order_type: str,  # 'buy' or 'sell'
        volume: float,
        sl: float = 0.0,
        tp: float = 0.0,
        comment: str = "forex_bot",
    ) -> Optional[int]:
        """Send a market order. Returns ticket number if successful."""
        if order_type.lower() == 'buy':
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": volume,
                "type": mt5.ORDER_TYPE_BUY,
                "price": mt5.symbol_info_tick(symbol).ask,
                "sl": sl,
                "tp": tp,
                "deviation": 10,
                "magic": 123456,
                "comment": comment,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
        else:
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": volume,
                "type": mt5.ORDER_TYPE_SELL,
                "price": mt5.symbol_info_tick(symbol).bid,
                "sl": sl,
                "tp": tp,
                "deviation": 10,
                "magic": 123456,
                "comment": comment,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }

        result = mt5.order_send(request)
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"Order failed: {result.comment}, retcode={result.retcode}")
            return None
        logger.info(f"Order placed: ticket={result.order}, volume={volume}, sl={sl}, tp={tp}")
        return result.order

    def get_symbol_info(self, symbol: str):
        """Get symbol info."""
        return mt5.symbol_info(symbol)

    def _timeframe_to_mt5(self, timeframe: str) -> int:
        """Convert string timeframe to MT5 constant."""
        mapping = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
        }
        return mapping.get(timeframe, mt5.TIMEFRAME_M5)