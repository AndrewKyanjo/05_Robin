import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime
from typing import Optional, Dict, List
import logging

logger = logging.getLogger(__name__)

class MT5Client:
    def __init__(self):
        self.connected = False

    def initialize(self, path=None) -> bool:
        if not mt5.initialize(path=path):
            logger.error(f"Init failed: {mt5.last_error()}")
            return False
        self.connected = True
        return True

    def login(self, account, password, server) -> bool:
        if not mt5.login(account, password=password, server=server):
            logger.error(f"Login failed: {mt5.last_error()}")
            return False
        logger.info(f"Logged in as {account}")
        return True

    def shutdown(self):
        mt5.shutdown()
        self.connected = False

    def get_account_info(self):
        return mt5.account_info() if self.connected else None

    def get_positions(self, symbol=None):
        if symbol:
            positions = mt5.positions_get(symbol=symbol)
        else:
            positions = mt5.positions_get()
        if positions is None:
            return pd.DataFrame()
        df = pd.DataFrame(list(positions), columns=positions[0]._asdict().keys())
        return df

    def get_historical_data(self, symbol, timeframe: str, start: datetime, end=None) -> pd.DataFrame:
        tf = self._timeframe_to_mt5(timeframe)
        if end is None:
            end = datetime.now()
        rates = mt5.copy_rates_range(symbol, tf, start, end)
        if rates is None:
            return pd.DataFrame()
        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        return df

    def get_tick(self, symbol):
        return mt5.symbol_info_tick(symbol)

    def place_order(self, symbol, order_type, volume, sl=0.0, tp=0.0, comment="") -> Optional[int]:
        tick = self.get_tick(symbol)
        if tick is None:
            return None
        if order_type.lower() == 'buy':
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": volume,
                "type": mt5.ORDER_TYPE_BUY,
                "price": tick.ask,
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
                "price": tick.bid,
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
            logger.error(f"Order failed: {result.comment}")
            return None
        logger.info(f"Order placed: ticket={result.order}, {order_type} {volume} {symbol}")
        return result.order

    def close_partial(self, ticket, volume) -> bool:
        """Close a portion of an existing position."""
        pos = mt5.positions_get(ticket=ticket)
        if not pos:
            return False
        pos = pos[0]
        symbol_info = mt5.symbol_info(pos.symbol)
        if not symbol_info:
            return False
        tick = self.get_tick(pos.symbol)
        if not tick:
            return False
        if pos.type == mt5.POSITION_TYPE_BUY:
            price = tick.bid
            close_type = mt5.ORDER_TYPE_SELL
        else:
            price = tick.ask
            close_type = mt5.ORDER_TYPE_BUY
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "position": ticket,
            "symbol": pos.symbol,
            "volume": min(volume, pos.volume),
            "type": close_type,
            "price": price,
            "deviation": 10,
            "magic": 123456,
            "comment": "partial_close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        result = mt5.order_send(request)
        if result.retcode == mt5.TRADE_RETCODE_DONE:
            logger.info(f"Partial close {volume} on {ticket}")
            return True
        logger.error(f"Partial close failed: {result.comment}")
        return False

    def modify_position(self, ticket, sl=None, tp=None):
        pos = mt5.positions_get(ticket=ticket)
        if not pos:
            return False
        pos = pos[0]
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "position": ticket,
            "sl": sl if sl else pos.sl,
            "tp": tp if tp else pos.tp,
        }
        result = mt5.order_send(request)
        return result.retcode == mt5.TRADE_RETCODE_DONE

    def get_symbol_info(self, symbol):
        return mt5.symbol_info(symbol)

    def _timeframe_to_mt5(self, timeframe: str) -> int:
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