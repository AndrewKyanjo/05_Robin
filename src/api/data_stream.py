import threading
import queue
import time
from typing import Dict, List
import logging
from .broker_client import MT5Client

logger = logging.getLogger(__name__)

class LiveDataStream:
    """Polls latest ticks for subscribed symbols and feeds them to a queue."""

    def __init__(self, client: MT5Client, symbols: List[str], tick_queue: queue.Queue):
        self.client = client
        self.symbols = symbols
        self.queue = tick_queue
        self.running = False
        self.thread = None
        self.sleep_interval = 0.1  # seconds

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        logger.info("Live data stream started")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("Live data stream stopped")

    def _run(self):
        while self.running:
            try:
                for symbol in self.symbols:
                    tick = self.client.get_tick(symbol)
                    if tick:
                        self.queue.put((symbol, tick))
                time.sleep(self.sleep_interval)
            except Exception as e:
                logger.exception(f"Data stream error: {e}")
                time.sleep(1)