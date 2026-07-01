import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    MT5_ACCOUNT = int(os.getenv("MT5_ACCOUNT", 0))
    MT5_PASSWORD = os.getenv("MT5_PASSWORD", "")
    MT5_SERVER = os.getenv("MT5_SERVER", "")

    SYMBOLS = [s.strip() for s in os.getenv("SYMBOLS", "EURUSD").split(",") if s.strip()]
    PRIMARY_TIMEFRAME = os.getenv("PRIMARY_TIMEFRAME", "M5")
    HIGHER_TIMEFRAMES = [t.strip() for t in os.getenv("HIGHER_TIMEFRAMES", "M15,H1").split(",") if t.strip()]

    RISK_PER_TRADE = float(os.getenv("RISK_PER_TRADE", 0.02))
    MAX_DAILY_DRAWDOWN = float(os.getenv("MAX_DAILY_DRAWDOWN", 0.05))
    MAX_SPREAD_POINTS = int(os.getenv("MAX_SPREAD_POINTS", 30))
    MAX_OPEN_TRADES = int(os.getenv("MAX_OPEN_TRADES", 5))
    MAX_CORRELATED_EXPOSURE = float(os.getenv("MAX_CORRELATED_EXPOSURE", 0.06))

    VOTE_THRESHOLD = int(os.getenv("VOTE_THRESHOLD", 3))

    SESSION_FILTER = os.getenv("SESSION_FILTER", "true").lower() == "true"
    TRADE_SESSIONS = [s.strip() for s in os.getenv("TRADE_SESSIONS", "London,NewYork").split(",") if s.strip()]

    NEWS_FILTER = os.getenv("NEWS_FILTER", "true").lower() == "true"
    NEWS_QUIET_MINUTES = int(os.getenv("NEWS_QUIET_MINUTES", 30))

    TRAILING_STOP_ATR_MULT = float(os.getenv("TRAILING_STOP_ATR_MULT", 1.5))
    BREAKEVEN_AFTER_PIPS = float(os.getenv("BREAKEVEN_AFTER_PIPS", 20))
    PARTIAL_CLOSE_PERCENT = float(os.getenv("PARTIAL_CLOSE_PERCENT", 0.5))
    PARTIAL_CLOSE_AFTER_PIPS = float(os.getenv("PARTIAL_CLOSE_AFTER_PIPS", 40))

    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

    LOG_DIR = Path(os.getenv("LOG_DIR", "logs"))
    DB_PATH = Path(os.getenv("DB_PATH", "data/trades.db"))
    HEARTBEAT_FILE = Path("logs/heartbeat.txt")

    @classmethod
    def validate(cls):
        if not cls.MT5_ACCOUNT or not cls.MT5_PASSWORD or not cls.MT5_SERVER:
            raise ValueError("MT5 credentials missing")
        if not cls.SYMBOLS:
            raise ValueError("No symbols")
        return True