import pandas as pd
import numpy as np

def calculate_statistics(trade_df: pd.DataFrame, initial_balance=10000):
    """trade_df must have columns: pnl, date, strategy"""
    if trade_df.empty:
        return {}
    total_trades = len(trade_df)
    wins = trade_df[trade_df['pnl'] > 0]
    win_rate = len(wins) / total_trades if total_trades else 0
    avg_win = wins['pnl'].mean() if len(wins) else 0
    avg_loss = trade_df[trade_df['pnl'] <= 0]['pnl'].mean() if total_trades > len(wins) else 0
    profit_factor = wins['pnl'].sum() / abs(trade_df[trade_df['pnl'] < 0]['pnl'].sum()) if len(trade_df[trade_df['pnl'] < 0]) else np.inf
    cumulative = trade_df['pnl'].cumsum() + initial_balance
    daily_returns = cumulative.resample('D').last().pct_change().dropna()
    sharpe = daily_returns.mean() / daily_returns.std() * np.sqrt(252) if len(daily_returns) > 1 else 0
    max_drawdown = (cumulative.cummax() - cumulative).max()
    return {
        'total_trades': total_trades,
        'win_rate': win_rate,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'sharpe': sharpe,
        'max_drawdown': max_drawdown
    }