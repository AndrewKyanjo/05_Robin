import sqlite3
import json
from datetime import datetime
import logging
from typing import Optional
import requests
from src.api.broker_client import MT5Client

logger = logging.getLogger(__name__)

class OrderHandler:
    """Executes orders and logs trades to a local database."""

    def __init__(self, client: MT5Client, db_path: str = "data/trades.db", telegram_token: str = "", chat_id: str = ""):
        self.client = client
        self.db_path = db_path
        self.telegram_token = telegram_token
        self.chat_id = chat_id
        self._init_db()

    def _init_db(self):
        import os
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute('''CREATE TABLE IF NOT EXISTS trades
             (id INTEGER PRIMARY KEY AUTOINCREMENT,
              ticket INTEGER,
              symbol TEXT,
              direction TEXT,
              volume REAL,
              entry_price REAL,
              sl REAL,
              tp REAL,
              open_time TIMESTAMP,
              close_time TIMESTAMP,
              profit REAL,
              comment TEXT)''')
        self.conn.commit()

    def execute_order(self, order: dict) -> Optional[int]:
        """Send order and log if successful."""
        ticket = self.client.place_order(
            symbol=order['symbol'],
            order_type=order['direction'],
            volume=order['volume'],
            sl=order['sl'],
            tp=order['tp'],
            comment=order.get('comment', '')
        )
        if ticket:
            # Log entry
            self.conn.execute("INSERT INTO trades (ticket, symbol, direction, volume, entry_price, sl, tp, open_time, comment) VALUES (?,?,?,?,?,?,?,?,?)",
                             (ticket, order['symbol'], order['direction'], order['volume'],
                              self._get_entry_price(order), order['sl'], order['tp'], datetime.now(), order.get('comment','')))
            self.conn.commit()
            self._send_telegram(f"Trade opened: {order['direction']} {order['volume']} {order['symbol']} @ {self._get_entry_price(order)}")
        return ticket

    def _get_entry_price(self, order: dict) -> float:
        """Get current price for the order direction."""
        tick = self.client.get_tick(order['symbol'])
        if tick:
            return tick.ask if order['direction']=='BUY' else tick.bid
        return 0.0

    def monitor_positions(self):
        """Update closed trades in DB (profit calculation)."""
        positions = self.client.get_positions()
        # For simplicity, we can check if a trade ticket is no longer open and mark closed.
        # Real implementation would fetch history. We'll skip for brevity.
        pass

    def _send_telegram(self, message: str):
        if not self.telegram_token or not self.chat_id:
            return
        url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
        try:
            requests.post(url, json={'chat_id': self.chat_id, 'text': message}, timeout=5)
        except Exception as e:
            logger.warning(f"Telegram send failed: {e}")