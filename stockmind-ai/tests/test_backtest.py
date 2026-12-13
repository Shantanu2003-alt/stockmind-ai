import numpy as np
import pandas as pd
from stockmind.backtest import run_backtest, build_panel
from stockmind.ml import walk_forward
from stockmind.fundamentals import score_fundamentals

def frames():
    rng = np.random.default_rng(1)
    dates = pd.date_range("2021-01-01", periods=800, freq="B")
    out = {}
    for i in range(24):
        close = 100 * np.exp(np.cumsum(rng.normal(0.0004, 0.015, 800)))
        out[f"S{i}.NS"] = pd.DataFrame({"Open": close, "High": close, "Low": close,
                                        "Close": close, "Volume": 1_000_000}, index=dates)
    return out

def test_future_prices_do_not_change_past_picks():
    data = frames()
    before = run_backtest(data, top_n=5)
    for f in data.values():
        f.iloc[600:, :4] *= np.linspace(1, 3, 200)[:, None]
    after = run_backtest(data, top_n=5)
    old = before.index < data["S0.NS"].index[600]
    assert old.sum() >= 5
    pd.testing.assert_frame_equal(before[old], after.loc[before.index[old]])

def test_better_company_scores_higher():
    peers = [{"returnOnEquity": x, "revenueGrowth": x, "trailingPE": 20 + x} for x in np.linspace(0.05, 0.15, 6)]
    for p in peers:
        p["profitMargins"] = p["returnOnEquity"]
    good = score_fundamentals({"profitMargins": 0.3, "returnOnEquity": 0.3, "revenueGrowth": 0.3, "trailingPE": 10}, peers, "IT")
    bad = score_fundamentals({"profitMargins": 0.01, "returnOnEquity": 0.01, "revenueGrowth": 0.01, "trailingPE": 90}, peers, "IT")
    assert good["score"] > bad["score"]

def test_model_ignores_future_outcomes():
    panel = build_panel(frames())
    before = walk_forward(panel, "Ridge regression")
    month = before["i"].min()
    changed = panel.copy()
    changed.loc[changed["i"] >= month, "fwd1"] *= -1
    after = walk_forward(changed, "Ridge regression")
    np.testing.assert_allclose(before[before["i"] == month]["prediction"], after[after["i"] == month]["prediction"])
