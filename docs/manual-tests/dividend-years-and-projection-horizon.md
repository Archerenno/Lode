# Dividend years and projection horizon

The dividend discount model totals dividends for the last five complete calendar
years. The cash flow model projects ten years ahead.

- Each dividend counts in the year of the date Yahoo Finance gives it, which is
  the ex-dividend date. One that goes ex-dividend in December and is paid in
  January counts in the earlier year. Company year ends are not in that data, so
  fiscal years are not used.
- "Today" is the local date of the computer running the scan. A year counts as
  complete from the following 1 January, so the same stock can score differently
  on 31 December and 1 January.
- The automated tests run as if today were 15 June 2025. The freeze does not reach
  a module that uses `from datetime import date`, as `master.py` does for the CSV
  file name.
- `investing_PH.py` and `investing_w_tom.py` still type in their own five and ten
  year lengths. They are not dates, so they do not go stale, and were left as they
  were.

Set up the environment as described in
[Local verification setup](../TESTING_AND_EVALUATION.md#local-verification-setup)
and run each command from the repo root with it active, in Bash (Git Bash on
Windows). Only the last row needs Yahoo Finance.

| Functionality | How to simulate/test | Expected output | Mode |
|---|---|---|---|
| The model uses the five years before this one, and leaves this year out | `python -c "import datetime, types, dividend_discount as d; y = datetime.date.today().year; paid = {f'{y-n}-06-01': n for n in range(8)}; d.yf.Ticker = lambda s: types.SimpleNamespace(dividends=paid, info={}); print(d.get_stock_data('X', 0.05)[0])"` (each made-up dividend equals how many years ago it was) | Prints `[5, 4, 3, 2, 1]`. A `0` would mean this year was counted, a `6` that the window starts too early | cli |
| The window moves on 1 January | `python -c "import datetime as r, types, dividend_discount as d; paid = {f'{y}-06-01': y for y in range(2015, 2035)}; d.yf.Ticker = lambda s: types.SimpleNamespace(dividends=paid, info={}); f = lambda *a: (setattr(d, 'dt', types.SimpleNamespace(date=types.SimpleNamespace(today=lambda: r.date(*a)))), print(d.get_stock_data('X', 0.05)[0])); f(2026, 12, 31); f(2027, 1, 1)"` (each made-up dividend equals its year) | Prints `[2021, 2022, 2023, 2024, 2025]`, then `[2022, 2023, 2024, 2025, 2026]` | cli |
| The cash flow projection is ten years long, and one setting changes it | `python -c "import config, discounted_cashflow as d; config.DCF_GROWTH_RATE = 0.15; print(round(d.equity_value(100, 0, 0))); d.YEARS = 5; print(round(d.equity_value(100, 0, 0)))"` | Prints `1820`, then `1320` | cli |
| No year is written into the code | `git grep -nE "20[0-9][0-9]" -- '*.py' ':!tests'` | Prints nothing and exits 1 | cli |
| The README says which kind of year is used | `grep "last five complete calendar years" README.md` | Prints two lines. The first, for `dividend_discount.py`, says calendar years by ex-dividend date, not company fiscal year, with the current year left out. The second says when the model scores `0` | cli |
| The dividend years are filled in from live data (needs Yahoo Finance) | `python -c "import dividend_discount as d; print(d.get_stock_data('SPK.NZ', 0.0478)[0])"` | Exits 0 and prints a list of five numbers, all above 0 | cli |
