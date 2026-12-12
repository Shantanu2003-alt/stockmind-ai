"""Transparent technical score (0-100). Not a forecast and not backtested."""
import numpy as np

WEIGHTS = {"Momentum": 0.35, "Trend": 0.25, "Risk": 0.20, "Timing": 0.10, "Liquidity": 0.10}

def _clip(x):
    return float(np.clip(x, 0, 100))

def calculate_stock_score(frame):
    """Expects the output of add_indicators."""
    close = frame["Close"].dropna()
    if len(close) < 130:
        raise ValueError("At least 130 trading sessions are needed for a score.")
    price, row = float(close.iloc[-1]), frame.iloc[-1]
    returns = close.pct_change()
    daily_vol = max(float(returns.tail(126).std()), 0.005)

    # Momentum: return per unit of risk, over 6 months and 12 months (latest month skipped)
    z = [(price / close.iloc[-127] - 1) / (daily_vol * np.sqrt(126))]
    if len(close) >= 253:
        z.append((close.iloc[-22] / close.iloc[-253] - 1) / (daily_vol * np.sqrt(231)))
    momentum = _clip(50 + 50 * np.tanh(np.mean(z)))

    sma50, sma200 = close.rolling(50).mean(), close.rolling(200).mean()
    checks = [price > sma50.iloc[-1]]
    if len(close) >= 221:
        checks += [price > sma200.iloc[-1], sma50.iloc[-1] > sma200.iloc[-1], sma200.iloc[-1] > sma200.iloc[-22]]
    trend = 100 * float(np.mean(checks))

    volatility = float(returns.tail(60).std() * np.sqrt(252) * 100)
    drawdown = (price / close.tail(252).max() - 1) * 100
    risk = (_clip(100 - (volatility - 15) * 2) + _clip(100 + drawdown * 2.5)) / 2

    rsi = float(row["RSI"])
    timing = (_clip(100 - abs(rsi - 55) * 2.5) + (100 if row["MACD_Histogram"] > 0 else 0)) / 2

    # Liquidity: median daily traded value. 1 crore scores about 33, 100 crore or more scores 100.
    value = float((frame["Close"] * frame["Volume"]).tail(20).median())
    liquidity = _clip((np.log10(max(value, 1)) - 6) * 100 / 3)

    parts = {"Momentum": momentum, "Trend": trend, "Risk": risk, "Timing": timing, "Liquidity": liquidity}
    total = sum(parts[k] * w for k, w in WEIGHTS.items())
    label = "Stronger" if total >= 65 else "Mixed" if total >= 45 else "Weaker"
    notes = [f"RSI is {rsi:.0f}.", f"Annualised volatility is {volatility:.0f}%.",
             f"Price is {abs(drawdown):.0f}% below its 52-week high."]
    if len(close) < 253:
        notes.append("Short price history, so the score is less reliable.")
    return {"score": float(total), "label": label, "components": parts, "observations": notes}
