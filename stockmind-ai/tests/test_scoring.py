from stockmind.indicators import add_indicators
from stockmind.scoring import calculate_stock_score
from stockmind.universe import NIFTY50
from tests.test_indicators import sample_data

def test_uptrend_beats_downtrend():
    up = calculate_stock_score(add_indicators(sample_data(100, 180)))["score"]
    down = calculate_stock_score(add_indicators(sample_data(180, 100)))["score"]
    assert 0 <= down < up <= 100

def test_nifty50_fallback_has_50():
    assert len(set(NIFTY50)) == 50
