import pandas as pd
import numpy as np
from typing import Dict, List

class CorrelationManager:
    def __init__(self, symbols: List[str], lookback=100, threshold=0.7):
        self.symbols = symbols
        self.lookback = lookback
        self.threshold = threshold
        self.corr_matrix = None

    def update(self, price_data: Dict[str, pd.Series]):
        """price_data: dict symbol -> Series of close prices."""
        df = pd.DataFrame(price_data)
        if len(df) < 2:
            return
        self.corr_matrix = df.rolling(self.lookback).corr().iloc[-len(self.symbols):]
        # keep only latest correlation per pair
        self.corr_matrix = df.corr()

    def get_correlated_groups(self) -> List[List[str]]:
        """Return lists of symbols that are highly correlated."""
        if self.corr_matrix is None:
            return [[s] for s in self.symbols]
        groups = []
        visited = set()
        for sym in self.symbols:
            if sym in visited:
                continue
            group = [sym]
            visited.add(sym)
            for other in self.symbols:
                if other == sym or other in visited:
                    continue
                if self.corr_matrix.loc[sym, other] > self.threshold:
                    group.append(other)
                    visited.add(other)
            groups.append(group)
        return groups