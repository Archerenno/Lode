# Testing and evaluation

Manual test tables for each feature are in [manual-tests/](manual-tests/).

## Local verification setup

- Start: none, this is a command-line app. Install once from the repo root: `python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt` (on Windows activate with `.venv\Scripts\activate`)
- Ready when: the install command exits 0
- Startup timeout: 120 s
- Base URL: none
- Allowed hosts: localhost, 127.0.0.1, query1.finance.yahoo.com, query2.finance.yahoo.com, fc.yahoo.com, guce.yahoo.com (read-only market data, used by the single-stock analysis only)
- Test accounts: none
- Verify: on

### Full test suite

From the repo root, with the environment active:

```
python -m pytest
```

The tests use made-up stock data and block network access, so they run offline.

### Single-stock analysis

Needs access to Yahoo Finance.

```
python -c "import master, yfinance as yf; print(master.run_analysis_one_stock(yf.Ticker('FCG.NZ'), 0.0478, 5.9))"
```

The arguments are the ticker (NZX symbols end in `.NZ`), the 10-year treasury
yield as a fraction (0.0478 is 4.78%) and the AAA bond yield as a percentage
(5.9 is 5.9%). It prints a row of ticker, company name and value score (0 to 6).
Scores change with live market data, and the open valuation bugs (#5, #6) mean
they should not be relied on yet.

`python master.py` runs the built-in FCG.NZ sample instead. It passes the AAA
bond yield as a fraction, which is part of #6.
