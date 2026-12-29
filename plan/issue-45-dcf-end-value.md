# Plan: DCF end value is circular, ignores debt, and runs on banks

## Source
Issue #45 (`Archerenno/Lode`), depends on #10 (merged). Related: #11, #12, #18.

## Acceptance criteria
- [ ] FCF 100, cash 50, debt 200: 13.1524 x 100 + 50 - 200 = **1165.24**, buy below **815.67**. Market cap 815 passes and 816 fails.
- [ ] FCF 100, cash 0, debt 1500: equity value **-184.76**, fails at any price.
- [ ] Doubling the market cap leaves the equity value unchanged.
- [ ] FCF 100 in AUD with a made-up rate of 1.10 gives the same result as FCF 110 in NZD.
- [ ] Each case under "When it doesn't apply" has a test, and FCF of 0 no longer crashes.
- [ ] README and `docs/TODO.md` updated, noting that scores from before and after are not comparable.

## Approach
- `config.py`: `DCF_GROWTH_RATE`, `DCF_DISCOUNT_RATE`, `DCF_TERMINAL_GROWTH_RATE`.
- `discounted_cashflow.py`: one `equity_value(fcf, cash, debt)` replaces the two
  growth cases, the price/FCF end value and `value_range`/`result`. It does not
  take the market cap, so the value cannot depend on the price. `YEARS` stays.
- Conversion: reporting currency is `info["financialCurrency"]`, trading
  currency is `info["currency"]`. The rate is `regularMarketPrice` of the
  `<reporting><trading>=X` ticker (trading units per reporting unit). FCF, cash
  and debt are converted; market cap is already in the trading currency. The
  rate is fetched only when the currencies differ and the model otherwise applies.
- Not applicable cases score 0. Reasons wait for #11.
- Existing made-up stocks in the tests get the new fields and a market cap low
  enough to pass the stricter model.

## Assumptions
- ASSUMED: a missing sector scores 0 (because the model cannot confirm the stock is not a bank).
- ASSUMED: a missing reporting or trading currency scores 0 (because it cannot be told whether conversion is needed).
- ASSUMED: a market cap of zero or below counts as missing (because it is not a real price and would pass).
- ASSUMED: a failed or unusable exchange rate fetch means no rate is available, so the stock scores 0 and a message is printed (because one bad fetch should not stop a market scan).
- ASSUMED: minor-unit currencies such as GBp are not handled (because the project screens the NZX).
