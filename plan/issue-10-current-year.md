# Stop hardcoding the current year (#10)

## Source
Issue #10. Depends on #1 (test harness), already merged.

## Acceptance criteria
- [ ] "Last 5 complete years" is derived from today's date; the partial current year is excluded (document the choice of calendar vs fiscal year).
- [ ] Projection loops use a horizon constant (e.g. `YEARS = 10`) instead of year literals.
- [ ] Tests freeze the date.

## Approach
- `dividend_discount.py`: build the year keys from today's year and a
  `DIVIDEND_YEARS = 5` constant. Change only the lines that name a year, because
  open PRs #33 and #34 edit the same function.
- Calendar years, not fiscal years: the dividend history gives a date per
  payment and no company year end. Say so in the function docstring and README.
- `discounted_cashflow.py`: `YEARS = 10` drives both loops and the terminal
  value discount, which is the same horizon.
- `tests/conftest.py`: an autouse fixture freezes `datetime.date.today()`, so no
  new dependency. The default date keeps the 2020-2024 test data valid,
  including the tests in #33 and #34.

## Assumptions
- ASSUMED: calendar years (because ex-dividend dates are all the model has, and the old code already grouped by calendar year).
- ASSUMED: "today" is the local date of the machine running the scan (because the project has no time zone setting).
- ASSUMED: the year that has just ended counts as complete from 1 January (because the criterion asks for complete years, with no reporting lag).
- ASSUMED: year counts in `investing_PH.py` and `investing_w_tom.py` stay as they are (because they are not calendar year literals and the issue does not name them).
