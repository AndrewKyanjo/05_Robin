from typing import List, Dict
from src.strategies.base_strategy import Signal

class SignalVoter:
    def __init__(self, strategy_weights: Dict[str, int], vote_threshold=3):
        """
        strategy_weights: e.g. {'ema_cross': 2, 'rsi_reversal': 1, ...}
        vote_threshold: absolute score needed to act.
        """
        self.weights = strategy_weights
        self.threshold = vote_threshold

    def vote(self, symbol: str, signals: List[Signal]) -> Signal:
        """Combine signals into one final signal if threshold crossed."""
        score = 0
        direction = None
        comment_parts = []
        for sig in signals:
            weight = self.weights.get(sig.strategy_name, 1)
            if sig.direction == 'BUY':
                score += weight
            else:
                score -= weight
            comment_parts.append(f"{sig.strategy_name}:{sig.direction}")
        if abs(score) >= self.threshold:
            final_dir = 'BUY' if score > 0 else 'SELL'
            # Determine stop/target from combined average? For simplicity, take from first signal or average
            avg_sl = sum(s.sl_points for s in signals) / len(signals)
            avg_tp = sum(s.tp_points for s in signals) / len(signals)
            return Signal(symbol, final_dir, avg_sl, avg_tp, f"voted:{','.join(comment_parts)}")
        return None