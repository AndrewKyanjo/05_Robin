import logging
from typing import Optional, Dict
from src.strategies.base_strategy import Signal
from src.api.broker_client import MT5Client
from src.market.correlation_manager import CorrelationManager
import MetaTrader5 as mt5

logger = logging.getLogger(__name__)

class RiskManager:
    def __init__(self, client: MT5Client, config):
        self.client = client
        self.risk_per_trade = config.RISK_PER_TRADE
        self.max_spread = config.MAX_SPREAD_POINTS / 10.0
        self.max_daily_drawdown = config.MAX_DAILY_DRAWDOWN
        self.max_open_trades = config.MAX_OPEN_TRADES
        self.max_corr_exposure = config.MAX_CORRELATED_EXPOSURE
        self.daily_start_balance = None
        self.corr_manager = CorrelationManager(config.SYMBOLS)
        self._init_balance()

    def _init_balance(self):
        account = self.client.get_account_info()
        if account:
            self.daily_start_balance = account.balance

    def approve_signal(self, signal: Signal, current_positions, df_dict) -> Optional[dict]:
        """Approve enriched order or None."""
        # 1. Symbol check
        symbol_info = self.client.get_symbol_info(signal.symbol)
        if not symbol_info or not symbol_info.visible:
            return None

        # 2. Spread check
        tick = self.client.get_tick(signal.symbol)
        if not tick:
            return None
        spread = (tick.ask - tick.bid) * 10**symbol_info.digits
        if spread > self.max_spread:
            return None

        # 3. Daily drawdown
        account = self.client.get_account_info()
        if account and self.daily_start_balance:
            pnl = account.balance - self.daily_start_balance
            if pnl < -self.daily_start_balance * self.max_daily_drawdown:
                logger.warning("Max daily drawdown reached")
                return None

        # 4. Max open trades
        if len(current_positions) >= self.max_open_trades:
            logger.info("Max open trades reached")
            return None

        # 5. Correlation exposure
        # update correlation data (ideally done once per candle)
        # here we'll just check existing exposure
        open_symbols = [p.symbol for p in current_positions]
        correlated_groups = self.corr_manager.get_correlated_groups()
        # find group for this signal's symbol
        relevant_group = []
        for group in correlated_groups:
            if signal.symbol in group:
                relevant_group = group
                break
        if relevant_group:
            total_exposure = sum([self._position_risk(p) for p in current_positions if p.symbol in relevant_group])
            # calculate new position risk
            risk_amount = account.balance * self.risk_per_trade
            if total_exposure + risk_amount > account.balance * self.max_corr_exposure:
                logger.info("Correlated exposure limit reached")
                return None

        # 6. Position sizing (unchanged)
        balance = account.balance if account else 10000
        risk_amount = balance * self.risk_per_trade
        point_value = symbol_info.trade_tick_value
        if point_value <= 0:
            return None
        volume = risk_amount / (signal.sl_points * point_value)
        volume_step = symbol_info.volume_step
        volume = max(symbol_info.volume_min, min(symbol_info.volume_max, round(volume / volume_step) * volume_step))

        # SL/TP prices
        if signal.direction == 'BUY':
            entry = tick.ask
            sl_price = entry - signal.sl_points * symbol_info.point
            tp_price = entry + signal.tp_points * symbol_info.point
        else:
            entry = tick.bid
            sl_price = entry + signal.sl_points * symbol_info.point
            tp_price = entry - signal.tp_points * symbol_info.point

        return {
            'symbol': signal.symbol,
            'direction': signal.direction,
            'volume': volume,
            'sl': sl_price,
            'tp': tp_price,
            'comment': signal.comment,
        }

    def _position_risk(self, pos) -> float:
        """Estimate current risk of an open position (pip value * stop distance)."""
        # Simplified: use unrealized pnl? Better to use original risk but we store it on open.
        # For now return 0 to skip correlation, will be improved.
        return 0