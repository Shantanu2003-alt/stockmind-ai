# StockMind AI

**AI-powered Quantitative Stock Research Platform**

StockMind AI is an educational research prototype for exploring NIFTY 50 stocks using market data and transparent quantitative calculations.

## Current release

- NIFTY 50 constituent retrieval from the Nifty Indices CSV, with a fallback list.
- Historical daily prices using `yfinance`.
- Adjusted closing-price analysis.
- 7, 30, 90 and 180 trading-session returns.
- 20, 50 and 200-session moving averages.
- RSI, MACD, rolling volatility, drawdown and volume ratio.
- Interactive Plotly charts.
- A preliminary technical-only score with visible component scores.
- Basic NIFTY 50 screener and CSV export.

## Important scope note

The current score is an **experimental technical-only score**. It is not the final hybrid model, does not represent a probability of positive returns, and is not a buy/sell recommendation. Fundamental analysis, market regime analysis, news intelligence, ML validation, RAG and the AI research assistant are planned future modules.

## Run locally (optional)

1. Install Python 3.11 or newer.
2. Open a terminal in this folder.
3. Create and activate a virtual environment.
4. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. Start the app:

   ```bash
   streamlit run app.py
   ```

## Deploy using GitHub and Streamlit Community Cloud

1. Download and extract the project ZIP.
2. Create a new **public or private** GitHub repository named `stockmind-ai`.
3. On GitHub, choose **Add file → Upload files**.
4. Open the extracted `stockmind-ai` folder on your computer and upload its contents (including `app.py`, `requirements.txt`, `stockmind/`, and `tests/`). Do not upload the ZIP file itself as the only repository file.
5. Commit the uploaded files to the `main` branch.
6. Sign in to Streamlit Community Cloud at https://share.streamlit.io/.
7. Choose **Create app**, select the repository, branch `main`, and main file path `app.py`.
8. Deploy.

No API key is required for the initial prototype. The app retrieves market data through `yfinance`, and the data provider may rate-limit or temporarily fail.

## Project structure

```text
stockmind-ai/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── stockmind/
│   ├── __init__.py
│   ├── universe.py
│   ├── market_data.py
│   ├── indicators.py
│   └── scoring.py
└── tests/
    ├── test_indicators.py
    └── test_scoring.py
```

## Data and usage considerations

- The NIFTY 50 constituent list is retrieved from Nifty Indices when the endpoint is accessible. A fallback list is included and may become outdated.
- Yahoo Finance data accessed through `yfinance` is suitable for experimentation, not a guaranteed or licensed production feed.
- Check the terms and licensing of every data source before redistribution or commercial use.
- Prices, corporate actions, timestamps and coverage should be independently checked before relying on analysis.
- This application is for educational research and decision support only. It is not investment advice.

## Roadmap

1. Data validation, caching and provider abstraction.
2. Fundamental and sector-relative analysis.
3. Research-backed hybrid scoring methodology.
4. ML experiments with walk-forward validation.
5. Financial news and corporate announcement retrieval.
6. LangGraph research assistant with grounded tool calls and citations.
7. Backtesting with transaction costs and benchmark comparisons.
8. Production deployment and monitoring.
