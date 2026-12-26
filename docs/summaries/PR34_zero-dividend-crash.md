# PR #34: dividend model no longer crashes on a failed dividend fetch

Issue: #2. Plan: `plan/issue-2-zero-dividend-crash.md`.

## 1. Criticality
Criticality: med

- Technical risk: low. This is a bug fix in one function of one model, with regression tests for each case. The worst realistic mistake is a stock wrongly losing its dividend point because a fetch failed (§4.1). Nothing is stored except the results CSV, which can be rebuilt by rescanning, so reverting the PR would put things right.
- Design decisions: low. It restores the intended behaviour, using the existing rule that a model that cannot run scores 0 (§3.1).
- Considered higher: med, because the "root cause recorded in the PR" criterion has no automated test. It didn't apply: that criterion is a written record, present in the PR description, and all the behaviour is tested. The review took one round and the code matches the plan.
- Criteria resting only on testing-table rows: none
- Raised from low to med by the pipeline: §5 lists something that could not be verified here (behaviour against live Yahoo Finance data and real rate limiting), which sets a floor of med. Med adds a second, independent review.

## 2. What was built

### 2.1 The problem
The scan asks Yahoo Finance for each stock's dividend history. When that request failed, through a lost connection, a timeout or a rate limit, the error was not handled and the script stopped. In a full market scan, one bad response ended the run partway through.

The issue blamed dividends of 0, but reproducing it showed otherwise. Stocks with no dividends, or with a year without one, already scored 0. The crash came from failed fetches: the old code handled only one error type, which was not seen in the reproductions, and its handling of that one crashed too. The PR description has the full root cause table.

### 2.2 The fix
A failed fetch now means "this model does not apply to this stock". The script prints `Dividend fetch failed for <ticker>: <reason>`, the dividend model scores 0, and the other models still count. This covers both ways a fetch fails: raising an error and returning nothing. The change is in `get_stock_data` in `dividend_discount.py`, which stops there without making another request for its own calculation.

### 2.3 Tests
`tests/test_dividend_failures.py` covers failed fetches, stocks with no dividends, and a zero or missing dividend in each of the five years. It checks both the dividend model alone and the whole single-stock analysis, where the stock must keep its points from the other five models.

### 2.4 Compared with the plan
No divergence.

## 3. Design decisions
There are no conceptual changes. One assumption is worth knowing:

### 3.1 "Not applicable" is a score of 0
- Component: the dividend model, one of six that add up to a stock's value score.
- Before: a failed fetch stopped the script. After: the stock is scored, with 0 for dividends.
- Chosen by the planner as an `ASSUMED:`. The issue allows either "not applicable" or 0, and the score is a plain sum, so 0 fits without changing the other code. The alternative is a separate "not applicable" result, which would let the score ignore models that could not run. That is a wider change and belongs with #11 (scoring as a percentage of the models that ran).

## 4. Technical notes and risks

