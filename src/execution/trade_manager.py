import logging
import MetaTrader5 as mt5
from src.api.broker_client import MT5Client
from src.data.processor import MultiTimeframeProcessor

logger = logging.getLogger(__name__)

class TradeManager:
    def __init__(self, client: MT5Client, config, processor: MultiTimeframeProcessor):
        self.client = client
        self.config = config
        self.processor = processor

    def manage_open_positions(self):
        positions = self.client.get_positions()
        for _, pos in positions.iterrows():
            self._manage_single(pos)

    def _manage_single(self, pos):
        symbol = pos.symbol
        ticket = pos.ticket
        # Get current ATR for trailing calculation
        df = self.processor.get_dataframe(symbol, self.config.PRIMARY_TIMEFRAME)
        if df.empty:
            return
        from src.market.regime_detector import atr
        atr_val = atr(df, 14).iloc[-1] if len(df) > 14 else 0.0001
        current_price = self.client.get_tick(symbol)
        if not current_price:
            return
        if pos.type == mt5.POSITION_TYPE_BUY:
            profit_pips = (current_price.bid - pos.price_open) / (self.client.get_symbol_info(symbol).point * 10)
            # Breakeven
            if profit_pips >= self.config.BREAKEVEN_AFTER_PIPS and pos.sl < pos.price_open:
                new_sl = pos.price_open + 1 * self.client.get_symbol_info(symbol).point
                self.client.modify_position(ticket, sl=new_sl)
                logger.info(f"Moving SL to breakeven + 1 for {ticket}")
            # Trailing stop
            trail_distance = self.config.TRAILING_STOP_ATR_MULT * atr_val
            new_sl = current_price.bid - trail_distance
            if new_sl > pos.sl:
                self.client.modify_position(ticket, sl=new_sl)
                logger.info(f"Trailing stop updated to {new_sl} for {ticket}")
            # Partial close
            if profit_pips >= self.config.PARTIAL_CLOSE_AFTER_PIPS and pos.volume > self.client.get_symbol_info(symbol).volume_min:
                # close half of current volume
                close_vol = round(pos.volume * self.config.PARTIAL_CLOSE_PERCENT, 2)
                if close_vol >= self.client.get_symbol_info(symbol).volume_min:
                    self.client.close_partial(ticket, close_vol)
                    logger.info(f"Partial close of {close_vol} on {ticket}")
        else:  # SELL
            profit_pips = (pos.price_open - current_price.ask) / (self.client.get_symbol_info(symbol).point * 10)
            if profit_pips >= self.config.BREAKEVEN_AFTER_PIPS and (pos.sl > pos.price_open or pos.sl == 0):
                new_sl = pos.price_open - 1 * self.client.get_symbol_info(symbol).point
                self.client.modify_position(ticket, sl=new_sl)
            trail_distance = self.config.TRAILING_STOP_ATR_MULT * atr_val
            new_sl = current_price.ask + trail_distance
            if new_sl < pos.sl or pos.sl == 0:
                self.client.modify_position(ticket, sl=new_sl)
            if profit_pips >= self.config.PARTIAL_CLOSE_AFTER_PIPS and pos.volume > self.client.get_symbol_info(symbol).volume_min:
                close_vol = round(pos.volume * self.config.PARTIAL_CLOSE_PERCENT, 2)
                if close_vol >= self.client.get_symbol_info(symbol).volume_min:
                    self.client.close_partial(ticket, close_vol)