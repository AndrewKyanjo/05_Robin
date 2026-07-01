import pytest
from unittest.mock import MagicMock, patch
from src.risk.risk_manager import RiskManager
from src.strategies.base_strategy import Signal
import MetaTrader5 as mt5

@pytest.fixture
def mock_mt5_client():
    client = MagicMock()
    account = MagicMock(balance=10000)
    client.get_account_info.return_value = account
    symbol_info = MagicMock()
    symbol_info.visible = True
    symbol_info.trade_tick_value = 1.0
    symbol_info.point = 0.00001
    symbol_info.volume_step = 0.01
    symbol_info.volume_min = 0.01
    symbol_info.volume_max = 10.0
    symbol_info.digits = 5
    client.get_symbol_info.return_value = symbol_info
    tick = MagicMock(bid=1.10000, ask=1.10010)  # 10 points spread
    client.get_tick.return_value = tick
    return client

def test_approve_buy_signal(mock_mt5_client):
    rm = RiskManager(mock_mt5_client, risk_per_trade=0.02, max_spread_points=30, max_daily_drawdown=0.05)
    signal = Signal('EURUSD', 'BUY', sl_points=200, tp_points=400)
    order = rm.approve_signal(signal)
    assert order is not None
    assert order['direction'] == 'BUY'
    assert order['volume'] > 0
    assert order['sl'] < order['tp']  # for buy