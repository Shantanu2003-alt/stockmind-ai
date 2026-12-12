import numpy as np
import pandas as pd

def _clip_score(value):
    return float(np.clip(value, 0, 100))

def calculate_stock_score(frame: pd.DataFrame) -> dict:
    """
    Experimental technical-only score for the prototype.
    It is NOT the final hybrid investment-quality score.
    """
    if frame is None or frame.empty:
        raise ValueError("No data available for scoring.")

    row = frame.iloc[-1]
    close = float(row["Close"])

    # Momentum: blend recent and medium-term price returns.
    ret20 = frame["Close"].pct_change(20).iloc[-1] * 100 if len(frame) > 20 else np.nan
    ret60 = frame["Close"].pct_change(60).iloc[-1] * 100 if len(frame) > 60 else np.nan
    ret120 = frame["Close"].pct_change(120).iloc[-1] * 100 if len(frame) > 120 else np.nan

    valid_returns = [x for x in [ret20, ret60, ret120] if pd.notna(x)]
    momentum_raw = np.mean(valid_returns) if valid_returns else 0
    momentum = _clip_score(50 + momentum_raw * 2.0)

    # Trend: location relative to 20/50/200-session moving averages.
    trend_parts = []
    for key in ["SMA_20", "SMA_50", "SMA_200"]:
        value = row.get(key)
        if pd.notna(value) and value != 0:
            trend_parts.append(100 if close > value else 0)
    trend = float(np.mean(trend_parts)) if trend_parts else 50.0

    # RSI: avoid rewarding extreme overbought or oversold readings.
    rsi = row.get("RSI", np.nan)
    if pd.isna(rsi):
        rsi_score = 50.0
    elif 45 <= rsi <= 65:
        rsi_score = 90.0
    elif 35 <= rsi < 45 or 65 < rsi <= 75:
        rsi_score = 70.0
    elif 30 <= rsi < 35 or 75 < rsi <= 80:
        rsi_score = 45.0
    else:
        rsi_score = 25.0

    # Risk: lower recent annualised volatility receives a higher score.
    volatility = row.get("Volatility_20", np.nan)
    if pd.isna(volatility):
        risk = 50.0
    else:
        risk = _clip_score(100 - max(float(volatility) - 15, 0) * 1.5)

    macd = row.get("MACD", np.nan)
    signal = row.get("MACD_Signal", np.nan)
    macd_score = 75.0 if pd.notna(macd) and pd.notna(signal) and macd > signal else 35.0

    components = {
        "Momentum": momentum,
        "Trend": trend,
        "RSI condition": rsi_score,
        "Risk (volatility)": risk,
        "MACD direction": macd_score,
    }
    weights = {
        "Momentum": 0.30,
        "Trend": 0.25,
        "RSI condition": 0.15,
        "Risk (volatility)": 0.15,
        "MACD direction": 0.15,
    }
    total = sum(components[key] * weights[key] for key in weights)

    if total >= 70:
        label = "Stronger technical profile"
    elif total >= 50:
        label = "Mixed technical profile"
    else:
        label = "Weaker technical profile"

    observations = []
    if pd.notna(rsi):
        observations.append(f"RSI is {float(rsi):.1f}.")
    if pd.notna(row.get("SMA_50")):
        observations.append("Price is above its 50-session average." if close > row["SMA_50"] else "Price is below its 50-session average.")
    if pd.notna(volatility):
        observations.append(f"20-session annualised volatility is {float(volatility):.1f}%.")
    if not observations:
        observations.append("More historical data is needed for a detailed interpretation.")

    return {
        "score": float(total),
        "label": label,
        "components": components,
        "observations": observations,
        "score_type": "experimental_technical_only",
    }

def build_screener(stock_frames: dict) -> pd.DataFrame:
    rows = []
    for company, frame in stock_frames.items():
        try:
            score = calculate_stock_score(frame)
            rows.append({"Company": company, "Technical score": score["score"], "Profile": score["label"]})
        except Exception:
            rows.append({"Company": company, "Technical score": np.nan, "Profile": "Unavailable"})
    return pd.DataFrame(rows).sort_values("Technical score", ascending=False, na_position="last")
