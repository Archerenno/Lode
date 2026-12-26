# To do

Known follow-ups that have no GitHub issue yet.

- The discounted cash flow model crashes with `ZeroDivisionError` when a stock's
  free cash flow is exactly 0 (`market_cap/free_cash_flow` in
  `discounted_cashflow.run`). This would stop a full market scan.
- The dividend discount model gives very large values when dividend growth is
  only just below the cost of equity. At an 8% cost of equity, a 1.00 dividend
  has a buy price of 24.50 at 5% growth but 755.30 at 7.9%, so such a stock
  passes at almost any price. Consider requiring a minimum gap or capping the
  growth rate (`calc_value` in `dividend_discount.py`).
