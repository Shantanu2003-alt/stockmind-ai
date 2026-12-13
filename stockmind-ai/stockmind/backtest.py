"""Walk-forward testing of the score. Uses only data available at each month-end."""
import numpy as np
import pandas as pd
from stockmind.indicators import add_indicators
from stockmind.scoring import calculate_stock_score, WEIGHTS

PARTS = list(WEIGHTS)
HORIZONS = (1, 3, 6)
PRESETS = {"Current": WEIGHTS, "Equal": {p: 0.2 for p in PARTS},
           "Momentum-heavy": dict(zip(PARTS, [0.6, 0.2, 0.1, 0.0, 0.1])),
           "Low-risk": dict(zip(PARTS, [0.2, 0.2, 0.5, 0.0, 0.1]))}

def weighted(panel, weights):
    return sum(panel[p] * w for p, w in weights.items())

def build_panel(frames):
    """One row per stock per month: score parts and later returns (entry at the next close)."""
    data = {t: add_indicators(f) for t, f in frames.items()}
    close = pd.DataFrame({t: f["Close"] for t, f in data.items()}).sort_index()
    close = close[close.notna().mean(axis=1) >= 0.5]  # ignore stray non-trading dates
    days = close.index.to_series()
    signals = list(days.groupby(days.dt.to_period("M")).last())[:-1]  # drop the unfinished month
    entry = [close.index.get_loc(d) + 1 for d in signals]
    rows = []
    for i, now in enumerate(signals[:-1]):
        for t, f in data.items():
            past = f.loc[:now]
            if len(past) < 253 or past.index[-1] != now or entry[i + 1] >= len(close) or pd.isna(close[t].iloc[entry[i]]):
                continue
            result = calculate_stock_score(past)
            row = {"i": i, "signal": now, "start": close.index[entry[i]], "end": close.index[entry[i + 1]],
                   "ticker": t, "score": result["score"], **result["components"],
                   "r1m": past["Close"].iloc[-1] / past["Close"].iloc[-22] - 1,
                   "r3m": past["Close"].iloc[-1] / past["Close"].iloc[-64] - 1,
                   "r6m": past["Close"].iloc[-1] / past["Close"].iloc[-127] - 1,
                   "vol": past["Close"].pct_change().tail(60).std(),
                   "dd": past["Close"].iloc[-1] / past["Close"].tail(252).max() - 1}
            for h in HORIZONS:
                ok = i + h < len(signals) and entry[i + h] < len(close)
                row[f"fwd{h}"] = close[t].iloc[entry[i + h]] / close[t].iloc[entry[i]] - 1 if ok else np.nan
            rows.append(row)
    return pd.DataFrame(rows)

def portfolio(panel, column="score", top_n=10, cost=0.002, missing_return=0.0):
    """Monthly returns of the top names versus equal weight of all eligible names."""
    rows, held = [], {"Strategy": pd.Series(dtype=float), "Equal weight": pd.Series(dtype=float)}
    for _, month in panel.groupby("i"):
        month = month.set_index("ticker")
        if len(month) < top_n * 2 or month[column].isna().all():
            continue
        best = month[column].nlargest(top_n).index
        row = {"date": month["end"].iloc[0], "start": month["start"].iloc[0],
               "IC": month[column].rank().corr(month["fwd1"].rank())}
        for name, picks in (("Strategy", best), ("Equal weight", month.index)):
            target = pd.Series(1 / len(picks), index=picks)
            traded = target.sub(held[name], fill_value=0).abs().sum()
            returns = month.loc[picks, "fwd1"]
            if name == "Strategy":
                row["missing"] = int(returns.isna().sum())
            returns = returns.fillna(missing_return)  # no valid exit price
            gross = float((target * returns).sum())
            row[name] = (1 - traded * cost) * (1 + gross) - 1
            held[name] = target * (1 + returns) / (1 + gross)
        row["picks"] = ", ".join(t.split(".")[0] for t in best)
        rows.append(row)
    if len(rows) < 12:
        raise ValueError("Not enough price history for a meaningful backtest.")
    return pd.DataFrame(rows).set_index("date")

def run_backtest(frames, top_n=10, cost=0.002):
    return portfolio(build_panel(frames), "score", top_n, cost)

def horizon_table(panel, column="score", top_n=10):
    """IC and hit rate (share of top picks beating that month's median stock)."""
    out = {}
    for h in HORIZONS:
        ics, hits = [], []
        for _, m in panel.dropna(subset=[f"fwd{h}", column]).groupby("i"):
            if len(m) >= top_n * 2:
                ics.append(m[column].rank().corr(m[f"fwd{h}"].rank()))
                top = m.nlargest(top_n, column)
                hits.append((top[f"fwd{h}"] > m[f"fwd{h}"].median()).mean())
        ics = pd.Series(ics, dtype=float).dropna()
        if len(ics) > 2:
            # months overlap for longer horizons, so count only independent periods
            out[f"{h} month"] = {"Mean IC": ics.mean(), "t-statistic": ics.mean() / ics.std() * np.sqrt(len(ics) / h),
                                 "Hit rate": np.mean(hits)}
    return pd.DataFrame(out)

def quintiles(panel):
    """Average next-month return by score group, 1 = lowest scores."""
    ranked = panel.groupby("i")["score"].rank(pct=True)
    group = np.ceil(ranked * 5).clip(1, 5).astype(int)
    return panel.groupby(group)["fwd1"].mean()

def compare_weights(panel):
    """IC of each preset in the earlier 60% and later 40% of months."""
    months = sorted(panel["i"].unique())
    cut = months[int(len(months) * 0.6)]
    out = {}
    for name, weights in PRESETS.items():
        ic = panel.assign(s=weighted(panel, weights)).groupby("i").apply(
            lambda m: m["s"].rank().corr(m["fwd1"].rank()), include_groups=False)
        out[name] = {"Earlier months IC": ic[ic.index < cut].mean(), "Later months IC": ic[ic.index >= cut].mean()}
    return pd.DataFrame(out).T

def summarise(returns, risk_free=0.065):
    wealth = pd.concat([pd.Series([1.0]), (1 + returns).cumprod()])
    vol = returns.std() * np.sqrt(12)
    return {"Total return": wealth.iloc[-1] - 1,
            "Yearly return (CAGR)": wealth.iloc[-1] ** (12 / len(returns)) - 1,
            "Yearly volatility": vol,
            "Worst fall (month-end)": (wealth / wealth.cummax() - 1).min(),
            "Sharpe ratio": (returns.mean() * 12 - risk_free) / vol if vol else np.nan,
            "Winning months": (returns > 0).mean()}
