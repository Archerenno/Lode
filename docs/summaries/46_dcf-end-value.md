# PR #46: a new discounted cash flow model

Issue #45, base `dev`, one review round (approved).

## 1. Criticality
Criticality: high

- Technical risk: med. The change is in one module and reverting the PR would undo it fully, since it stores nothing except scores that a new scan rebuilds. It is not low because the currency conversion works from wrong figures on live data (§5.1), so eight NZX stocks can get a wrong estimate.
- Design decisions: high. How one of the six models decides whether a stock is cheap is replaced, and whole groups of stocks now always score 0 on it (§3.1, §3.2). Without reading about it, your picture of what a pass means would be wrong.
- Considered higher: no. Critical does not exist for a solo project, and no critical criterion is met.
- Criteria resting only on testing-table rows: none

### 1.1 How it works now
This model estimates what a company's shares are worth from the cash it produces, then asks whether the market is selling them for clearly less.

1. It takes the latest year of free cash flow, the cash left after running and investing in the business.
2. It assumes that cash grows 10% a year for ten years, then 2.5% a year forever.
3. It shrinks every future amount by 15% a year, because you ask for a 15% yearly return.
4. It adds the cash the company holds and takes off everything it owes.
5. It takes 30% off as a margin of safety. The stock passes if the whole company costs less than that on the market.

As a rule of thumb, the business is worth about 13 times its free cash flow, before cash and debt.

Banks and other financial companies, companies without positive free cash flow, and companies with missing figures score 0. That looks the same as being too expensive.

You could adjust the three rates, the margin of safety, how many years are projected, or which companies are left out. The same 10% growth is used for every company, so the model is generous to slow growers and harsh on fast ones.

## 2. What was built, compared with the plan
The old model could not really disagree with the market. For the value after year ten it used today's price, so an expensive stock was given an expensive future. It also ignored debt, gave meaningless results for banks, compared figures in different currencies, passed on the more hopeful of two growth cases, and crashed on a free cash flow of exactly 0.

The replacement is one calculation (`equity_value` in `discounted_cashflow.py`) that is never given the market price, so the circularity cannot return unnoticed. `run` decides first whether the model applies, converts currencies if needed, and then compares the buy price with the market cap.

The code follows the plan, with no divergence. The weakness in §5.1 is in the plan's premise about Yahoo's data, not in how the plan was carried out.

## 3. Design decisions

### 3.1 The value no longer depends on the price
This touches one of the six models that make up the value score. Before, a pass mostly meant "market cap below about 23 times free cash flow". Now it means "cheap against its own cash flow, after debt". The issue chose the formula and all three rates, and expects far fewer passes: 23 of 70 stocks, against 67 of 116 before. Those counts are from the issue, made before currency conversion, and were not repeated here.

### 3.2 Some stocks are left out, and score 0
Financial companies, stocks without positive free cash flow and stocks with missing data score 0. The issue chose this until #11 adds a "not applicable" result. Until then a bank effectively gets a score out of five shown as a score out of six, so it ranks lower than it should.

The planner filled in the cases the issue left open:
- ASSUMED: a missing sector scores 0, because the model cannot confirm the stock is not a bank.
- ASSUMED: a missing reporting or trading currency scores 0, because it cannot be told whether conversion is needed.
- ASSUMED: a market cap of zero or below counts as missing, because it is not a real price and would pass.
- ASSUMED: a failed exchange rate fetch scores 0 and prints a message, because one bad fetch should not stop a market scan.
- ASSUMED: prices in a minor unit such as pence are not handled, because the project screens the NZX.

### 3.3 One growth case decides
The old model passed a stock if either 10% or 15% growth made it look cheap. Now only 10% counts. The issue chose this, and #18 will look at ranges.

## 4. Technical notes
- The three rates are in `config.py`. Long-run growth must stay below the discount rate. If they are equal the model crashes, and if it is higher the end value turns negative and the result is meaningless. Only a comment guards this.
- The exchange rate is one extra Yahoo request, made only for stocks that need it. It is not remembered between stocks, so a full scan asks for the same rate several times.
- Scores in older result files cannot be compared with new ones. The README and `docs/TODO.md` say so.
- Reading the company info is still unprotected, so a failed fetch stops a scan. That was already so and is in `docs/TODO.md`.

## 5. Check before merging

### 5.1 Currency conversion gives wrong figures on live data
The reviewer noted that nobody had seen a real company converted. I tried it while writing this summary, and the figures are wrong.

Yahoo says SMI.NZ reports in Australian dollars. But the cash and debt in Yahoo's company info are 1.75 times the figures in SMI's own balance sheet, so Yahoo has already changed them. The same multiplier, 1.7533, appears for companies reporting in Australian dollars, Canadian dollars and pounds, so it is not a proper conversion. This branch then multiplies by the exchange rate again.

