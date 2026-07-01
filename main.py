import sys, time, queue, logging
from logging.handlers import RotatingFileHandler
from config.settings import Config
from src.api.broker_client import MT5Client
from src.api.data_stream import LiveDataStream
from src.data.processor import MultiTimeframeProcessor
from src.strategies import (EmaCrossStrategy, RsiReversalStrategy, MacdDivergenceStrategy,
                            BollingerBreakoutStrategy, SRBreakoutStrategy)
from src.market.regime_detector import detect_regime, MarketRegime
from src.market.news_filter import NewsFilter
from src.market.session_filter import SessionFilter
from src.market.correlation_manager import CorrelationManager
from src.risk.risk_manager import RiskManager
from src.execution.order_handler import OrderHandler
from src.execution.trade_manager import TradeManager
from src.voting.signal_voter import SignalVoter

# ... logging setup ...

def main():
    Config.validate()
    client = MT5Client()
    if not client.initialize() or not client.login(Config.MT5_ACCOUNT, Config.MT5_PASSWORD, Config.MT5_SERVER):
        sys.exit(1)

    processor = MultiTimeframeProcessor(Config.SYMBOLS, Config.PRIMARY_TIMEFRAME, Config.HIGHER_TIMEFRAMES)
    # initialize strategies per symbol
    strategies = []
    weights = {
        'ema_cross': 2,
        'rsi_reversal': 1,
        'macd_divergence': 1,
        'bollinger_breakout': 2,
        'sr_breakout': 3,
    }
    for sym in Config.SYMBOLS:
        strategies.append(EmaCrossStrategy(sym))
        strategies.append(RsiReversalStrategy(sym))
        strategies.append(MacdDivergenceStrategy(sym))
        strategies.append(BollingerBreakoutStrategy(sym))
        strategies.append(SRBreakoutStrategy(sym))

    voter = SignalVoter(weights, Config.VOTE_THRESHOLD)
    risk_mgr = RiskManager(client, Config)
    order_handler = OrderHandler(client, str(Config.DB_PATH), Config.TELEGRAM_BOT_TOKEN, Config.TELEGRAM_CHAT_ID)
    trade_mgr = TradeManager(client, Config, processor)
    news_filter = NewsFilter(Config.SYMBOLS, Config.NEWS_QUIET_MINUTES) if Config.NEWS_FILTER else None
    session_filter = SessionFilter(Config.TRADE_SESSIONS) if Config.SESSION_FILTER else None

    # warm up historical data for higher timeframes
    # ...
    stream = LiveDataStream(client, Config.SYMBOLS, tick_queue)
    stream.start()

    while True:
        heartbeat()
        # process ticks
        while not tick_queue.empty():
            symbol, tick = tick_queue.get_nowait()
            completed = processor.update_tick(symbol, tick)
            # on new primary timeframe candle
            if completed.get(Config.PRIMARY_TIMEFRAME) is not None:
                # run all strategies for that symbol
                signals = []
                for strat in strategies:
                    if strat.symbol != symbol:
                        continue
                    # set multi-tf data
                    multi = {tf: processor.get_dataframe(symbol, tf) for tf in processor.timeframes}
                    strat.set_data(multi)
                    sig = strat.generate_signal()
                    if sig:
                        signals.append(sig)
                # vote
                final_signal = voter.vote(symbol, signals)
                if final_signal:
                    # filters
                    if session_filter and not session_filter.is_trading_allowed():
                        continue
                    if news_filter and not news_filter.is_quiet():
                        continue
                    # ML filter (optional)
                    # ...
                    approved = risk_mgr.approve_signal(final_signal, client.get_positions().to_dict('records'), {})
                    if approved:
                        order_handler.execute_order(approved)
        # trade management every second
        trade_mgr.manage_open_positions()
        time.sleep(0.1)