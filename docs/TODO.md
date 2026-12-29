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
  growth is a valid estimate.
- The discounted cash flow model converts figures that Yahoo has already altered.
  For NZX companies whose `financialCurrency` is not NZD, `totalCash` and
  `totalDebt` from `stock.info` are not in that currency. On 2026-12-29 they were
  1.7533 times the company's own balance sheet for SMI, MKR, MEX (AUD), CRP (CAD)
  and BIT (GBP, debt), the same multiplier whatever the currency.
  `discounted_cashflow.run` then multiplies them by the exchange rate again. The
  cash flow statement may be a separate problem: EBO, MHJ and ARB have fractional
  statement figures, and EBO's debt there is 1.22 times its ASX figure, so those
  statements may already be in NZD.
  Fifteen tickers report in another currency, and eight of them (ARB, CRP, EBO,
  MEX, MHJ, MKR, SMI, VNT) are not already excluded by sector. Until the units are settled, the
  safe choice is to score them 0. Otherwise take cash and debt from the balance
  sheet and find out which currency each statement is in. Row 13 of
  [the manual tests](manual-tests/discounted-cash-flow-model.md) checks this.
- The discounted cash flow model does not handle prices quoted in a minor unit,
  such as GBp (pence). No NZX stock needs it, but London listings would.
- Result files made before the discounted cash flow model was replaced (issue
  #45), including the `nz_stocks_*.csv` files in this repository, are not
  comparable with later ones. Don't compare scores across that change; run a
  new scan instead.
- A failed `stock.info` fetch (no connection, or a yfinance rate limit) still
  stops a full market scan. `master.run_analysis_one_stock` reads it without
  handling errors, and the discounted cash flow, Peter Lynch and dividend models
  each fetch it again. Only the dividend fetch is protected.
  Working within the rate limits (#8) makes this rarer but does not handle it.
