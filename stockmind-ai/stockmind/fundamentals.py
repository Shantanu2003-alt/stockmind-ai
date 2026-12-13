"""Fundamental health check: a company ranked against others in its NSE industry."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import yfinance as yf
from stockmind.universe import DATA, NIFTY50

# label: (Yahoo field, group, higher is better)
METRICS = {
    "Return on equity": ("returnOnEquity", "Quality", True),
    "Profit margin": ("profitMargins", "Quality", True),
    "Debt to equity (%)": ("debtToEquity", "Quality", False),
    "Operating cash flow margin": ("cashMargin", "Quality", True),
    "Revenue growth": ("revenueGrowth", "Growth", True),
    "Earnings growth": ("earningsGrowth", "Growth", True),
    "Price / earnings": ("trailingPE", "Valuation", False),
    "Price / book": ("priceToBook", "Valuation", False),
}
WEIGHTS = {"Quality": 0.4, "Growth": 0.3, "Valuation": 0.3}

def _info(ticker):
    try:
        info = yf.Ticker(ticker).get_info() or {}
        if info.get("operatingCashflow") is not None and info.get("totalRevenue"):
            info["cashMargin"] = info["operatingCashflow"] / info["totalRevenue"]
        return info
    except Exception:
        return {}

def peers_of(symbol, limit=10):
    table = pd.read_csv(DATA / "nifty500.csv")
    match = table[table["Symbol"] == symbol]
    if match.empty:
        return None, []
    industry = match["Industry"].iloc[0]
    others = [s for s in table[table["Industry"] == industry]["Symbol"] if s != symbol]
    others.sort(key=lambda s: s not in NIFTY50)  # large companies first
    return industry, others[:limit]

def score_fundamentals(company, peers, industry):
    rows, groups = [], {}
    for label, (field, group, higher) in METRICS.items():
        if field in ("debtToEquity", "cashMargin") and industry == "Financial Services":
            continue  # debt is raw material for lenders, so it is not comparable
        value = company.get(field)
        others = pd.to_numeric(pd.Series([p.get(field) for p in peers], dtype=object), errors="coerce").dropna()
        if field in ("trailingPE", "priceToBook"):
            others = others[others > 0]
        points = np.nan
        if isinstance(value, (int, float)) and len(others) >= 4:
            if field in ("trailingPE", "priceToBook") and value <= 0:
                points = 0.0
            else:
                beaten = (others < value) if higher else (others > value)
                points = float(100 * (beaten.mean() + 0.5 * (others == value).mean()))
            groups.setdefault(group, []).append(points)
        rows.append({"Measure": label, "Company": value, "Peer median": others.median() if len(others) else np.nan,
                     "Score": points})
    parts = {g: float(np.mean(v)) for g, v in groups.items()}
    total = None
    if len(parts) == 3 and sum(len(v) for v in groups.values()) >= 4:
        total = sum(parts[g] * w for g, w in WEIGHTS.items())
    return {"score": total, "parts": parts, "table": pd.DataFrame(rows)}

def fundamental_report(ticker):
    symbol = ticker.rsplit(".", 1)[0]
    industry, peers = peers_of(symbol)
    if not peers:
        raise ValueError("Peer comparison is available only for Nifty 500 companies.")
    with ThreadPoolExecutor(max_workers=4) as pool:
        infos = list(pool.map(_info, [f"{s}.NS" for s in [symbol] + peers]))
    if not any(infos[0].get(m[0]) is not None for m in METRICS.values()):
        raise ValueError("Yahoo Finance returned no fundamental data. Try again later.")
    report = score_fundamentals(infos[0], infos[1:], industry)
    report.update(industry=industry, peers=peers)
    return report
