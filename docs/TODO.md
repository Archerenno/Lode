# To do

Known follow-ups that have no GitHub issue yet.

- The discounted cash flow model crashes with `ZeroDivisionError` when a stock's
  free cash flow is exactly 0 (`market_cap/free_cash_flow` in
  `discounted_cashflow.run`). This would stop a full market scan.