### 4.1 A failed fetch looks like a failed test in the CSV
A stock whose dividend fetch failed can score one point too low, and only the terminal message says why. Some failures (for example HTTP 500 once the stock's timezone is cached) come back from yfinance as an empty history, so the model prints no message for them. During a long rate-limited scan this could affect many stocks. Rescanning corrects it. #11 and #15 (per-model results in the CSV) are the places to make it visible.

### 4.2 Every error type is caught, but only around the fetch
The errors yfinance raises share no useful common type, so the code catches all of them. The catch covers only the fetch itself, not the adding up of dividends, so a bug in that calculation still shows up as a crash instead of a quiet 0.

### 4.3 The valuation can still divide by zero
A stock with five years of non-zero, flat dividends can still crash the model when the cost of equity comes out at exactly 0, for example with a 4% treasury yield and a beta of 1. The planner left this to #5, which corrects the cost-of-equity formula and has its own criterion for this case. A history with a zero year never reaches that calculation.

## 5. Before you merge
A full scan can still stop on a bad connection. The script reads each stock's general details (name, price, earnings) before any model runs, and a failure there is not handled. With Yahoo Finance unreachable, the single-stock analysis still ends in an error, even though the dividend model alone does not. The planner ruled this out of scope because the issue covers only the dividend fetch. It is now in `docs/TODO.md`.

Real rate limiting was not tested, only simulated. This environment cannot reach Yahoo Finance, so nothing was checked against live data.

## 6. Docs updated
- `docs/manual-tests/dividend-model-missing-data.md`: new test table for this behaviour.
- `docs/manual-tests/margin-of-safety-and-test-suite.md`: the suite row no longer expects a fixed count of 42 tests.
- `docs/TODO.md`: added the unhandled failure from §5.
- `docs/NEXT_STEPS.md`: marked #2 as done.
- `README.md`: when the dividend model scores 0.

## 7. Manual testing for this branch
Set up as in `docs/TESTING_AND_EVALUATION.md` and run each command from the repo root with the environment active.

| Functionality | How to simulate/test | Expected output | Mode | Verified |
|---|---|---|---|---|
| Yahoo Finance unreachable: the dividend model scores 0 instead of crashing | In Git Bash, macOS or Linux: `HTTPS_PROXY=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 python -c "import dividend_discount as d; print(d.run('FCG.NZ', 0.0478, 5))"` (the proxy address is deliberately dead) | Exits 0 with no traceback. Prints a line starting `Dividend fetch failed for FCG.NZ:`, and the last line is `0`. Other connection warnings may appear | cli | pending |
| Dividend fetch raises an error | `python -c "from unittest.mock import patch, PropertyMock as P; import dividend_discount as d; patch('yfinance.Ticker.dividends', new_callable=P, side_effect=ConnectionError('down')).start(); print(d.run('X.NZ', 0.10, 5))"` | Exits 0 and prints `Dividend fetch failed for X.NZ: down`, then `0` | cli | pending |
| Dividend fetch returns nothing | `python -c "from unittest.mock import patch, PropertyMock as P; import dividend_discount as d; patch('yfinance.Ticker.dividends', new_callable=P, return_value=None).start(); print(d.run('X.NZ', 0.10, 5))"` | Exits 0 and prints `Dividend fetch failed for X.NZ: no data returned`, then `0` | cli | pending |
| Stock that has never paid a dividend | `python -c "from unittest.mock import patch, PropertyMock as P; import dividend_discount as d; patch('yfinance.Ticker.dividends', new_callable=P, return_value={}).start(); patch('yfinance.Ticker.info', new_callable=P, return_value={'beta': 0}).start(); print(d.run('X.NZ', 0.10, 5))"` | Exits 0 and prints only `0` | cli | pending |
| Stock with a zero dividend in one year (2022) | `python -c "from unittest.mock import patch, PropertyMock as P; import dividend_discount as d; patch('yfinance.Ticker.dividends', new_callable=P, return_value={'2020-06-01': 1, '2021-06-01': 1, '2022-06-01': 0, '2023-06-01': 1, '2024-06-01': 1}).start(); patch('yfinance.Ticker.info', new_callable=P, return_value={'beta': 0}).start(); print(d.run('X.NZ', 0.10, 5))"` | Exits 0 and prints only `0` | cli | pending |
| Stock that paid every year is still valued and can pass | `python -c "from unittest.mock import patch, PropertyMock as P; import dividend_discount as d; patch('yfinance.Ticker.dividends', new_callable=P, return_value={'2020-06-01': 1, '2021-06-01': 1, '2022-06-01': 1, '2023-06-01': 1, '2024-06-01': 1}).start(); patch('yfinance.Ticker.info', new_callable=P, return_value={'beta': 0}).start(); print(d.run('X.NZ', 0.10, 5))"` | Exits 0 and prints only `1` | cli | pending |
| The full suite passes | `python -m pytest` | Exits 0; the last line counts only `passed` tests (65 at PR #34), with none failed | cli | pending |

### Verification run
- Skipped (--skip-verify)

## 8. Ready to merge? / Suggested further changes?
Ready to merge. No changes are suggested on this branch. The follow-ups are #5 (§4.3), #11 and #15 (§4.1), and the unhandled failure in `docs/TODO.md` (§5).

## Cloud handoff
Issue: #2
PR: #34
Branch: feat/issue-2-zero-dividend-crash
Base: dev
Plan: plan/issue-2-zero-dividend-crash.md
Reviewed: d8edd9798e4a117fa03fdd3b0541743bd563aba8
Needs Verify: none
