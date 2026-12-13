# stockmind-ai
AI-powered Quantitative Stock Research Platform:
https://stockmind-ai-shantanu.streamlit.app/

StockMind AI is an educational research prototype for exploring NIFTY 50 stocks using market data and transparent quantitative calculations.

Educational research app for Indian stocks. Run with streamlit run app.py.

Features
Nifty 50, Nifty 500 and a broad NSE list, with BSE prices and manual symbol entry
Chart periods from 1 week to 5 years
Stock analysis, two-stock comparison, screener and Google News headlines
Scoring formula
Part	Weight	Rule
Momentum	35%	6-month and 12-month (latest month skipped) return divided by volatility, mapped with 50 + 50 tanh(z)
Trend	25%	Share passed: price > 50 DMA, price > 200 DMA, 50 DMA > 200 DMA, 200 DMA rising over 21 sessions
Risk	20%	Average of 100 - 2 x (60-day volatility - 15) and 100 + 2.5 x (drawdown from 52-week high)
Timing	10%	Average of 100 - 2.5 x abs(RSI - 55) and 100 if MACD histogram > 0, else 0
Liquidity	10%	Median 20-day traded value on a log scale: (log10(value) - 6) x 100/3
All parts are limited to 0-100. 65 and above is Stronger, 45 to 65 Mixed, below 45 Weaker. At least 130 sessions are needed; under 221, Trend uses the 50 DMA check only.

The weights are design choices. They have not been backtested, and fundamentals are not included. Not investment advice.

Data
Official NSE list files are tried first; data/ holds a snapshot (December 2026) used if they are unreachable, copied from the public repository nrt32/nifty500-llm-analyst. Prices come from yfinance.
