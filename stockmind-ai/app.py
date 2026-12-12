import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from stockmind.universe import get_universe
from stockmind.market_data import get_price_history, get_stock_info
from stockmind.indicators import add_indicators, calculate_return_summary
from stockmind.scoring import calculate_stock_score, build_screener

st.set_page_config(
    page_title="StockMind AI",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container {padding-top: 1.7rem; padding-bottom: 3rem;}
    [data-testid="stMetric"] {
        background: rgba(120, 120, 120, 0.07);
        border: 1px solid rgba(120, 120, 120, 0.16);
        padding: 13px 15px;
        border-radius: 12px;
    }
    .small-muted {color: #8b929e; font-size: 0.88rem;}
</style>
""", unsafe_allow_html=True)

st.title("📈 StockMind AI")
st.caption("Quantitative stock research • NIFTY 50 • Early-access research prototype")

with st.sidebar:
    st.header("StockMind AI")
    page = st.radio("Navigate", ["Market overview", "Stock analysis", "Stock screener", "About"], key="nav")
    st.divider()
    period_label = st.selectbox(
        "Historical data period",
        ["6 Months", "1 Year", "2 Years", "5 Years"],
        index=1,
    )
    period_map = {"6 Months": "6mo", "1 Year": "1y", "2 Years": "2y", "5 Years": "5y"}
    period = period_map[period_label]
    st.caption("Market data is delayed / provider-dependent. Latest available trading session is shown.")

@st.cache_data(ttl=1800, show_spinner=False)
def load_universe():
    return get_universe()

@st.cache_data(ttl=900, show_spinner=False)
def load_history(ticker, selected_period):
    return get_price_history(ticker, selected_period)

@st.cache_data(ttl=3600, show_spinner=False)
def load_info(ticker):
    return get_stock_info(ticker)

universe = load_universe()
names = list(universe.keys())

def get_stock_frame(ticker):
    raw = load_history(ticker, period)
    return add_indicators(raw)

def metric_value(value, suffix=""):
    if value is None or pd.isna(value):
        return "N/A"
    return f"{value:,.2f}{suffix}"

if page == "Market overview":
    st.subheader("Market overview")
    st.write("A starting point for exploring NIFTY 50 companies and their recent price behaviour.")

    col1, col2 = st.columns([1, 2])
    with col1:
        st.metric("Stocks configured", len(universe))
        st.metric("Benchmark", "NIFTY 50")
    with col2:
        st.info(
            "This first release focuses on market prices and transparent technical indicators. "
            "Fundamental analysis, news intelligence, the full hybrid model and AI research assistant "
            "will be added in subsequent releases."
        )

    st.markdown("### Explore a company")
    chosen = st.selectbox("Select a NIFTY 50 company", names, key="overview_stock")
    if st.button("Open stock analysis", type="primary"):
        st.session_state["selected_stock"] = chosen
        st.session_state["nav"] = "Stock analysis"
        st.rerun()

    st.markdown("### NIFTY 50 companies in this build")
    universe_df = pd.DataFrame(
        [{"Company": name, "Yahoo Finance ticker": ticker} for name, ticker in universe.items()]
    )
    st.dataframe(universe_df, use_container_width=True, hide_index=True)

elif page == "Stock analysis":
    st.subheader("Individual stock analysis")
    default_stock = st.session_state.get("selected_stock", names[0])
    if default_stock not in names:
        default_stock = names[0]
    selected = st.selectbox("Choose a company", names, index=names.index(default_stock))
    ticker = universe[selected]

    try:
        with st.spinner(f"Retrieving {selected} market data..."):
            frame = get_stock_frame(ticker)
            info = load_info(ticker)
        if frame.empty or len(frame) < 2:
            st.warning("There is not enough price history to analyse this stock.")
            st.stop()

        latest = frame.iloc[-1]
        previous = frame.iloc[-2]
        close = float(latest["Close"])
        day_change = float(latest["Daily_Return"]) if pd.notna(latest["Daily_Return"]) else None
        returns = calculate_return_summary(frame)
        score = calculate_stock_score(frame)

        st.markdown(f"### {selected}")
        company_name = info.get("longName") or info.get("shortName") or selected
        st.caption(f"{company_name} · {ticker} · Latest available session: {frame.index[-1].strftime('%d %b %Y')}")

        a, b, c, d = st.columns(4)
        a.metric("Latest adjusted close", f"₹{close:,.2f}", f"{day_change:+.2f}%" if day_change is not None else None)
        b.metric("7 trading sessions", f"{returns.get('7 trading sessions', float('nan')):+.2f}%" if pd.notna(returns.get('7 trading sessions')) else "N/A")
        c.metric("30 trading sessions", f"{returns.get('30 trading sessions', float('nan')):+.2f}%" if pd.notna(returns.get('30 trading sessions')) else "N/A")
        d.metric("90 trading sessions", f"{returns.get('90 trading sessions', float('nan')):+.2f}%" if pd.notna(returns.get('90 trading sessions')) else "N/A")

        left, right = st.columns([2, 1])
        with left:
            st.markdown("#### Price trend")
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=frame.index, y=frame["Close"], name="Adjusted close", line=dict(width=2)))
            fig.add_trace(go.Scatter(x=frame.index, y=frame["SMA_20"], name="20-session average", line=dict(width=1)))
            fig.add_trace(go.Scatter(x=frame.index, y=frame["SMA_50"], name="50-session average", line=dict(width=1)))
            fig.update_layout(template="plotly_dark", height=430, margin=dict(l=10, r=10, t=25, b=10),
                              hovermode="x unified", yaxis_title="Price (INR)")
            st.plotly_chart(fig, use_container_width=True)
        with right:
            st.markdown("#### Preliminary score")
            st.metric("Technical score", f"{score['score']:.1f}/100", score["label"])
            st.caption("This is an experimental technical-only score, not a buy/sell signal or a validated forecast.")
            st.write("**Score components**")
            for label, value in score["components"].items():
                st.progress(int(round(value)), text=f"{label}: {value:.0f}/100")
            st.write("**Observations**")
            for item in score["observations"]:
                st.write(f"• {item}")

        st.markdown("#### Technical indicators")
        x1, x2, x3, x4 = st.columns(4)
        x1.metric("RSI (14)", metric_value(latest["RSI"]))
        x2.metric("MACD", metric_value(latest["MACD"]))
        x3.metric("20-session volatility", metric_value(latest["Volatility_20"], "%"))
        x4.metric("Volume", f"{int(latest['Volume']):,}" if pd.notna(latest["Volume"]) else "N/A")

        st.markdown("#### MACD and RSI")
        indicator_tab1, indicator_tab2 = st.tabs(["MACD", "RSI"])
        with indicator_tab1:
            macd_fig = go.Figure()
            macd_fig.add_trace(go.Scatter(x=frame.index, y=frame["MACD"], name="MACD"))
            macd_fig.add_trace(go.Scatter(x=frame.index, y=frame["MACD_Signal"], name="Signal"))
            macd_fig.update_layout(template="plotly_dark", height=300, margin=dict(l=10,r=10,t=20,b=10))
            st.plotly_chart(macd_fig, use_container_width=True)
        with indicator_tab2:
            rsi_fig = go.Figure()
            rsi_fig.add_trace(go.Scatter(x=frame.index, y=frame["RSI"], name="RSI"))
            rsi_fig.add_hline(y=70, line_dash="dash")
            rsi_fig.add_hline(y=30, line_dash="dash")
            rsi_fig.update_layout(template="plotly_dark", height=300, yaxis=dict(range=[0,100]), margin=dict(l=10,r=10,t=20,b=10))
            st.plotly_chart(rsi_fig, use_container_width=True)

        with st.expander("View historical data"):
            st.dataframe(frame.sort_index(ascending=False), use_container_width=True)

    except Exception as exc:
        st.error("We couldn't retrieve this stock's data right now.")
        st.code(str(exc))
        st.info("Try another company or try again later. The free data provider may temporarily limit requests.")

elif page == "Stock screener":
    st.subheader("NIFTY 50 stock screener")
    st.write("Ranks the configured universe using the same preliminary technical-only score.")
    if st.button("Run stock scan", type="primary"):
        results = []
        progress = st.progress(0, text="Starting scan...")
        for index, (company, ticker) in enumerate(universe.items()):
            try:
                data = get_stock_frame(ticker)
                result = calculate_stock_score(data)
                returns = calculate_return_summary(data)
                results.append({
                    "Company": company,
                    "Ticker": ticker,
                    "Technical score": round(result["score"], 1),
                    "Score label": result["label"],
                    "7-session return (%)": returns.get("7 trading sessions"),
                    "30-session return (%)": returns.get("30 trading sessions"),
                    "90-session return (%)": returns.get("90 trading sessions"),
                })
            except Exception:
                results.append({
                    "Company": company, "Ticker": ticker, "Technical score": None,
                    "Score label": "Data unavailable", "7-session return (%)": None,
                    "30-session return (%)": None, "90-session return (%)": None,
                })
            progress.progress((index + 1) / len(universe), text=f"Analysing {company} ({index+1}/{len(universe)})")
        progress.empty()
        result_df = pd.DataFrame(results).sort_values("Technical score", ascending=False, na_position="last")
        st.session_state["screener_results"] = result_df

    if "screener_results" in st.session_state:
        result_df = st.session_state["screener_results"]
        st.dataframe(result_df, use_container_width=True, hide_index=True)
        st.download_button("Download scan as CSV", result_df.to_csv(index=False), "stockmind_nifty50_scan.csv", "text/csv")
    else:
        st.info("Select **Run stock scan** to analyse the configured NIFTY 50 universe. This may take a little time because each stock is retrieved separately.")

else:
    st.subheader("About StockMind AI")
    st.markdown("""
    **StockMind AI** is an educational stock-research prototype designed to combine
    quantitative analysis with an explainable AI research assistant.

    ### Current release
    - Historical price retrieval using Yahoo Finance via `yfinance`.
    - Price returns, moving averages, RSI, MACD and rolling volatility.
    - A transparent preliminary technical score.
    - A NIFTY 50 stock analysis screen and basic screener.

    ### Planned releases
    - Fundamental analysis and sector-relative comparisons.
    - Financial news and corporate-announcement retrieval.
    - Research-backed hybrid scoring and ML experimentation.
    - Walk-forward backtesting and benchmark evaluation.
    - AI research assistant with tool calling and cited sources.

    ### Important
    This application is for educational research and decision support only.
    Scores are experimental, are not probabilities of returns, and are not investment advice.
    Data may be delayed, incomplete or temporarily unavailable. Always independently verify
    information before making financial decisions.
    """)

st.divider()
st.caption("StockMind AI · Research prototype · Not investment advice")
