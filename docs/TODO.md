# To do

Known follow-ups. Most have no GitHub issue yet; an entry names the issue if one covers it.

- The unit of yfinance's `dividendYield` has not been checked against a real
  ticker. `peter_lynch.get_stock_data` treats it as a percentage (2.5 means
  2.5%). Row 7 of
  [the manual tests](manual-tests/unusable-earnings-and-dividend-yield.md)
  settles it; remove this entry once that row passes. If the value is a fraction,
  yields are understated 100 times, which can fail a stock but never pass one.
  From reading the yfinance 1.9.0 source, not seen happening: `info` merges two
  Yahoo requests, so if one fails quietly the yield could come from the other,
  possibly in a different unit.
- A NaN growth estimate passes the Benjamin Graham and InvestingPH models,
  because every comparison with NaN is false and both fall through to a pass.
  Peter Lynch already fails such a stock with `inputs.is_finite_number`, and the
  same check would fix these two. Don't use `is_positive_number`, since negative
  growth is a valid estimate. #44 now covers Graham and #41 covers InvestingPH.
  A NaN `trailingEps` passes Graham the same way, which neither issue mentions.
- The discounted cash flow model crashes with `ZeroDivisionError` when a stock's
  free cash flow is exactly 0 (`market_cap/free_cash_flow` in
  `discounted_cashflow.run`). This would stop a full market scan.
- The Graham model uses yfinance's one-year growth estimate as its growth input,
  with no upper limit, although Graham's formula expects long-term growth. Since
  #6 each percentage point of growth adds 2 to the multiplier (8.5 at zero
  growth), so a one-off profit rebound can produce a very high value. Consider a
  cap; #17 looks for a source of 5-year estimates. #44 now covers the cap.
- A failed `stock.info` fetch (no connection, or a yfinance rate limit) still
  stops a full market scan. `master.run_analysis_one_stock` reads it without
  handling errors, and the discounted cash flow, Peter Lynch and dividend models
  each fetch it again. Only the dividend fetch is protected.
  Working within the rate limits (#8) makes this rarer but does not handle it.
