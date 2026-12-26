# To do

Known follow-ups that have no GitHub issue yet.

- The discounted cash flow model crashes with `ZeroDivisionError` when a stock's
  free cash flow is exactly 0 (`market_cap/free_cash_flow` in
  `discounted_cashflow.run`). This would stop a full market scan.
- A failed `stock.info` fetch (no connection, or a yfinance rate limit) still
  stops a full market scan. `master.run_analysis_one_stock` reads it without
  handling errors, and the discounted cash flow, Peter Lynch and dividend models
  each fetch it again. Only the dividend fetch is protected.
  Working within the rate limits (#8) makes this rarer but does not handle it.
