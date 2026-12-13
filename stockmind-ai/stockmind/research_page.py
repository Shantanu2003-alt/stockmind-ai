import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from stockmind import backtest as bt
from stockmind.ml import walk_forward, compare, MODELS, FEATURE_SETS
from stockmind import membership
from stockmind.market_data import get_many, get_price_history

@st.cache_data(ttl=86400, show_spinner="Building test history, about a minute...")
def load_panel():
    tickers = membership.all_tickers()
    frames = get_many(tickers, period="5y")
    if len(frames) < 40:
        raise ValueError(f"Only {len(frames)} of {len(tickers)} stocks downloaded. Try again later.")
    panel = bt.build_panel(frames)
    try:
        nifty = get_price_history("^NSEI")["Close"]
    except Exception:
        nifty = None
    return panel, nifty

@st.cache_data(ttl=86400, show_spinner="Training models month by month...")
def load_model(panel, name, features):
    return walk_forward(panel, name, features)

@st.cache_data(ttl=86400, show_spinner="Comparing all models, up to a few minutes...")
def load_comparison(panel):
    return compare(panel)

def show_portfolio(panel, column, nifty, top_n, cost, missing):
    result = bt.portfolio(panel, column, top_n, cost, missing)
    st.caption(f"Picks with no valid exit price: {result['missing'].sum()}")
    if nifty is not None:
        result["Nifty 50 index"] = [nifty.asof(e) / nifty.asof(s) - 1 for s, e in zip(result["start"], result.index)]
    lines = [c for c in ("Strategy", "Equal weight", "Nifty 50 index") if c in result]
    fig = go.Figure([go.Scatter(x=result.index, y=100 * (1 + result[c]).cumprod(), name=c) for c in lines])
    fig.update_layout(height=380, yaxis_title="Value of ₹100", legend=dict(orientation="h"), margin=dict(t=20))
    st.plotly_chart(fig, width="stretch")
    stats = pd.DataFrame({c: bt.summarise(result[c]) for c in lines})
    st.dataframe(stats.apply(lambda col: [f"{v:.2f}" if i == "Sharpe ratio" else f"{v:.1%}"
                                          for i, v in col.items()]), width="stretch")
    st.download_button("Download monthly results", result.to_csv(), f"{column}_backtest.csv", "text/csv")

def render():
    st.subheader("Research lab: does the score work?")
    a, b = st.columns(2)
    top_n = a.slider("Stocks held", 5, 20, 10)
    cost = b.slider("Trading cost per buy or sell (%)", 0.0, 0.5, 0.2, 0.05) / 100
    members = st.radio("Stocks eligible each month", ["Index members at the time", "Today's members (biased)"],
                       horizontal=True)
    missing = st.selectbox("If a pick has no exit price, assume a return of", [0.0, -0.25, -1.0],
                           format_func=lambda x: f"{x:.0%}")
    if st.button("Run research", type="primary"):
        st.session_state["run_lab"] = True
    if not st.session_state.get("run_lab"):
        return
    try:
        full, nifty = load_panel()
        if members.startswith("Index"):
            panel = membership.point_in_time(full)
        else:
            current = {f"{s}.NS" for s in membership.members_on(pd.Timestamp.now())}
            panel = full[full["ticker"].isin(current) & (full["signal"] >= membership.START)]
        t1, t2, t3 = st.tabs(["Backtest", "Score validation", "Machine learning"])
        with t1:
            show_portfolio(panel, "score", nifty, top_n, cost, missing)
            if members.startswith("Index"):
                with st.expander("Data coverage: members that could not be scored"):
                    st.dataframe(membership.coverage(panel), width="stretch", hide_index=True)
        with t2:
            st.write("Results by holding period. A t-statistic near 2 or more suggests a real link.")
            st.dataframe(bt.horizon_table(panel, "score", top_n).round(3), width="stretch")
            st.write("Average next-month return by score group (1 = lowest, 5 = highest)")
            st.bar_chart(bt.quintiles(panel) * 100, y_label="% per month")
            st.write("Weight experiments. Trust a preset only if it holds up in the later months too.")
            st.dataframe(bt.compare_weights(panel).round(3), width="stretch")
        with t3:
            name = st.selectbox("Model", list(MODELS))
            features = st.selectbox("Features", list(FEATURE_SETS), index=1)
            predicted = load_model(panel, name, features)
            st.write("Every prediction is out-of-sample. Compare the model with the rule score over the same months.")
            table = pd.concat({"Model": bt.horizon_table(predicted, "prediction", top_n)["1 month"],
                               "Rule score": bt.horizon_table(predicted, "score", top_n)["1 month"]}, axis=1)
            st.dataframe(table.round(3), width="stretch")
            show_portfolio(predicted, "prediction", nifty, top_n, cost, missing)
            st.write("**All models and feature sets, out-of-sample IC by period**")
            if st.toggle("Run full comparison"):
                st.dataframe(load_comparison(panel).round(3), width="stretch")
                st.caption("A difference smaller than the margin is probably noise. Picking the best cell "
                           "after seeing this table overstates how well it will do next.")
        st.caption("Limits: "
                   "some removed stocks may lack price data, no taxes, "
                   "short history, index excludes dividends. Sharpe assumes a 6.5% risk-free rate.")
    except Exception as exc:
        st.error(f"Research could not run: {exc}")
