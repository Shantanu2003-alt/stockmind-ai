import yfinance as yf
import pandas as pd

def get_price_history(ticker: str, period: str = "1y") -> pd.DataFrame:
    """Fetch daily adjusted historical prices for a Yahoo Finance ticker."""
    instrument = yf.Ticker(ticker)
    frame = instrument.history(
        period=period,
        interval="1d",
        auto_adjust=True,
        actions=True,
    )
    if frame is None or frame.empty:
        raise ValueError(f"No historical price data returned for {ticker}.")
    frame = frame.copy()
    frame.index = pd.to_datetime(frame.index)
    if getattr(frame.index, "tz", None) is not None:
        frame.index = frame.index.tz_localize(None)
    required = ["Open", "High", "Low", "Close", "Volume"]
    missing = [column for column in required if column not in frame.columns]
    if missing:
        raise ValueError(f"Missing expected market-data columns: {', '.join(missing)}")
    frame = frame.dropna(subset=["Close"])
    return frame

def get_stock_info(ticker: str) -> dict:
    """Fetch basic company metadata. This can fail independently of price history."""
    try:
        info = yf.Ticker(ticker).get_info()
        return info if isinstance(info, dict) else {}
    except Exception:
        return {}
