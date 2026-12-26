# Plan: dividend model crash on a failed or missing dividend fetch

## Source
Issue #2. Out of scope: #4, #5, #6 (other valuation maths).

## Acceptance criteria
- [ ] Root cause recorded in the PR.
- [ ] No dividends, zero dividends in some years, and a failed dividend fetch all give a dividend-model result of "not applicable" (or 0), never a crash.
- [ ] Regression test for each case.

## Reproduced (yfinance 1.9.0, default config)
A failed `stock.dividends` fetch can:
- raise `curl_cffi` `ConnectionError` or `Timeout`, or `YFRateLimitError`, which `get_stock_data` does not catch;
- return `None`, giving `AttributeError` on `.items()`;
- return an empty Series, which is already handled.

A `TypeError` from the fetch leads to `UnboundLocalError`, as the issue suspects.
Empty and zero-year dividends already return 0.

## Approach
- `dividend_discount.py`, `get_stock_data`: wrap only the `stock.dividends`
  access in `except Exception` (the failure types are unrelated classes), treat
  `None` as a failure, and return early with `no_div=True` so no further
  request is made for that stock. Aggregation stays outside the `try`, so a bug
  there is not hidden as "not applicable".
- Tests go through `dividend_discount.run` and `master.run_analysis_one_stock`.

## Assumptions
- ASSUMED: "not applicable" is returned as 0, the existing convention for a screen that cannot run (because `master.py` sums the results).
- ASSUMED: the divide-by-zero or negative denominator in `calc_value` is left to #5 (because #5 has its own criterion for it, and a dividend history with a zero year never reaches `calc_value`).
- ASSUMED: `stock.info` failures are out of scope (because the criterion covers the dividend fetch, and `master.py` reads `info` before any model runs).
