# PR #37: derive the dividend years from today's date (#10)

## 1. Criticality
Criticality: med

- Technical risk: med, because the PR needed more than one review round: round 2 declined it over a wrongly named date in a code comment (§5.1). The logic did not change. If the window were wrong, a stock could gain or lose one point out of six in its value score. Nothing is stored except a CSV that can be regenerated, so reverting the PR and rescanning puts everything right. The window and the projection length both have regression tests.
- Design decisions: med. The dividend model, one of six, now judges stocks on recent dividends and its window moves every year (§3.1). Users may see a score change, but the model works the same way.
- Considered higher: high for design, because a core rule users rely on would count. It didn't apply: the rule is still "the last five years of dividends", and this makes the code follow it. High for technical risk didn't apply, because reverting undoes any harm.
- Criteria resting only on testing-table rows: 5 (the documentation half of the first criterion)

## 2. What was built

### 2.1 The dividend window follows the date
The dividend discount model estimates a stock's value from how its dividends grew over five years. Those years were typed into the code as 2020 to 2024, so a scan run in 2026 ignored everything paid in 2025, and the gap would have grown each year. The model now takes the five calendar years before the current one. The current year is left out because its total is incomplete and would look like a dividend cut. This is in `get_stock_data` in `dividend_discount.py`, with the length in `DIVIDEND_YEARS`.

### 2.2 The projection length has a name
The discounted cash flow model projects ten years ahead, but its loops counted from 2026 to 2036, which looked like a date that would expire. Both loops and the final discount now use one setting, `YEARS = 10`, in `discounted_cashflow.py`. Results are unchanged.

### 2.3 Tests no longer depend on the calendar
Every test now runs as if it were 15 June 2025, unless it picks another date. Without this, the existing dividend tests would start failing as the window moved.

### 2.4 Compared with the plan
Built as planned. The plan first called Yahoo's dates payment dates. That wording has been corrected (§5.1).

## 3. Design decisions

