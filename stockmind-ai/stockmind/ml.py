"""Machine learning: predict which stocks will rank higher next month, walk-forward."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from stockmind.backtest import PARTS

FEATURE_SETS = {"Score parts": PARTS, "Score parts + 1m return": PARTS + ["r1m"],
                "Price factors": ["r1m", "r3m", "r6m", "vol", "dd"]}
DEFAULT = "Score parts + 1m return"
MODELS = {"Ridge regression": lambda: Ridge(alpha=10.0),
          "Random forest": lambda: RandomForestRegressor(n_estimators=60, max_depth=3, min_samples_leaf=50,
                                                         random_state=42, n_jobs=1)}

def walk_forward(panel, name, features=DEFAULT, min_train=12):
    """Each month is predicted by a model trained only on outcomes already known then."""
    data = panel.reset_index(drop=True)
    columns = FEATURE_SETS[features]
    ranks = data.groupby("i")[columns + ["fwd1"]].rank(pct=True) - 0.5
    ranks[columns] = ranks[columns].fillna(0)
    data["prediction"] = np.nan
    months = sorted(data["i"].unique())
    for month in months[min_train + 1:]:
        train = (data["i"] <= month - 2) & ranks["fwd1"].notna()  # one-month gap so no training outcome overlaps
        test = data["i"] == month
        model = MODELS[name]().fit(ranks.loc[train, columns], ranks.loc[train, "fwd1"])
        data.loc[test, "prediction"] = model.predict(ranks.loc[test, columns])
    return data.dropna(subset=["prediction"])

def _periods(ic):
    half = len(ic) // 2
    out = {"All months": ic, "Earlier half": ic.iloc[:half], "Later half": ic.iloc[half:]}
    for year, group in ic.groupby(ic.index.year):
        if len(group) >= 6:
            out[str(year)] = group
    return out

def compare(panel):
    """Mean out-of-sample IC of every model and feature set, on the same months."""
    def monthly_ic(data, column):
        return pd.Series({m["signal"].iloc[0]: m[column].rank().corr(m["fwd1"].rank())
                          for _, m in data.groupby("i")}).dropna()
    series = {}
    for model in MODELS:
        for features in FEATURE_SETS:
            data = walk_forward(panel, model, features)
            series[f"{model}: {features}"] = monthly_ic(data, "prediction")
    series = {"Rule score (no ML)": monthly_ic(data, "score"), **series}
    rows = {}
    for name, ic in series.items():
        rows[name] = {label: part.mean() for label, part in _periods(ic).items()}
        rows[name]["95% margin (all)"] = 1.96 * ic.std() / len(ic) ** 0.5
    return pd.DataFrame(rows).T