The cash flow figure may have a different problem. For EBO, MHJ and ARB, Yahoo's statements look as if they are already in New Zealand dollars, which would make converting them a mistake too. That part is likely, not proven.

- **Who it affects:** the 15 NZX tickers that report in another currency. Seven are financial companies or have no sector, and score 0 anyway. That leaves eight: ARB, CRP, EBO, MEX, MHJ, MKR, SMI and VNT. Stocks that report in NZD are not affected.
- **How much it matters today:** for EBO, debt is counted as NZD 4.02 billion, against about 2.3 billion. I found no stock whose pass or fail is wrong because of it. MHJ passes and EBO and VNT fail with either set of figures, and the other five have negative free cash flow, so they score 0 regardless. That is luck, and prices move.
- **Why the tests miss it:** they use made-up figures that really are in the stated currency.

The simplest safe fix is to score these stocks 0 until the units are settled. The fuller fix takes cash and debt from the balance sheet, and finds out which currency each statement is in.

### 5.2 One result I could not explain
In a scan of these tickers MHJ.NZ scored 0, and minutes later it scored 1. A brief gap in Yahoo's data is the likely cause, since missing data scores 0 without a message, but I did not trace it.

## 6. Docs updated
- `README.md`: a warning that conversion is not reliable yet. The execution step had already added the model's description and the note on comparing scores.
- `docs/TODO.md`: the currency problem in §5.1, and the pence limitation.
- `docs/manual-tests/discounted-cash-flow-model.md`: new, the table in §7.
- `docs/manual-tests/dividend-years-and-projection-horizon.md`: one row called a function that no longer exists. Replaced with the reviewer's text.

## 7. Manual testing for this branch
Run from the repo root in Bash, with the environment from `docs/TESTING_AND_EVALUATION.md` active.

