import logging
from typing import Optional
from src.strategies.base_strategy import Signal
from src.api.broker_client import MT5Client
import MetaTrader5 as mt5

logger = logging.getLogger(__name__)

class RiskManager:
    """Validates signals, calculates position size, adds SL/TP."""

    def __init__(self, client: MT5Client, risk_per_trade: float, max_spread_points: float, max_daily_drawdown: float):
        self.client = client
        self.risk_per_trade = risk_per_trade
        self.max_spread = max_spread_points / 10.0  # convert points to pips (approx)
        self.max_drawdown = max_daily_drawdown
        self.daily_start_balance = None
        self._init_balance()

    def _init_balance(self):
        account = self.client.get_account_info()
        if account:
            self.daily_start_balance = account.balance

    def approve_signal(self, signal: Signal) -> Optional[dict]:
        """
        Approve and enrich a signal with position size, SL/TP levels.
        Returns order dict ready for execution, or None if rejected.
        """
        # 1. Check symbol tradable
        symbol_info = self.client.get_symbol_info(signal.symbol)
        if not symbol_info or not symbol_info.visible:
            logger.warning(f"Symbol {signal.symbol} not visible")
            return None

        # 2. Spread check
        tick = self.client.get_tick(signal.symbol)
        if not tick:
            return None
        spread = (tick.ask - tick.bid) * 10**symbol_info.digits  # in points
        if spread > self.max_spread:
            logger.info(f"Spread too high: {spread} > {self.max_spread}")
            return None

        # 3. Daily drawdown check
        account = self.client.get_account_info()
        if account and self.daily_start_balance:
            current_pnl = account.balance - self.daily_start_balance
            max_loss_allowed = self.daily_start_balance * self.max_drawdown
            if current_pnl < -max_loss_allowed:
                logger.warning("Max daily drawdown reached, no new trades")
                return None

        # 4. Calculate position size based on risk % of balance
        balance = account.balance if account else 10000
        risk_amount = balance * self.risk_per_trade

        # Pip value: for most pairs, 1 pip = 10 points. For simplicity, assume 10 points = 1 pip
        sl_points = signal.sl_points
        point_value = symbol_info.trade_tick_value  # value of one point change in account currency
        if point_value <= 0:
            logger.error("Point value zero")
            return None
        # Volume = risk_amount / (sl_points * point_value)
        volume = risk_amount / (sl_points * point_value)
        # Round to allowed step
        volume_step = symbol_info.volume_step
        volume = max(symbol_info.volume_min, min(symbol_info.volume_max, round(volume / volume_step) * volume_step))

        # 5. Calculate SL and TP prices
        if signal.direction == 'BUY':
            entry = tick.ask
            sl_price = entry - sl_points * symbol_info.point
            tp_price = entry + signal.tp_points * symbol_info.point
        else:
            entry = tick.bid
            sl_price = entry + sl_points * symbol_info.point
            tp_price = entry - signal.tp_points * symbol_info.point

        logger.info(f"Approved {signal.direction} {volume} {signal.symbol} SL={sl_price} TP={tp_price}")
        return {
            'symbol': signal.symbol,
            'direction': signal.direction,
            'volume': volume,
            'sl': sl_price,
            'tp': tp_price,
            'comment': signal.comment,
        }