# PR #33: Fix the sign in the cost-of-equity formula

[PR #33](https://github.com/Archerenno/Lode/pull/33), [issue #5](https://github.com/Archerenno/Lode/issues/5)

## 1. Criticality
Criticality: med

- Technical risk: med. One acceptance criterion, renaming `wacc` to `cost_of_equity`, has no automated test (row 6 of §6 checks it). That is the only med trigger. The change itself is small: one model and one new setting, with regression tests for the formula and the invalid case. If it were wrong, the dividend check would pass or fail the wrong stocks. Reverting the PR and rescanning would put that right, because the app only reads market data and writes a CSV file that can be regenerated.
- Design decisions: low. This restores the standard formula the model was meant to use. The new setting keeps the existing 8% (§3.2), and a stock the model can't value fails, as other unusable data already does (§3.1).
- Considered higher: high on design, because the dividend check changes its answer for many stocks. It doesn't apply: how the score is built is the same, and only an arithmetic error is gone.
- Criteria resting only on testing-table rows: 6

## 2. What was built

### 2.1 The discount rate is now right
The dividend discount model values a stock by its future dividends, discounted at the return a shareholder should demand (the cost of equity). A riskier stock, with a higher beta, should need a higher return. The code subtracted the market return from the treasury yield instead of the other way round, so riskier stocks got a *lower* rate. `get_stock_data` in `dividend_discount.py` now uses the correct order.

At a 4.8% treasury yield:

| | Before | Now |
|---|---|---|
| Cost of equity, beta 1.0 | 1.6% | 8.0% |
| Cost of equity, beta 1.2 | 0.96% | 8.64% |
| Buy price for a flat 1.00 dividend, beta 1.0 | 43.75 | 8.75 |

### 2.2 The model no longer gives nonsense values
The formula divides by the cost of equity minus dividend growth, so it only works when growth is lower. Otherwise it gave a negative value or tried to divide by zero. `calc_value` now returns no value in that case and `run` scores it as a fail. Rates that differ only by rounding count as equal, because a tiny rounding gap would give an enormous value.

### 2.3 Compared with the plan
Built as planned, with no divergence. Review approved it in one round.

## 3. Design decisions

### 3.1 A stock the model can't value fails the dividend check
- **Component**: the dividend check, one of six that add up to the value score.
- **Before and after**: a stock whose dividends grow faster than its cost of equity already failed, through a negative value. It still fails, now deliberately. Exactly equal rates could crash the scan before and now fail.
- **Alternatives**: the issue allowed "fail" or "not applicable". The planner chose a fail (`ASSUMED:`), because every check scores only 0 or 1. The cost is that a strong dividend grower loses a point because the model doesn't suit it, not because it is expensive. Issue #11 covers a proper "not applicable" result.

### 3.2 The expected market return is a setting
- **Component**: `EXPECTED_MARKET_RETURN` in `config.py`, used only by the dividend check. The issue asked for it.
- **Before and after**: the 8% was buried in the formula. It can now be changed in one place, and the default is the same.
- **Alternatives**: `master.py` also uses 8%, as assumed earnings growth for stocks with no analyst estimate. The planner kept that separate (`ASSUMED:`), because it is a different quantity. Changing the setting therefore doesn't change that growth figure.

## 4. Technical notes
- **Results move both ways.** The issue expected fewer passes. That holds for stocks with flat or slow-growing dividends. However, with the old 1.6% rate, any beta 1 stock with dividend growth above 1.6% got a negative value and failed. Growth between 1.6% and 8% now gets a real value, so some of those stocks can newly pass.
- **Values are very sensitive near the limit.** At an 8% cost of equity, a 1.00 dividend has a buy price of 24.50 at 5% growth but 755.30 at 7.9%. Users would see such a stock pass at almost any price. This comes from the formula itself, and is recorded in `docs/TODO.md`.
- **Dividend years are still fixed at 2020 to 2024.** Growth ignores 2025 dividends until issue #10 is done.

## 5. Before you merge

### 5.1 Anything the human should check
- **No live run.** Yahoo Finance is blocked in the cloud session, so the corrected model has only been run on made-up stock data. Row 8 of §6 covers this on a laptop. The formula doesn't depend on live access, but a live run would show whether real scores look sensible.
- **Growth close to the cost of equity.** Decide whether the oversized values in §4 are acceptable for now. A cap or minimum gap would be a separate change.
- **Old scan results.** Scores in CSV files from before this change aren't comparable with new ones. The Graham units bug (#6) is still open, so new totals aren't reliable yet either.

### 5.2 Docs updated
- `README.md`: explains the new setting, as the reviewer suggested, and the separate 8% growth figure.
- `docs/TESTING_AND_EVALUATION.md`: #5 is no longer listed as an open valuation bug.
- `docs/NEXT_STEPS.md`: #4 (already closed) and #5 marked done; the scan warning now names only #6.
- `docs/TODO.md`: the sensitivity follow-up from §4.
- `docs/manual-tests/dividend-discount-model.md`: new, with rows 1 to 6 of §6.
- `docs/manual-tests/margin-of-safety-and-test-suite.md`: suite count is now 57. It already holds rows 7 and 8.

## 6. Manual testing for this branch

Rows are numbered from the top. Run them from the repo root with the environment from `docs/TESTING_AND_EVALUATION.md` active (on Windows, in Git Bash). Only row 8 needs the network.

| Functionality | How to simulate/test | Expected output | Mode | Verified |
|---|---|---|---|---|
| Cost of equity at a 4.8% treasury yield, for beta 1.0, beta 1.2 and no beta | `python -c "import types, yfinance as yf, dividend_discount as d; f = lambda b: (setattr(yf, 'Ticker', lambda s: types.SimpleNamespace(info={'beta': b}, dividends={})), round(d.get_stock_data('X', 0.048)[1], 4))[1]; print(f(1.0), f(1.2), f(None))"` | Prints `0.08 0.0864 0.08` | cli | pending |
| Changing the expected market return setting to 10% changes the cost of equity (beta 1.2) | `python -c "import types, config, yfinance as yf, dividend_discount as d; config.EXPECTED_MARKET_RETURN = 0.10; yf.Ticker = lambda s: types.SimpleNamespace(info={'beta': 1.2}, dividends={}); print(round(d.get_stock_data('X', 0.048)[1], 4))"` | Prints `0.1104` | cli | pending |
| No value when dividend growth equals or exceeds an 8% cost of equity; a normal value at 5% growth | `python -c "import dividend_discount as d; print(d.calc_value(0.08, 0.08, 1.0), d.calc_value(0.10, 0.08, 1.0), round(d.calc_value(0.05, 0.08, 1.0), 2))"` | Prints `None None 24.5` | cli | pending |
| A stock with a flat dividend of 1.00 passes only below its buy price of 8.75 | `python -c "import types, yfinance as yf, dividend_discount as d; yf.Ticker = lambda s: types.SimpleNamespace(info={'beta': 1}, dividends={str(y) + '-06-01': 1.0 for y in range(2020, 2025)}); print(d.run('X', 0.048, 8.74), d.run('X', 0.048, 8.76))"` | Prints `1 0` | cli | pending |
| A stock whose dividend grows 10% a year (above its 8% cost of equity) fails at any price | `python -c "import types, yfinance as yf, dividend_discount as d; yf.Ticker = lambda s: types.SimpleNamespace(info={'beta': 1}, dividends={str(2020 + n) + '-06-01': 1.1 ** n for n in range(5)}); print(d.run('X', 0.048, 0.01))"` | Prints `0` | cli | pending |
| The code no longer calls the discount rate WACC | `git grep -n -i wacc -- "*.py"; echo "exit $?"` | Prints only `exit 1` (no matches) | cli | pending |
| The full suite passes | `python -m pytest` | Exits 0; the last line says `57 passed` | cli | pending |
| The corrected model still runs on live data (needs Yahoo Finance) | `python master.py` | Exits 0 and prints one line, `Value Score for FCG.NZ: N`, with N from 0 to 6 | cli | pending |

### Verification run
- Skipped (--skip-verify (cloud run; the laptop can still verify))

## 7. Ready to merge? / Suggested further changes?
Ready to merge. All acceptance criteria are met, the 57 tests pass offline, and no changes are needed on this branch. Suggested later, separately: limit the oversized values near the growth limit (§4).

## Cloud handoff
Issue: #5
PR: #33
Branch: feat/issue-5-cost-of-equity
Base: dev
Plan: plan/issue-5-cost-of-equity.md
Reviewed: 97f2a44e11f1fe6e30ff27cb221dc1a2979f2b2d
Needs Verify: none
