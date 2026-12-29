# To do

Known follow-ups that have no GitHub issue yet.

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
  growth is a valid estimate. Yahoo returns NaN for some real stocks (FCG and USF,
  for example). Their scan snapshots show `growth_estimate` as `null` with
  `growth_is_default` false, next to passes from these two models that should not
  be trusted.
- The discounted cash flow model crashes with `ZeroDivisionError` when a stock's
  free cash flow is exactly 0 (`market_cap/free_cash_flow` in
  `discounted_cashflow.run`). This would stop a full market scan. The snapshot
  keeps the stocks already finished, but not the one that crashed or any after it.
- A failed `stock.info` fetch (no connection, or a yfinance rate limit) still
  stops a full market scan. `master.run_analysis_one_stock` reads it without
  handling errors, and the discounted cash flow, Peter Lynch and dividend models
  each fetch it again. Only the dividend fetch is protected.
  As above, the snapshot keeps only the stocks already finished.
  Working within the rate limits (#8) makes this rarer but does not handle it.
- A ticker counts as unknown when `master.is_valid_ticker` gets an empty price
  history for the day. If that happens for another reason, the snapshot has
  `"found": false` and none of that stock's inputs, which may not be recoverable
  later.
