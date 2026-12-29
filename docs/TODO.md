# To do

Known follow-ups that have no GitHub issue yet.

- The discounted cash flow model crashes with `ZeroDivisionError` when a stock's
  free cash flow is exactly 0 (`market_cap/free_cash_flow` in
  `discounted_cashflow.run`). This would stop a full market scan.
- The Graham model uses yfinance's one-year growth estimate as its growth input,
  with no upper limit, although Graham's formula expects long-term growth. Since
  #6 each percentage point of growth adds 2 to the multiplier (8.5 at zero
  growth), so a one-off profit rebound can produce a very high value. Consider a
  cap; #17 looks for a source of 5-year estimates.
- A missing growth estimate can arrive from yfinance as `NaN` instead of an error
  (seen for FCG.NZ), so the 8% fallback in `master.run_analysis_one_stock` is
  skipped. With `NaN`, the Graham and InvestingPH checks pass at any price, and
  so does Peter Lynch if the stock has a dividend yield. Treat `NaN` as missing.
