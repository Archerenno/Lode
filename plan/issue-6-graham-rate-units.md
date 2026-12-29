# Plan: Graham formula rate units (#6)

## Source
Issue #6. No epic or scope document. Depends on #1 (merged).

## Acceptance criteria
- [ ] One unit convention for rates across the codebase (documented), converted at the formula.
- [ ] The single-stock and full-market paths give the same value for the same inputs.
- [ ] The unused constants `PE_NO_GROWTH` and `AVG_AA_BOND_YIELD_PERCENT` are either used in the formula or removed.
- [ ] Test: EPS 2.00, g 8%, Y 5.9% → V = 2 × 24.5 × 4.4 / 5.9 ≈ **36.54**, buy price at 30% margin ≈ **25.58**.

## Approach
- Convention: every rate in code is a decimal fraction (0.059 is 5.9%). Growth from
  yfinance, the treasury yield, cost of equity and the margin of safety already are.
- `benjamin_graham.py`: convert growth and bond yield to percentages inside the
  formula. Remove `PE_NO_GROWTH` (the formula uses 8.5, so using 7 would change the
  result). Use the 4.4 constant under a correct name (it is an AAA yield, not AA).
- `master.py`: `evaluate_market` divides the typed AAA percentage by 100, as it
  already does for the treasury yield. The sample call's 0.059 is then correct.
- Document the convention in `README.md`, and fix the single-stock command in
  `docs/TESTING_AND_EVALUATION.md`, which would otherwise pass the wrong unit.

## Assumptions
ASSUMED: decimal fractions are the convention, not percentages (because most of the code and yfinance's growth estimate already use them).
ASSUMED: the prompts keep asking for percentages and convert at input (because that is what users type today).
ASSUMED: using one-year analyst growth as Graham's g is left unchanged (because the issue covers units only).
