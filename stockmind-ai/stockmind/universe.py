"""Stock lists: official NSE files first, bundled snapshot if they are unreachable."""
import io
from pathlib import Path
import pandas as pd
import requests

DATA = Path(__file__).resolve().parent.parent / "data"
BASE = "https://www.niftyindices.com/IndexConstituent/"
ALL_URL = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
NIFTY50 = """ADANIENT ADANIPORTS APOLLOHOSP ASIANPAINT AXISBANK BAJAJ-AUTO BAJFINANCE BAJAJFINSV BEL
BHARTIARTL CIPLA COALINDIA DRREDDY EICHERMOT ETERNAL GRASIM HCLTECH HDFCBANK HDFCLIFE HINDALCO
HINDUNILVR ICICIBANK INDIGO INFY ITC JIOFIN JSWSTEEL KOTAKBANK LT M&M MARUTI MAXHEALTH NESTLEIND
NTPC ONGC POWERGRID RELIANCE SBILIFE SBIN SHRIRAMFIN SUNPHARMA TATACONSUM TATASTEEL TCS TECHM
TITAN TMPV TRENT ULTRACEMCO WIPRO""".split()

def _download(url):
    r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    df = pd.read_csv(io.BytesIO(r.content))
    df.columns = [c.strip() for c in df.columns]
    return df

def _names(df, column):
    return {str(s).strip(): str(n).strip() for s, n in zip(df["Symbol" if "Symbol" in df else "SYMBOL"], df[column])}

def get_universe(group="Nifty 50"):
    """Return {display label: NSE ticker}."""
    snapshot = _names(pd.read_csv(DATA / "nifty500.csv"), "Company Name")
    try:
        if group == "All NSE":
            names = _names(_download(ALL_URL), "NAME OF COMPANY")
        else:
            names = _names(_download(BASE + f"ind_nifty{'50' if group == 'Nifty 50' else '500'}list.csv"), "Company Name")
        if len(names) < 45:
            raise ValueError("incomplete list")
    except Exception:
        if group == "Nifty 50":
            names = {s: snapshot.get(s, s) for s in NIFTY50}
        else:
            names = dict(snapshot)
            if group == "All NSE":
                for s in pd.read_csv(DATA / "nse_symbols.csv")["symbol"]:
                    names.setdefault(str(s), str(s))
    return {f"{n} ({s})": f"{s}.NS" for s, n in sorted(names.items(), key=lambda x: x[1])}
