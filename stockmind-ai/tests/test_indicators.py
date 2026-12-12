import pandas as pd
import numpy as np
from stockmind.indicators import add_indicators, calculate_return_summary

def sample_data():
    dates = pd.date_range("2023-01-01", periods=300, freq="B")
    close = pd.Series(np.linspace(100, 180, len(dates)))
    return pd.DataFrame({
        "Open": close - 0.5,
        "High": close + 1,
        "Low": close - 1,
        "Close": close,
        "Volume": 10000,
    }, index=dates)

def test_indicators_add_expected_columns():
    result = add_indicators(sample_data())
    for column in ["Daily_Return", "SMA_20", "SMA_50", "SMA_200", "RSI", "MACD", "Volatility_20"]:
        assert column in result.columns

def test_return_summary_has_expected_keys():
    result = calculate_return_summary(sample_data())
    assert "7 trading sessions" in result
    assert "30 trading sessions" in result
    assert result["7 trading sessions"] > 0
