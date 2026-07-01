import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    # MT5
    MT5_ACCOUNT = int(os.getenv("MT5_ACCOUNT", 0))
    MT5_PASSWORD = os.getenv("MT5_PASSWORD", "")
    MT5_SERVER = os.getenv("MT5_SERVER", "")

    # Trading universe
    SYMBOLS = [s.strip() for s in os.getenv("SYMBOLS", "EURUSD").split(",") if s.strip()]
    TIMEFRAME = os.getenv("TIMEFRAME", "M5")

    # Risk
    RISK_PER_TRADE = float(os.getenv("RISK_PER_TRADE", 0.02))
    MAX_DAILY_DRAWDOWN = float(os.getenv("MAX_DAILY_DRAWDOWN", 0.05))
    MAX_SPREAD_POINTS = int(os.getenv("MAX_SPREAD_POINTS", 30))

    # Notifications
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

    # Paths
    LOG_DIR = Path(os.getenv("LOG_DIR", "logs"))
    DB_PATH = Path(os.getenv("DB_PATH", "data/trades.db"))
    HEARTBEAT_FILE = Path("logs/heartbeat.txt")

    @classmethod
    def validate(cls):
        if not cls.MT5_ACCOUNT or not cls.MT5_PASSWORD or not cls.MT5_SERVER:
            raise ValueError("MT5 credentials missing in .env")
        if not cls.SYMBOLS:
            raise ValueError("No trading symbols defined")
        return True