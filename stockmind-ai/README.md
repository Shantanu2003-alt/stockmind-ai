# StockMind AI
Educational research app for Indian stocks. Run with `streamlit run app.py`.

## Features
- Nifty 50, Nifty 500 and a broad NSE list, with BSE prices and manual symbol entry
- Chart periods from 1 week to 5 years
- Stock analysis, two-stock comparison, screener and Google News headlines

## Scoring formula
| Part | Weight | Rule |
|---|---|---|
| Momentum | 35% | 6-month and 12-month (latest month skipped) return divided by volatility, mapped with 50 + 50 tanh(z) |
| Trend | 25% | Share passed: price > 50 DMA, price > 200 DMA, 50 DMA > 200 DMA, 200 DMA rising over 21 sessions |
| Risk | 20% | Average of 100 - 2 x (60-day volatility - 15) and 100 + 2.5 x (drawdown from 52-week high) |
| Timing | 10% | Average of 100 - 2.5 x abs(RSI - 55) and 100 if MACD histogram > 0, else 0 |
| Liquidity | 10% | Median 20-day traded value on a log scale: (log10(value) - 6) x 100/3 |

All parts are limited to 0-100. 65 and above is Stronger, 45 to 65 Mixed, below 45 Weaker.
At least 130 sessions are needed; under 221, Trend uses the 50 DMA check only.

The weights are design choices, not fitted to past data.

## Research lab
- **Backtest:** monthly, Nifty 50 members as of each date (changes since September 2022, in `membership.py`), score at month-end, trade at the next close, costs on traded value.
- **Validation:** IC and hit rate over 1, 3 and 6 months, returns by score group, and weight presets on earlier and later months.
- **Machine learning:** ridge regression and random forest predict next-month return rank from the three feature sets. Walk-forward with a one-month gap, compared across halves and calendar years against the rule score.
- **Missing data:** prices are never carried forward; entry and exit need a price on that date, and missing exits are counted with a chosen assumed return.
- **Limits:** survivorship bias is reduced, not eliminated (removed or renamed stocks may have no Yahoo data; see the coverage table), history is short, no taxes. Trying many settings can produce lucky results.

## AI research assistant (optional)
Sends the score, returns, fundamentals and headlines to the Claude API using the visitor's own key. News tone and summary are based on headlines only.

## Fundamental health check
A company is ranked (percentile) against up to 10 Nifty 500 peers in its industry.
Quality 40% (ROE, profit margin, operating cash flow margin, debt to equity), Growth 30% (revenue, earnings), Valuation 30% (P/E, P/B).
Debt and cash flow margin are skipped for financial companies, as NSE's Quality indices do. Unlike those indices, it does not use
5-year earnings variability. It is separate from the technical score.
Not investment advice.

## Data
Official NSE list files are tried first; `data/` holds a snapshot (December 2026) used if they are unreachable,
copied from the public repository nrt32/nifty500-llm-analyst. Prices come from yfinance.
