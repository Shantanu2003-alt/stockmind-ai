import html
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from stockmind.universe import get_universe
from stockmind.market_data import get_price_history, get_many
from stockmind.indicators import add_indicators, calculate_return_summary
from stockmind.scoring import calculate_stock_score, WEIGHTS
from stockmind.news import get_news
from stockmind.backtest import run_backtest, summarise
from stockmind.fundamentals import fundamental_report

st.set_page_config(page_title="StockMind AI", page_icon="📈", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600;700&display=swap');
h1,h2,h3,p,label{font-family:'IBM Plex Sans',sans-serif}
.block-container{padding-top:3.5rem}
.band{background:#14213d;color:#fff;border-bottom:5px solid #f2a900;border-radius:14px;padding:22px 28px;margin-bottom:18px}
.band b{font-size:2rem;display:block}
[data-testid="stMetric"]{border:1px solid rgba(128,128,128,.25);border-top:3px solid #f2a900;border-radius:10px;padding:12px 14px}
</style>
<div class="band"><b>StockMind AI</b>Research Indian stocks: scores, comparisons and news</div>""", unsafe_allow_html=True)

PERIODS = {"1 Week": 5, "1 Month": 21, "6 Months": 126, "1 Year": 252, "2 Years": 504, "5 Years": 1300}
PAGES = ["Market overview", "Stock analysis", "Compare stocks", "Stock screener", "Score backtest", "About"]

with st.sidebar:
    page = st.radio("Go to", PAGES, key="nav")
    st.divider()
    exchange = st.radio("Exchange", ["NSE", "BSE"], horizontal=True)
    group = st.selectbox("Stock list", ["Nifty 50", "Nifty 500", "All NSE"], index=1)
    period = st.selectbox("Chart period", list(PERIODS), index=3)
    st.caption("Data from Yahoo Finance; it may be delayed.")

@st.cache_data(ttl=21600, show_spinner=False)
def load_universe(group):
    return get_universe(group)

@st.cache_data(ttl=900, show_spinner="Fetching prices...")
def load_frame(ticker):
    return add_indicators(get_price_history(ticker))

@st.cache_data(ttl=900, show_spinner=False)
def load_news(query):
    return get_news(query)

universe = load_universe(group)
if exchange == "BSE":
    universe = {name: t.replace(".NS", ".BO") for name, t in universe.items()}
names = list(universe)

@st.cache_data(ttl=86400, show_spinner="Comparing with industry peers...")
def load_fundamentals(ticker):
    return fundamental_report(ticker)

@st.cache_data(ttl=86400, show_spinner="Running the backtest, about a minute...")
def load_backtest(top_n, cost):
    tickers = list(get_universe("Nifty 50").values())
    frames = get_many(tickers, period="5y")
    if len(frames) < 40:
        raise ValueError(f"Only {len(frames)} of {len(tickers)} stocks downloaded. Try again later.")
    result = run_backtest(frames, top_n, cost)
    try:
        nifty = get_price_history("^NSEI")["Close"]
        result["Nifty 50 index"] = [nifty.asof(end) / nifty.asof(start) - 1
                                    for start, end in zip(result["start"], result.index)]
    except Exception:
        pass
    return result, len(frames)

def show_news(query):
    try:
        items = load_news(query)
    except Exception:
        st.info("News could not be loaded. Try again in a few minutes.")
        return
    if not items:
        st.info("No headlines found for the past 7 days.")
    for n in items:
        title = html.escape(n["title"]).replace("[", "(").replace("]", ")")
        st.markdown(f"- [{title}]({n['link']}) ({n['date']:%d %b})")

def pct(x):
    return "N/A" if pd.isna(x) else f"{x:+.2f}%"

def chart(series, title):
    fig = go.Figure([go.Scatter(x=s.index, y=s, name=n) for n, s in series.items()])
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
                      yaxis_title=title, legend=dict(orientation="h"))
    st.plotly_chart(fig, width="stretch")

def safe_score(frame):
    try:
        return calculate_stock_score(frame)
    except ValueError:
        return None

def open_analysis():
    # Runs before widgets are drawn, so changing "nav" is allowed here
    st.session_state["stock"] = st.session_state["overview_stock"]
    st.session_state["nav"] = "Stock analysis"

if page == "Market overview":
    cols = st.columns(3)
    for col, (label, symbol) in zip(cols, [("Nifty 50 (NSE)", "^NSEI"), ("Sensex (BSE)", "^BSESN")]):
        try:
            close = load_frame(symbol)["Close"]
            col.metric(label, f"{close.iloc[-1]:,.0f}", pct((close.iloc[-1] / close.iloc[-2] - 1) * 100))
        except Exception:
            col.metric(label, "N/A")
    cols[2].metric(f"Stocks in {group}", f"{len(universe):,}")
    st.selectbox("Pick a company", names, key="overview_stock")
    st.button("Open stock analysis", type="primary", on_click=open_analysis)
    st.subheader("Market news")
    show_news("Indian stock market Nifty Sensex")

elif page == "Stock analysis":
    if st.session_state.get("stock") not in names:
        st.session_state["stock"] = names[0]
    selected = st.selectbox("Company", names, key="stock")
    custom = st.text_input("Or type any symbol (for example IRCTC, or a BSE code like 500325)").strip().upper()
    ticker = universe[selected]
    if custom:
        suffix = ".BO" if custom.isdigit() or exchange == "BSE" else ".NS"
        ticker = custom if "." in custom else custom + suffix
        selected = custom
    try:
        frame = load_frame(ticker)
        close = frame["Close"]
        returns = calculate_return_summary(frame)
        st.subheader(selected)
        st.caption(f"{ticker}, last session {frame.index[-1]:%d %b %Y}")
        cols = st.columns(4)
        cols[0].metric("Latest close", f"₹{close.iloc[-1]:,.2f}", pct(frame["Daily_Return"].iloc[-1]))
        for col, key in zip(cols[1:], list(returns)[:3]):
            col.metric(key, pct(returns[key]))
        view = frame.tail(PERIODS[period])
        left, right = st.columns([2, 1])
        with left:
            chart({"Close": view["Close"], "20-day average": view["SMA_20"], "50-day average": view["SMA_50"]}, "Price (INR)")
            tab1, tab2 = st.tabs(["RSI", "MACD"])
            with tab1:
                chart({"RSI": view["RSI"]}, "RSI")
            with tab2:
                chart({"MACD": view["MACD"], "Signal": view["MACD_Signal"]}, "MACD")
        with right:
            score = safe_score(frame)
            if score:
                st.metric("Technical score", f"{score['score']:.0f}/100", score["label"], delta_color="off", delta_arrow="off")
                for k, v in score["components"].items():
                    st.progress(int(round(v)), text=f"{k} ({WEIGHTS[k]:.0%}): {v:.0f}")
                for note in score["observations"]:
                    st.write(note)
                st.caption("Not a buy or sell signal.")
            else:
                st.info("Not enough price history to score this stock.")
        st.subheader("Fundamental health")
        if st.toggle("Compare with industry peers"):
            try:
                report = load_fundamentals(ticker)
                if report["score"] is None:
                    st.info("Too much data is missing for an overall score. Available measures are below.")
                else:
                    st.metric("Fundamental score", f"{report['score']:.0f}/100")
                for col, (part, value) in zip(st.columns(3), report["parts"].items()):
                    col.metric(part, f"{value:.0f}/100")
                st.dataframe(report["table"].round(2), width="stretch", hide_index=True)
                st.caption(f"Industry: {report['industry']}. Peers: {', '.join(report['peers'])}. "
                           "Return, margin and growth are fractions (0.15 means 15%). Data from Yahoo Finance.")
            except Exception as exc:
                st.info(f"Fundamentals are unavailable: {exc}")
        st.subheader("Recent news")
        show_news(f"{selected.split(' (')[0]} share")
    except Exception as exc:
        st.error(f"Could not load {ticker}. Check the symbol or try again later. ({exc})")

elif page == "Compare stocks":
    a, b = st.columns(2)
    first = a.selectbox("First stock", names, index=0)
    second = b.selectbox("Second stock", names, index=1)
    if first == second:
        st.warning("Choose two different stocks.")
    else:
        try:
            frames = {n: load_frame(universe[n]) for n in (first, second)}
            prices = pd.concat({n: f["Close"] for n, f in frames.items()}, axis=1).dropna().tail(PERIODS[period] + 1)
            st.subheader(f"Growth of ₹100 over {period.lower()}")
            chart({n: prices[n] / prices[n].iloc[0] * 100 for n in prices}, "Value (₹)")
            table = {}
            for name, f in frames.items():
                score = safe_score(f)
                row = {"Latest close (₹)": f"{f['Close'].iloc[-1]:,.2f}",
                       "Overall score": f"{score['score']:.0f}" if score else "N/A"}
                row.update({f"{k} score": f"{v:.0f}" for k, v in score["components"].items()} if score else {})
                row.update({k: pct(v) for k, v in calculate_return_summary(f).items()})
                row["RSI"] = f"{f['RSI'].iloc[-1]:.0f}"
                row["Volatility"] = f"{f['Volatility_20'].iloc[-1]:.0f}%"
                row["From 52-week high"] = pct(f["Drawdown_52W"].iloc[-1])
                table[name] = row
            st.dataframe(pd.DataFrame(table).fillna("N/A"), width="stretch")
        except Exception as exc:
            st.error(f"Could not compare these stocks right now. ({exc})")

elif page == "Stock screener":
    st.subheader(f"Screener: {group} on {exchange}")
    st.write(f"Scores all {len(universe):,} stocks. Large lists can take several minutes.")
    if st.button("Run scan", type="primary"):
        rows, items = [], list(universe.items())
        bar = st.progress(0.0)
        for i in range(0, len(items), 50):
            chunk = items[i:i + 50]
            try:
                data = get_many([t for _, t in chunk])
            except Exception:
                data = {}
            for name, t in chunk:
                if t in data:
                    score = safe_score(add_indicators(data[t]))
                    if score:
                        rows.append({"Company": name, "Score": round(score["score"], 1), "Profile": score["label"],
                                     **{k: round(v) for k, v in score["components"].items()}})
            bar.progress(min((i + 50) / len(items), 1.0))
        bar.empty()
        st.session_state["scan"] = (f"{group} on {exchange}", len(items), rows)
    if "scan" in st.session_state:
        title, total, rows = st.session_state["scan"]
        st.caption(f"Last scan: {title}. Scored {len(rows)} of {total}.")
        if rows:
            result = pd.DataFrame(rows).sort_values("Score", ascending=False)
            st.dataframe(result, width="stretch", hide_index=True)
            st.download_button("Download CSV", result.to_csv(index=False), "stockmind_scan.csv", "text/csv")
        else:
            st.warning("No data came back. The provider may be limiting requests; try a smaller list.")

elif page == "Score backtest":
    st.subheader("Does the score work?")
    st.write("Each month, buy the highest-scoring Nifty 50 stocks in equal amounts, then compare with "
             "holding all of them equally. Uses NSE prices for the past five years.")
    a, b = st.columns(2)
    top_n = a.slider("Stocks held", 5, 20, 10)
    cost = b.slider("Trading cost per buy or sell (%)", 0.0, 0.5, 0.2, 0.05) / 100
    if st.button("Run backtest", type="primary"):
        st.session_state["bt"] = (top_n, cost)
    if "bt" in st.session_state:
        try:
            result, count = load_backtest(*st.session_state["bt"])
            lines = [c for c in ("Strategy", "Equal weight", "Nifty 50 index") if c in result]
            stats = {c: summarise(result[c]) for c in lines}
            gap = stats["Strategy"]["Yearly return (CAGR)"] - stats["Equal weight"]["Yearly return (CAGR)"]
            st.metric("Yearly return minus equal weight", f"{gap * 100:+.1f} points")
            chart({c: 100 * (1 + result[c]).cumprod() for c in lines}, "Value of ₹100")
            table = pd.DataFrame(stats)
            st.dataframe(table.apply(lambda col: [f"{v:.2f}" if i == "Return / risk" else f"{v:.1%}"
                                                  for i, v in col.items()]), width="stretch")
            ic = result["IC"].dropna()
            t_stat = ic.mean() / ic.std() * len(ic) ** 0.5
            st.write(f"Average rank correlation between score and next month's return (IC): **{ic.mean():.3f}**, "
                     f"t-statistic **{t_stat:.1f}** over {len(ic)} months, {count} stocks.")
            st.write("This sample shows a statistically meaningful link." if t_stat >= 2 else
                     "This sample does not show reliable predictive power.")
            st.caption("Limits: uses today's Nifty 50 members (survivorship bias, which flatters results), "
                       "ignores taxes, and the index line excludes dividends. Past results do not predict returns.")
            st.download_button("Download monthly results", result.to_csv(), "stockmind_backtest.csv", "text/csv")
        except Exception as exc:
            st.error(f"Backtest could not run: {exc}")

else:
    st.subheader("About")
    st.write("StockMind AI is an educational research tool. Its score is rule-based, has limited "
             "testing (see Score backtest) and is not investment advice. Verify data before making any decision.")