| Functionality | How to simulate/test | Expected output | Mode | Verified |
|---|---|---|---|---|
| 1. Value is discounted cash flow plus cash minus debt, and can be negative (offline) | `python -c "import discounted_cashflow as d; print(round(d.equity_value(100, 50, 200), 2), round(d.equity_value(100, 0, 1500), 2))"` | Exits 0 and prints `1165.24 -184.76` | cli | pending |
| 2. The buy price is 815.67: a market cap of 815 passes and 816 fails (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, rate=1.10, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={'regularMarketPrice': rate} if s.endswith('=X') else {**base, **k})), d.run('X'))[1]; print(f(marketCap=815), f(marketCap=816))"` | Exits 0 and prints `1 0` | cli | pending |
| 3. Debt above the value fails at any price, even a market cap of 1 (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, rate=1.10, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={'regularMarketPrice': rate} if s.endswith('=X') else {**base, **k})), d.run('X'))[1]; print(f(totalCash=0, totalDebt=1500, marketCap=1), f(totalCash=0, totalDebt=1500, marketCap=1000))"` | Exits 0 and prints `0 0` | cli | pending |
| 4. Doubling the market cap leaves the estimated value unchanged (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, rate=1.10, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={'regularMarketPrice': rate} if s.endswith('=X') else {**base, **k})), d.run('X'))[1]; real = d.equity_value; d.equity_value = lambda *a: (print(round(real(*a), 2)), real(*a))[1]; f(marketCap=400); f(marketCap=800)"` | Exits 0 and prints `1165.24` twice | cli | pending |
| 5. Banks and stocks with no sector score 0, while the same stock in another sector passes (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, rate=1.10, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={'regularMarketPrice': rate} if s.endswith('=X') else {**base, **k})), d.run('X'))[1]; print(f(sector='Financial Services'), f(sector=None), f())"` | Exits 0 and prints `0 0 1` | cli | pending |
| 6. Free cash flow that is zero, negative or missing scores 0 with no crash, even with plenty of cash (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, rate=1.10, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={'regularMarketPrice': rate} if s.endswith('=X') else {**base, **k})), d.run('X'))[1]; print([f(fcf=x, totalCash=10000) for x in (0, -100, None)])"` | Exits 0 with no traceback and prints `[0, 0, 0]` | cli | pending |
| 7. A missing market cap, cash or debt scores 0, but a real 0 for cash and debt is accepted (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, rate=1.10, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={'regularMarketPrice': rate} if s.endswith('=X') else {**base, **k})), d.run('X'))[1]; print(f(marketCap=None), f(totalCash=None), f(totalDebt=None), f(totalCash=0, totalDebt=0))"` | Exits 0 and prints `0 0 0 1` | cli | pending |
| 8. Accounts in AUD are converted at 1.10: buy price 897.23, the same as a stock with 1.10 times the figures in NZD (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, rate=1.10, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={'regularMarketPrice': rate} if s.endswith('=X') else {**base, **k})), d.run('X'))[1]; print([f(financialCurrency='AUD', marketCap=m) for m in (897, 898)], [f(fcf=110, totalCash=55, totalDebt=220, marketCap=m) for m in (897, 898)])"` | Exits 0 and prints `[1, 0] [1, 0]` | cli | pending |
| 9. No exchange rate, or an unknown currency, scores 0 (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, rate=1.10, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={'regularMarketPrice': rate} if s.endswith('=X') else {**base, **k})), d.run('X'))[1]; print(f(financialCurrency='AUD', rate=None), f(financialCurrency=None), f(currency=None))"` | Exits 0 and prints `0 0 0` | cli | pending |
| 10. The three rates in `config.py` change the value (offline) | `python -c "import config, discounted_cashflow as d; v = lambda: round(d.equity_value(100, 50, 200), 2); config.DCF_GROWTH_RATE = 0; print(v()); config.DCF_GROWTH_RATE = 0.10; config.DCF_DISCOUNT_RATE = 0.20; print(v()); config.DCF_DISCOUNT_RATE = 0.15; config.DCF_TERMINAL_GROWTH_RATE = 0; print(v())"` | Exits 0 and prints `554.57`, `734.56` and `1066.93` on separate lines | cli | pending |
| 11. A failed exchange rate fetch prints a message instead of crashing (offline) | `python -c "from unittest.mock import patch, PropertyMock as P; import discounted_cashflow as d; patch('yfinance.Ticker.info', new_callable=P, side_effect=ConnectionError('down')).start(); print(d.get_exchange_rate('AUD', 'NZD'))"` | Exits 0 and prints `Could not fetch the exchange rate AUDNZD=X: down`, then `None` | cli | pending |
| 12. The exchange rate is applied to a real company that reports in another currency (needs Yahoo Finance). This does not show that the figures were in that currency to begin with; row 13 does. EBO.NZ trades in NZD and reports in AUD | `python -c "import discounted_cashflow as d; fcf, i = d.get_stock_data('EBO.NZ'); print(i['currency'], i['financialCurrency'], fcf, i['totalCash'], i['totalDebt']); print(d.get_exchange_rate('AUD', 'NZD')); real = d.equity_value; d.equity_value = lambda *a: (print(a), real(*a))[1]; print(d.run('EBO.NZ'))"` | Exits 0. Line 1 starts `NZD AUD`, then free cash flow, cash and debt. Line 2 is the rate, between 1 and 1.4. Line 3 is those three figures each multiplied by the rate (it can move slightly between fetches). The last line is `0` or `1`. If free cash flow on line 1 is not above 0, line 3 is absent and the row could not be checked. A 401 or 429 message with a `KeyError` means Yahoo is limiting requests: also not checked, try later | cli | pending |
| 13. Yahoo's cash and debt are in the reporting currency the model converts from (needs Yahoo Finance). SMI.NZ trades in NZD and reports in AUD | `python -c "import yfinance as yf; t = yf.Ticker('SMI.NZ'); i = t.info; b = t.quarterly_balance_sheet; print(i['financialCurrency'], round(i['totalDebt'] / b.loc['Total Debt'].iloc[0], 2), round(i['totalCash'] / b.loc['Cash Cash Equivalents And Short Term Investments'].iloc[0], 2))"` | Exits 0 and prints `AUD 1.0 1.0`. Any other ratio is a **fail**: the company info and the balance sheet disagree, so converting them with the same rate is wrong. It printed `AUD 1.75 1.75` on 2026-12-29 (see [docs/TODO.md](../TODO.md)). A 401 or 429 message with a `KeyError` means Yahoo is limiting requests: not checked, try later | cli | pending |

### Verification run
- Skipped (--skip-verify)
- This was not a Verify run, but while writing the table I ran rows 1 to 11 and each printed the expected output. The full test suite also passed (173 tests). Row 12 also behaved as written on live data. **Row 13 fails**: it printed `AUD 1.75 1.75` instead of `AUD 1.0 1.0`, which is the problem in §5.1.

## 8. Ready to merge? / Suggested further changes?
**Not yet.** The new model itself is sound, and every acceptance criterion is met with automated tests. I suggest one change on this branch first: stop converting Yahoo's figures until their units are settled, and score those stocks 0 (§5.1). That departs from the issue, which asks for conversion, so it is your decision.

Merging as it is would also be defensible. It affects eight stocks, and the old model was wrong for them too. If you do, open an issue for §5.1, because row 13 fails until it is fixed.

## Cloud handoff
Issue: #45
PR: #46
Branch: feat/issue-45-dcf-end-value
Base: dev
Plan: plan/issue-45-dcf-end-value.md
Reviewed: e02511fbe4d69c625b6237988db03336da878d9e
Needs Verify: none
