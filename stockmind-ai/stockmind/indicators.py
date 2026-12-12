import numpy as np
import pandas as pd

def add_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of market data with commonly used technical indicators."""
    if data is None or data.empty:
        raise ValueError("Cannot calculate indicators on empty data.")

    df = data.copy()
    close = pd.to_numeric(df["Close"], errors="coerce")
    df["Daily_Return"] = close.pct_change() * 100

    for window in (20, 50, 200):
        df[f"SMA_{window}"] = close.rolling(window, min_periods=window).mean()

    delta = close.diff()
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)
    avg_gain = gains.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    avg_loss = losses.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    rsi = rsi.mask((avg_loss == 0) & (avg_gain > 0), 100)
    rsi = rsi.mask((avg_loss == 0) & (avg_gain == 0), 50)
    df["RSI"] = rsi

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    df["MACD"] = ema12 - ema26
    df["MACD_Signal"] = df["MACD"].ewm(span=9, adjust=False).mean()
    df["MACD_Histogram"] = df["MACD"] - df["MACD_Signal"]

    df["Volatility_20"] = df["Daily_Return"].rolling(20).std() * np.sqrt(252)
    df["High_52W"] = close.rolling(252, min_periods=20).max()
    df["Drawdown_52W"] = (close / df["High_52W"] - 1) * 100
    df["Volume_SMA_20"] = df["Volume"].rolling(20).mean()
    df["Volume_Ratio"] = df["Volume"] / df["Volume_SMA_20"].replace(0, np.nan)
    return df

def calculate_return_summary(data: pd.DataFrame) -> dict:
    """Returns over N trading sessions, not calendar days."""
    close = data["Close"].dropna()
    periods = {
        "7 trading sessions": 7,
        "30 trading sessions": 30,
        "90 trading sessions": 90,
        "180 trading sessions": 180,
        "1 year (252 sessions)": 252,
    }
    results = {}
    for label, sessions in periods.items():
        if len(close) > sessions:
            results[label] = float((close.iloc[-1] / close.iloc[-sessions - 1] - 1) * 100)
        else:
            results[label] = np.nan
    return results
