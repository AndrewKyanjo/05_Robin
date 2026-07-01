import sys
import time
import queue
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import MetaTrader5 as mt5

from config.settings import Config
from src.api.broker_client import MT5Client
from src.api.data_stream import LiveDataStream
from src.data.processor import OHLCVProcessor
from src.strategies import (
    EmaCrossStrategy,
    RsiReversalStrategy,
    MacdDivergenceStrategy,
    BollingerBreakoutStrategy,
    SRBreakoutStrategy,
)
from src.risk.risk_manager import RiskManager
from src.execution.order_handler import OrderHandler

# Setup logging
log_dir = Config.LOG_DIR
log_dir.mkdir(exist_ok=True)
logger = logging.getLogger()
logger.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
file_handler = RotatingFileHandler(log_dir / "bot.log", maxBytes=5*1024*1024, backupCount=5)
file_handler.setFormatter(formatter)
stream_handler = logging.StreamHandler(sys.stdout)
stream_handler.setFormatter(formatter)
logger.addHandler(file_handler)
logger.addHandler(stream_handler)

def heartbeat():
    """Write current timestamp to heartbeat file."""
    Config.HEARTBEAT_FILE.parent.mkdir(exist_ok=True)
    Config.HEARTBEAT_FILE.write_text(str(time.time()))

def main():
    # Validate config
    Config.validate()

    # Initialize MT5 client
    client = MT5Client()
    if not client.initialize():
        logger.critical("MT5 init failed")
        sys.exit(1)

    if not client.login(Config.MT5_ACCOUNT, Config.MT5_PASSWORD, Config.MT5_SERVER):
        logger.critical("MT5 login failed")
        sys.exit(1)

    # Data ingestion
    tick_queue = queue.Queue()
    stream = LiveDataStream(client, Config.SYMBOLS, tick_queue)
    stream.start()

    # OHLCV processor
    processor = OHLCVProcessor(Config.SYMBOLS, Config.TIMEFRAME)

    # Initialize strategies (assign one per symbol, or multiple)
    strategies = []
    for sym in Config.SYMBOLS:
        strategies.append(EmaCrossStrategy(sym, fast=9, slow=21))
        strategies.append(RsiReversalStrategy(sym))
        strategies.append(BollingerBreakoutStrategy(sym))
        # You can add others and use a signal combiner

    # Risk & Execution
    risk_mgr = RiskManager(client, Config.RISK_PER_TRADE, Config.MAX_SPREAD_POINTS, Config.MAX_DAILY_DRAWDOWN)
    order_handler = OrderHandler(client, str(Config.DB_PATH), Config.TELEGRAM_BOT_TOKEN, Config.TELEGRAM_CHAT_ID)

    logger.info("Bot started. Trading symbols: %s", Config.SYMBOLS)

    try:
        while True:
            heartbeat()
            # Process ticks
            while not tick_queue.empty():
                symbol, tick = tick_queue.get_nowait()
                completed_candle = processor.update_tick(symbol, tick)
                if completed_candle is not None:
                    logger.debug(f"New candle for {symbol}")
                    # Send updated data to strategies that match symbol
                    df = processor.get_dataframe(symbol)
                    for strat in strategies:
                        if strat.symbol == symbol:
                            strat.on_data(df)
                            signal = strat.generate_signal()
                            if signal:
                                approved = risk_mgr.approve_signal(signal)
                                if approved:
                                    order_handler.execute_order(approved)

            # Optional: monitor existing positions, trailing stops, etc.
            time.sleep(0.05)
    except KeyboardInterrupt:
        logger.info("Shutdown signal received")
    finally:
        stream.stop()
        client.shutdown()
        logger.info("Bot stopped")

if __name__ == "__main__":
    main()