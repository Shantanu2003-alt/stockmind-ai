"""Monthly walk-forward test of the technical score."""
import numpy as np
import pandas as pd
from stockmind.indicators import add_indicators
from stockmind.scoring import calculate_stock_score

def run_backtest(frames, top_n=10, cost=0.002):
    """frames: {ticker: daily OHLCV}. Scores use only data up to each month-end;
    trades happen at the next session's close, so there is no look-ahead."""
    data = {t: add_indicators(f) for t, f in frames.items()}
    close = pd.DataFrame({t: f["Close"] for t, f in data.items()}).sort_index()
    filled = close.ffill()
    days = close.index.to_series()
    signals = list(days.groupby(days.dt.to_period("M")).last())[:-1]  # drop the unfinished month
    rows, held = [], {"Strategy": pd.Series(dtype=float), "Equal weight": pd.Series(dtype=float)}
    for now, nxt in zip(signals, signals[1:]):
        start, end = close.index.get_loc(now) + 1, close.index.get_loc(nxt) + 1
        if end >= len(close):
            break
        scores = {}
        for t, f in data.items():
            past = f.loc[:now]
            if len(past) >= 253 and past.index[-1] == now and pd.notna(close[t].iloc[start]):
                scores[t] = calculate_stock_score(past)["score"]
        if len(scores) < top_n * 2:
            continue
        scores = pd.Series(scores)
        ret = filled.iloc[end][scores.index] / filled.iloc[start][scores.index] - 1
        row = {"date": close.index[end], "start": close.index[start],
               "IC": scores.rank().corr(ret.rank())}
        for name, picks in (("Strategy", scores.nlargest(top_n).index), ("Equal weight", scores.index)):
            target = pd.Series(1 / len(picks), index=picks)
            traded = target.sub(held[name], fill_value=0).abs().sum()
            gross = float((target * ret[picks]).sum())
            row[name] = (1 - traded * cost) * (1 + gross) - 1
            held[name] = target * (1 + ret[picks]) / (1 + gross)  # weights drift during the month
        row["picks"] = ", ".join(t.split(".")[0] for t in scores.nlargest(top_n).index)
        rows.append(row)
    if len(rows) < 12:
        raise ValueError("Not enough price history for a meaningful backtest.")
    return pd.DataFrame(rows).set_index("date")

def summarise(returns):
    """Statistics from a series of monthly returns."""
    wealth = pd.concat([pd.Series([1.0]), (1 + returns).cumprod()])
    vol = returns.std() * np.sqrt(12)
    return {"Total return": wealth.iloc[-1] - 1,
            "Yearly return (CAGR)": wealth.iloc[-1] ** (12 / len(returns)) - 1,
            "Yearly volatility": vol,
            "Worst fall (month-end)": (wealth / wealth.cummax() - 1).min(),
            "Return / risk": returns.mean() * 12 / vol if vol else np.nan}