### 3.1 Dividend scores use recent years and can change every 1 January
- **Component**: the dividend discount model, worth one of the six points in the value score.
- **Before**: always 2020 to 2024, whenever the scan ran.
- **After**: 2021 to 2025 for a scan in 2026, and 2022 to 2026 from 1 January 2027. A stock can score differently on 31 December and 1 January with no change in its price.
- **Size of the effect**: on 20 NZX stocks with live data on 29 December 2026, at a 4.78% treasury yield, 19 could be compared and one changed: Contact Energy (CEN) went from fail to pass. Yahoo had no data for GMT. The cost of equity bug (#5) is still in this branch, so the figures show the size of the change, not which stocks are good value.
- **Who chose**: the issue asked for the last five complete years.

### 3.2 Calendar years, not company fiscal years
Many NZX companies have a year end in March or June, so a calendar year mixes parts of two company years. The alternative is to group by fiscal year, which needs each company's year end, and the dividend data doesn't include it. The planner chose calendar years (`ASSUMED`), which is also what the old code did.

### 3.3 A year counts as complete on 1 January
There is no waiting period, and "today" is the local date of the computer running the scan. Both were chosen by the planner (`ASSUMED`). If Yahoo were late in adding a December dividend, an early January scan would understate the newest year. That was not seen or tested.

## 4. Technical notes

- **Test date**: the freeze replaces `datetime.date` for each test, without a new dependency. A module that uses `from datetime import date`, as `master.py` does for the CSV file name, keeps the real date. Nothing tested today is affected, but a future test of that file name would need to handle it.
- **Other year counts**: `investing_PH.py` and `investing_w_tom.py` still have their own five and ten year projection lengths typed in. They are not dates and don't go stale, so they were left alone (`ASSUMED`).
- **Fewer than five years of dividends**: a stock with no dividend in any one of the five years still scores 0, as before. Because the window moves, a stock that paid nothing in 2020 can now be scored.

## 5. Anything the human should check

### 5.1 Dividends count by ex-dividend date
Yahoo's dates are ex-dividend dates, when a buyer stops qualifying for the dividend. Payment usually follows weeks later, so a dividend that goes ex in December and is paid in January counts in the earlier year. The old code grouped them the same way.

The code comment, plan and PR description first said "payment date", and review round 2 declined the PR for it. Commit 021ba55 corrected all three, plus an unrelated reference in a test comment, and round 3 approved. Nothing is left to fix here.

### 5.2 Merging with the other PRs
**#35** (Lynch model) has merged into `dev` since this branch started. This branch still merges cleanly with `dev`, and the merged suite passes with 122 tests. The round 3 reviewer ran that, and I repeated it with the same result. `dev` has not been merged into the branch.

#33, #34 and #36 are still open. I test-merged this branch with each one separately, in temporary copies. These copies did not include #35, so no combination of `dev`, this branch and another open PR has been tested.

- **#33** (cost of equity): the code merges cleanly and the combined 67 tests pass.
- **#36** (Graham model): the code merges cleanly and the combined 63 tests pass.
- **#33 and #36** each conflict in one line of `docs/manual-tests/margin-of-safety-and-test-suite.md`, the "full suite passes" row, because they name a test count. They have the same conflict with `dev` already, whether or not this PR merges. Keep the wording without a count.
- **#34** (dividend crash) conflicts in `dividend_discount.py`. Whichever merges second needs the fix written in this PR's description. The builder reports 75 passing tests with that fix; I did not repeat it. Keeping only #34's side would bring back the fixed 2020 to 2024 window, which the tests here would catch. #34's README line naming "2020 to 2024" won't conflict and no test catches it, so it must be reworded by hand.

## 6. Docs updated

- `README.md`: the dividend model's line now says ex-dividend date and that the window moves each 1 January.
- `docs/manual-tests/dividend-years-and-projection-horizon.md`: new, with the date rules and the table below.
- `docs/manual-tests/margin-of-safety-and-test-suite.md`: the test suite row no longer names a test count, which was out of date. Same wording as #34 and #35.

## 7. Manual testing for this branch

Run from the repo root in Bash with the environment active. Only row 6 needs Yahoo Finance.

| Functionality | How to simulate/test | Expected output | Mode | Verified |
|---|---|---|---|---|
| The model uses the five years before this one, and leaves this year out | `python -c "import datetime, types, dividend_discount as d; y = datetime.date.today().year; paid = {f'{y-n}-06-01': n for n in range(8)}; d.yf.Ticker = lambda s: types.SimpleNamespace(dividends=paid, info={}); print(d.get_stock_data('X', 0.05)[0])"` (each made-up dividend equals how many years ago it was) | Prints `[5, 4, 3, 2, 1]`. A `0` would mean this year was counted, a `6` that the window starts too early | cli | pending |
| The window moves on 1 January | `python -c "import datetime as r, types, dividend_discount as d; paid = {f'{y}-06-01': y for y in range(2015, 2035)}; d.yf.Ticker = lambda s: types.SimpleNamespace(dividends=paid, info={}); f = lambda *a: (setattr(d, 'dt', types.SimpleNamespace(date=types.SimpleNamespace(today=lambda: r.date(*a)))), print(d.get_stock_data('X', 0.05)[0])); f(2026, 12, 31); f(2027, 1, 1)"` (each made-up dividend equals its year) | Prints `[2021, 2022, 2023, 2024, 2025]`, then `[2022, 2023, 2024, 2025, 2026]` | cli | pending |
| The cash flow projection is ten years long, and one setting changes it | `python -c "import discounted_cashflow as d; print(round(d.growth_15percent(100, 10))); d.YEARS = 5; print(round(d.growth_15percent(100, 10)))"` | Prints `2000`, then `1500` | cli | pending |
| No year is written into the code | `git grep -nE "20[0-9][0-9]" -- '*.py' ':!tests'` | Prints nothing and exits 1 | cli | pending |
| The README says which kind of year is used | `grep "last five complete calendar years" README.md` | Prints the `dividend_discount.py` line, which says calendar years by ex-dividend date, not company fiscal year, with the current year left out | cli | pending |
| The dividend years are filled in from live data (needs Yahoo Finance) | `python -c "import dividend_discount as d; print(d.get_stock_data('SPK.NZ', 0.0478)[0])"` | Exits 0 and prints a list of five numbers, all above 0 | cli | pending |

### Verification run
- Skipped (--skip-verify)

The Verify stage did not run, so the rows stay pending. I ran all six commands on Linux at commit 021ba55, including the live Yahoo Finance one, and each gave the expected output. The branch's own suite also passes, with 52 tests.

## 8. Ready to merge? / Suggested further changes?

Ready to merge. No further changes are suggested. If this merges before #34, that PR needs the conflict fix and the README rewording in §5.2.
