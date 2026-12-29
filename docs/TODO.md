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
- Bring back currency conversion in the discounted cash flow model once the units
  of Yahoo's figures are settled. Issue #45 asked for it, but for now a company
  whose `financialCurrency` differs from its trading `currency` scores 0, because
  converting gave wrong figures. Fifteen NZX tickers are in this position, and
  eight of them (ARB, CRP, EBO, MEX, MHJ, MKR, SMI, VNT) are not already excluded
  by sector. Of those, MHJ is the one that would otherwise pass, so it loses a
  point until this is done. What was seen on 2026-12-29:
  - `totalCash` and `totalDebt` from `stock.info` were 1.7533 times the company's
    own balance sheet for SMI, MKR, MEX (AUD), CRP (CAD) and BIT (GBP, debt), the
    same multiplier whatever the currency. Converting them applies a rate to
    figures Yahoo has already altered.
  - The cash flow statement may be a separate problem: EBO, MHJ and ARB have
    fractional statement figures, and EBO's debt there is 1.22 times its ASX
    figure, so those statements may already be in NZD. This is not proven.

  Before converting again, take cash and debt from the balance sheet (or confirm
  `stock.info` agrees with it) and find out which currency each statement is in.
  This compares the two for SMI, and should print `AUD 1.0 1.0` once they agree:

  ```
  python -c "import yfinance as yf; t = yf.Ticker('SMI.NZ'); i = t.info; b = t.quarterly_balance_sheet; print(i['financialCurrency'], round(i['totalDebt'] / b.loc['Total Debt'].iloc[0], 2), round(i['totalCash'] / b.loc['Cash Cash Equivalents And Short Term Investments'].iloc[0], 2))"
  ```
- The discounted cash flow model does not handle prices quoted in a minor unit,
  such as GBp (pence). No NZX stock needs it, but London listings would. They
  score 0 for now, since `GBp` differs from `GBP`. Handle this when conversion
  comes back.
- Nothing checks that `DCF_TERMINAL_GROWTH_RATE` is below `DCF_DISCOUNT_RATE` in
  `config.py`. If they are equal, the discounted cash flow model stops a scan
  with `ZeroDivisionError`. If it is higher, the end value is negative and the
  scores are meaningless, with no warning. Stopping with a clear message would
  fix both.
- The discounted cash flow model scores 0 when `totalDebt` is missing from
  `stock.info`. Check whether Yahoo leaves it out for debt-free NZX companies
  instead of giving 0. If it does, those companies lose a point however cheap
  they are.
- Result files made before the discounted cash flow model was replaced (issue
  #45), including the `nz_stocks_*.csv` files in this repository, are not
  comparable with later ones. Don't compare scores across that change; run a
  new scan instead.
- A failed `stock.info` fetch (no connection, or a yfinance rate limit) still
  stops a full market scan. `master.run_analysis_one_stock` reads it without
  handling errors, and the discounted cash flow, Peter Lynch and dividend models
  each fetch it again. Only the dividend fetch is protected.
  Working within the rate limits (#8) makes this rarer but does not handle it.
