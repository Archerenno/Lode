# Plan: DCF end value is circular, ignores debt, and runs on banks

## Source
Issue #45 (`Archerenno/Lode`), depends on #10 (merged). Related: #11, #12, #18.

## Acceptance criteria
- [ ] FCF 100, cash 50, debt 200: 13.1524 x 100 + 50 - 200 = **1165.24**, buy below **815.67**. Market cap 815 passes and 816 fails.
- [ ] FCF 100, cash 0, debt 1500: equity value **-184.76**, fails at any price.
- [ ] Doubling the market cap leaves the equity value unchanged.
- [ ] ~~FCF 100 in AUD with a made-up rate of 1.10 gives the same result as FCF 110 in NZD.~~
  Superseded, see "Requirement changed by the human" below.
- [ ] Added by that change: a stock that passes when its reporting and trading
  currencies match scores 0 when they differ, in either direction, and no
  exchange rate is requested.
- [ ] Each case under "When it doesn't apply" has a test, and FCF of 0 no longer crashes.
- [ ] README and `docs/TODO.md` updated, noting that scores from before and after are not comparable.

## Requirement changed by the human
The issue asked for conversion: "the reporting and trading currencies differ and
no exchange rate is available. Otherwise convert FCF, cash and debt to the
trading currency." That was built first. In review of PR #46 the human replaced
it: for now, score stocks that report in a different currency from the one they
trade in as 0 on this model. This knowingly departs from the issue.

Why: on live data Yahoo's cash and debt were not in the currency it names, so
converting them gave wrong figures (sections 5.1 and 8 of
`docs/summaries/46_dcf-end-value.md`). Bringing conversion back is recorded in
`docs/TODO.md`. The rest of the issue still applies.

## Approach
- `config.py`: `DCF_GROWTH_RATE`, `DCF_DISCOUNT_RATE`, `DCF_TERMINAL_GROWTH_RATE`.
- `discounted_cashflow.py`: one `equity_value(fcf, cash, debt)` replaces the two
  growth cases, the price/FCF end value and `value_range`/`result`. It does not
  take the market cap, so the value cannot depend on the price. `YEARS` stays.
- Currencies: `info["financialCurrency"]` must equal `info["currency"]`, else
  score 0. No conversion and no exchange rate request.
- Not applicable cases score 0. Reasons wait for #11.
- Existing made-up stocks in the tests get the new fields and a market cap low
  enough to pass the stricter model.

## Assumptions
- ASSUMED: a missing sector scores 0 (because the model cannot confirm the stock is not a bank).
- ASSUMED: a missing reporting or trading currency scores 0 (because it cannot be told whether the figures match the share price).
- ASSUMED: a market cap of zero or below counts as missing (because it is not a real price and would pass).
- ASSUMED: currency codes are compared exactly, so minor-unit codes such as GBp differ from GBP and score 0 (because that is the safe result, and the project screens the NZX).
