from datetime import datetime, time, timedelta

class SessionFilter:
    SESSIONS = {
        'Sydney': (time(21,0), time(6,0)),   # times in UTC
        'Tokyo': (time(0,0), time(9,0)),
        'London': (time(8,0), time(17,0)),
        'NewYork': (time(13,0), time(22,0)),
    }

    def __init__(self, active_sessions=None):
        self.active = active_sessions or ['London', 'NewYork']

    def is_trading_allowed(self) -> bool:
        now = datetime.utcnow().time()
        weekday = datetime.utcnow().weekday()
        if weekday >= 5:   # weekend
            return False
        for session_name in self.active:
            start, end = self.SESSIONS[session_name]
            if start <= end:
                if start <= now <= end:
                    return True
            else:   # overnight session
                if now >= start or now <= end:
                    return True
        return False