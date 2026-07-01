import json
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class NewsFilter:
    """Checks if there is high-impact news soon for any of the traded currencies."""

    def __init__(self, symbols, quiet_minutes=30, calendar_file="news_calendar.json"):
        self.symbols = symbols
        self.quiet_minutes = quiet_minutes
        self.events = self._load_calendar(calendar_file)

    def _load_calendar(self, path):
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except:
            logger.warning("No news calendar found, using empty.")
            return []

    def is_quiet(self) -> bool:
        """Return False if high-impact news within quiet_minutes for any relevant currency."""
        now = datetime.utcnow()
        for event in self.events:
            if event.get('impact') != 'High':
                continue
            event_time = datetime.fromisoformat(event['time'])
            delta = abs((event_time - now).total_seconds()) / 60
            if delta <= self.quiet_minutes:
                currencies = event.get('currencies', [])
                # check if any symbol contains a currency from the event
                for sym in self.symbols:
                    base = sym[:3]
                    quote = sym[3:6]
                    if base in currencies or quote in currencies:
                        return False
        return True