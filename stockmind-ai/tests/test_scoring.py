import pandas as pd
import numpy as np
from stockmind.indicators import add_indicators
from stockmind.scoring import calculate_stock_score

def test_score_is_between_zero_and_one_hundred():
    dates = pd.date_range("2023-01-01", periods=300, freq="B")
    close = pd.Series(np.linspace(100, 180, len(dates)))
    data = pd.DataFrame({
        "Open": close - 0.5,
        "High": close + 1,
        "Low": close - 1,
        "Close": close,
        "Volume": 10000,
    }, index=dates)
    result = calculate_stock_score(add_indicators(data))
    assert 0 <= result["score"] <= 100
    assert result["score_type"] == "experimental_technical_only"
