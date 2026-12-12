import numpy as np
import pandas as pd
from stockmind.indicators import add_indicators, calculate_return_summary

def sample_data(start=100, end=180):
    dates = pd.date_range("2023-01-01", periods=300, freq="B")
    close = np.linspace(start, end, 300)
    return pd.DataFrame({"Open": close, "High": close, "Low": close, "Close": close, "Volume": 1_000_000}, index=dates)

def test_indicators_and_returns():
    frame = add_indicators(sample_data())
    assert frame["SMA_200"].notna().iloc[-1]
    assert calculate_return_summary(frame)["7 trading sessions"] > 0
