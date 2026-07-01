import pandas as pd
import numpy as np
from collections import deque
from datetime import datetime

class BacktestEngine:
    def __init__(self, initial_balance=10000, spread_pips=1.0, commission_per_lot=7.0, slippage_points=5):
        self.balance = initial_balance
        self.equity = initial_balance
        self.spread = spread_pips * 0.0001
        self.commission = commission_per_lot
        self.slippage = slippage_points * 0.00001
        self.trades = []  # list of dicts
        self.open_positions = []

    def run(self, df: pd.DataFrame, strategy, risk_manager, voter, trade_manager=None):
        """df must have datetime index and OHLCV columns."""
        for i in range(1, len(df)):
            candle = df.iloc[i]
            # update strategy with up to current candle (multi-timeframe not supported here)
            strategy.on_data(df.iloc[:i+1])
            signal = strategy.generate_signal()
            if signal:
                # risk check (simplified)
                if not self._risk_ok(signal, candle):
                    continue
                self._execute_market_order(signal, candle, i)
            # trade management (if implemented) would run here using candle

    def _risk_ok(self, signal, candle):
        # dummy approval, always true for backtesting; we could incorporate risk manager
        return True

    def _execute_market_order(self, signal, candle, idx):
        if signal.direction == 'BUY':
            entry = candle['close'] + self.spread/2 + self.slippage
        else:
            entry = candle['close'] - self.spread/2 - self.slippage
        sl = entry - signal.sl_points * 0.0001 if signal.direction == 'BUY' else entry + signal.sl_points * 0.0001
        tp = entry + signal.tp_points * 0.0001 if signal.direction == 'BUY' else entry - signal.tp_points * 0.0001
        trade = {
            'entry_idx': idx,
            'symbol': signal.symbol,
            'direction': signal.direction,
            'entry_price': entry,
            'sl': sl,
            'tp': tp,
            'volume': 0.1,  # fixed volume for simplicity
            'exit_idx': None,
            'exit_price': None,
            'pnl': 0.0,
            'closed': False
        }
        self.open_positions.append(trade)
        self._check_exits(candle, idx+1)

    def _check_exits(self, candle, current_idx):
        for pos in self.open_positions:
            if pos['closed']:
                continue
            if pos['direction'] == 'BUY':
                if candle['low'] <= pos['sl']:
                    pos['exit_price'] = pos['sl']
                    pos['exit_idx'] = current_idx
                    pos['closed'] = True
                elif candle['high'] >= pos['tp']:
                    pos['exit_price'] = pos['tp']
                    pos['exit_idx'] = current_idx
                    pos['closed'] = True
            else:
                if candle['high'] >= pos['sl']:
                    pos['exit_price'] = pos['sl']
                    pos['exit_idx'] = current_idx
                    pos['closed'] = True
                elif candle['low'] <= pos['tp']:
                    pos['exit_price'] = pos['tp']
                    pos['exit_idx'] = current_idx
                    pos['closed'] = True
        # calculate PnL for closed trades
        self.open_positions = [p for p in self.open_positions if not (p['closed'] and self._close_trade(p))]

    def _close_trade(self, pos):
        pnl = (pos['exit_price'] - pos['entry_price']) * 100000 * pos['volume'] if pos['direction']=='BUY' else (pos['entry_price'] - pos['exit_price']) * 100000 * pos['volume']
        pnl -= self.commission * pos['volume'] * 2  # round turn
        self.balance += pnl
        self.equity = self.balance
        self.trades.append(pos)
        return True