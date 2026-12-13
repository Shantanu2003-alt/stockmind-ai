"""Machine learning: predict which stocks will rank higher next month, walk-forward."""
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from stockmind.backtest import PARTS

FEATURES = PARTS + ["r1m"]
MODELS = {"Ridge regression": lambda: Ridge(alpha=10.0),
          "Random forest": lambda: RandomForestRegressor(n_estimators=60, max_depth=3, min_samples_leaf=50,
                                                         random_state=42, n_jobs=1)}

def walk_forward(panel, name, min_train=12):
    """Each month is predicted by a model trained only on outcomes already known then."""
    data = panel.copy()
    ranks = data.groupby("i")[FEATURES + ["fwd1"]].rank(pct=True) - 0.5
    data["prediction"] = np.nan
    months = sorted(data["i"].unique())
    for month in months[min_train + 1:]:
        train = data["i"] <= month - 2  # one-month gap so no training outcome overlaps
        test = data["i"] == month
        model = MODELS[name]().fit(ranks.loc[train, FEATURES], ranks.loc[train, "fwd1"])
        data.loc[test, "prediction"] = model.predict(ranks.loc[test, FEATURES])
    return data.dropna(subset=["prediction"])
