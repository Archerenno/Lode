# Fix the cost-of-equity formula in the dividend discount model

## Source

Issue #5. Scope: `dividend_discount.py`, `config.py`. It depends on #1 (merged).
WACC itself is #12.

## Acceptance criteria

- [ ] `cost_of_equity = rf + beta * (expected_market_return - rf)`, with the expected market return (8%) as a named config value.
- [ ] The DDM variable is renamed from `wacc` to `cost_of_equity`: DDM discounts at the cost of equity, not WACC (see #12).
- [ ] If cost of equity ≤ dividend growth, the Gordon growth model is invalid: return fail or not applicable, not a negative or infinite value.
- [ ] Tests: rf 4.8%, β 1.0 → 8.00%; rf 4.8%, β 1.2 → 8.64%.

## Approach

- `config.py`: add `EXPECTED_MARKET_RETURN = 0.08`.
- `dividend_discount.py`: correct the formula and rename `wacc`. `calc_value`
  returns `None` (not applicable) when the model is invalid, so no caller can get
  a negative or infinite value. `run` scores that as a fail (0), because the
  score is a count of passed screens.
- "Equal" is compared with a float tolerance: rounding can leave cost of equity
  a hair above an equal growth rate, which would give an enormous value.

## Assumptions

- ASSUMED: "not applicable" is `None` from `calc_value` and 0 from `run` (because the existing screens score only 0 or 1).
- ASSUMED: the 8% analyst-growth fallback in `master.py` stays a literal (because it is a growth estimate, not the expected market return this issue names).
