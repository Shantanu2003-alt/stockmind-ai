import time
import pandas as pd
import yfinance as yf

def _clean(frame):
    frame = frame.dropna(subset=["Close"])
    frame = frame[(frame["Close"] > 0) & ~frame.index.duplicated()].sort_index().copy()
    if getattr(frame.index, "tz", None) is not None:
        frame.index = frame.index.tz_localize(None)
    return frame

def get_price_history(ticker, period="5y"):
    for attempt in range(3):
        try:
            frame = yf.Ticker(ticker).history(period=period, interval="1d", auto_adjust=True)
            if not frame.empty:
                break
        except Exception:
            if attempt == 2:
                raise
        time.sleep(attempt + 1)
    if frame is None or frame.empty:
        raise ValueError(f"No price data returned for {ticker}.")
    return _clean(frame)

def get_many(tickers, period="2y"):
    """Batch download. Tickers with no data are left out."""
    data = yf.download(tickers, period=period, auto_adjust=True, group_by="ticker", progress=False, threads=True)
    out = {}
    for t in tickers:
        try:
            frame = _clean(data[t])
            if not frame.empty:
                out[t] = frame
        except KeyError:
            pass
    return out
