"""Nifty 50 membership over time, rebuilt from the current list and past changes.
Covers September 2022 onwards. Compiled from NSE releases and news or reference pages; verify before relying on it."""
import pandas as pd
from stockmind.universe import NIFTY50

START = pd.Timestamp("2022-09-30")
# (effective date, removed, added)
CHANGES = [("2022-09-30", "SHREECEM", "ADANIENT"), ("2023-07-13", "HDFC", "LTIM"),
           ("2024-03-28", "UPL", "SHRIRAMFIN"), ("2024-09-30", "DIVISLAB LTIM", "BEL TRENT"),
           ("2025-03-28", "BPCL BRITANNIA", "JIOFIN ETERNAL"),
           ("2025-09-30", "HEROMOTOCO INDUSINDBK", "INDIGO MAXHEALTH"), ("2026-09-30", "WIPRO", "BSE")]
RENAMED = {"LTIM": "LTM"}  # old symbol: symbol Yahoo uses now

def members_on(date):
    members = set(NIFTY50)
    for effective, removed, added in reversed(CHANGES):
        if pd.Timestamp(date) < pd.Timestamp(effective):
            members = (members - set(added.split())) | set(removed.split())
    return {RENAMED.get(s, s) for s in members}

def all_tickers():
    symbols = set(NIFTY50).union(*(set(removed.split()) for _, removed, _ in CHANGES))
    return sorted({f"{RENAMED.get(s, s)}.NS" for s in symbols})

def point_in_time(panel):
    """Keep only stocks that were in the index on each signal date."""
    keep = [d >= START and t.rsplit(".", 1)[0] in members_on(d) for d, t in zip(panel["signal"], panel["ticker"])]
    return panel[pd.Series(keep, index=panel.index)]

def coverage(panel):
    """For each month, members without enough price data to be scored."""
    rows = []
    for signal, month in panel.groupby("signal"):
        missing = members_on(signal) - {t.rsplit(".", 1)[0] for t in month["ticker"]}
        rows.append({"Month": signal.strftime("%b %Y"), "Members scored": len(month), "Missing": ", ".join(sorted(missing))})
    return pd.DataFrame(rows)
