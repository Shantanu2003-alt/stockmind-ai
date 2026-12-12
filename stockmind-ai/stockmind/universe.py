import io
import pandas as pd
import requests

# Fallback list: used only if the official constituent CSV cannot be reached.
# Index membership changes; the app tries the official Nifty Indices file first.
FALLBACK_NIFTY50 = {
    "Adani Enterprises": "ADANIENT.NS",
    "Adani Ports": "ADANIPORTS.NS",
    "Apollo Hospitals": "APOLLOHOSP.NS",
    "Asian Paints": "ASIANPAINT.NS",
    "Axis Bank": "AXISBANK.NS",
    "Bajaj Auto": "BAJAJ-AUTO.NS",
    "Bajaj Finance": "BAJFINANCE.NS",
    "Bajaj Finserv": "BAJAJFINSV.NS",
    "Bharat Electronics": "BEL.NS",
    "Bharti Airtel": "BHARTIARTL.NS",
    "Cipla": "CIPLA.NS",
    "Coal India": "COALINDIA.NS",
    "Dr Reddys Laboratories": "DRREDDY.NS",
    "Eicher Motors": "EICHERMOT.NS",
    "Grasim Industries": "GRASIM.NS",
    "HCL Technologies": "HCLTECH.NS",
    "HDFC Bank": "HDFCBANK.NS",
    "HDFC Life": "HDFCLIFE.NS",
    "Hero MotoCorp": "HEROMOTOCO.NS",
    "Hindalco Industries": "HINDALCO.NS",
    "Hindustan Unilever": "HINDUNILVR.NS",
    "ICICI Bank": "ICICIBANK.NS",
    "IndusInd Bank": "INDUSINDBK.NS",
    "Infosys": "INFY.NS",
    "ITC": "ITC.NS",
    "JSW Steel": "JSWSTEEL.NS",
    "Kotak Mahindra Bank": "KOTAKBANK.NS",
    "Larsen & Toubro": "LT.NS",
    "Mahindra & Mahindra": "M&M.NS",
    "Maruti Suzuki": "MARUTI.NS",
    "Nestle India": "NESTLEIND.NS",
    "NTPC": "NTPC.NS",
    "ONGC": "ONGC.NS",
    "Power Grid": "POWERGRID.NS",
    "Reliance Industries": "RELIANCE.NS",
    "Shriram Finance": "SHRIRAMFIN.NS",
    "State Bank of India": "SBIN.NS",
    "Sun Pharma": "SUNPHARMA.NS",
    "Tata Consumer Products": "TATACONSUM.NS",
    "Tata Motors": "TATAMOTORS.NS",
    "Tata Steel": "TATASTEEL.NS",
    "TCS": "TCS.NS",
    "Tech Mahindra": "TECHM.NS",
    "Titan": "TITAN.NS",
    "Trent": "TRENT.NS",
    "UltraTech Cement": "ULTRACEMCO.NS",
    "Wipro": "WIPRO.NS",
    "Zomato": "ETERNAL.NS",
}

NIFTY50_CSV_URL = "https://www.niftyindices.com/Index_Constituent ન/ind_nifty50list.csv"
# Known published constituent CSV path. Some network environments may block this host.
NIFTY50_CSV_URL = "https://www.niftyindices.com/Index_Constituent/ind_nifty50list.csv"

def get_universe():
    """Load current NIFTY 50 constituents where possible; otherwise use fallback."""
    try:
        response = requests.get(
            NIFTY50_CSV_URL,
            timeout=12,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()
        df = pd.read_csv(io.BytesIO(response.content))
        columns = {str(c).strip().lower(): c for c in df.columns}
        symbol_col = columns.get("symbol")
        name_col = columns.get("company name") or columns.get("company")
        if symbol_col and name_col and not df.empty:
            result = {}
            for _, row in df.iterrows():
                name = str(row[name_col]).strip()
                symbol = str(row[symbol_col]).strip()
                if name and symbol and name.lower() != "nan":
                    result[name] = f"{symbol}.NS"
            if len(result) >= 40:
                return dict(sorted(result.items()))
    except Exception:
        pass
    # Deduplicate repeated fallback tickers by company label, retaining display names.
    return dict(FALLBACK_NIFTY50)
