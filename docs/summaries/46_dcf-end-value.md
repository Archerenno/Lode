# PR #46: a new discounted cash flow model

Issue #45, base `dev`. The first version was approved in one review round. You then asked for a change to how foreign currency reporters are handled, and that revision was also approved in one round.

## 1. Criticality
Criticality: high
Rated: 4dbda906a8bee87baf4f06fb0e5e9de0bd030b08

- Technical risk: med. A mistake here would show up as wrong passes or fails in scan results, and one of the six points in every stock's score comes from this model. Reverting the PR would put that right: it stores nothing except scores, which a new scan rebuilds, and it adds no new service, cost or personal data. It is not low because it replaces the whole calculation rather than fixing a small bug, and it took a second review round after the currency change. The tests cover every calculation rule and every excluded case.
- Design decisions: high. A core rule changes: what this model counts as cheap (§3.1). Whole groups of stocks now always score 0 on it (§3.2, §3.3), and far fewer stocks are expected to pass. Without reading about it, your picture of what a pass, or a missing point, means would be wrong. Med was considered, because this is one of six models and you asked for the change. It didn't apply, because the meaning of a pass changes, not just a setting, and being asked for doesn't lower the rating.
- Considered higher: no. Critical does not exist for a solo project, and no critical criterion is met.
- Criteria resting only on testing-table rows: none
- Before the change: high. The level is the same, but the reasons moved. Technical risk no longer includes wrong currency conversion, because that code is gone. The design axis alone makes it high, and scoring all foreign currency reporters 0 adds to it.

### 1.1 How it works now
This model estimates what a company is worth to its shareholders from the cash it produces, then asks whether the market is selling it for clearly less.

1. It takes the latest year of free cash flow, the cash left after running and investing in the business.
2. It assumes that cash grows 10% a year for ten years, then 2.5% a year forever.
3. It shrinks future amounts by 15% a year, the yearly return you ask for.
4. It adds the company's cash and subtracts its debt.
5. It takes 30% off as a margin of safety. The stock passes if its market value is below that.

Roughly, the business is worth about 13 times its free cash flow, before cash and debt.

Financial companies, companies without positive free cash flow, companies that report in a different currency from their share price, and companies with missing figures score 0. That looks the same as being too expensive.

You could adjust the three rates, the margin of safety, the number of years, or which companies are left out. Every company gets the same 10% growth, so the model is generous to slow growers and harsh on fast ones.

## 2. What was built, compared with the plan
**What you asked to change:** the first version converted the figures of companies that report in a different currency from the one they trade in. You asked for those stocks to score 0 on this model for now. They do, no exchange rate is requested, and the conversion code is gone. This knowingly departs from the issue, which asked for conversion (§3.2).

The old model could not really disagree with the market. For the value after year ten it used today's price, so an expensive stock was given an expensive future. It also ignored debt, gave meaningless results for banks, compared figures in different currencies, passed on the more hopeful of two growth cases, and crashed on a free cash flow of exactly 0.

The replacement is one calculation (`equity_value` in `discounted_cashflow.py`) that is never given the market price, so the value cannot depend on it. Before using it, `run` checks that the model applies to the stock, and scores 0 if not.

The code matches the plan, which was updated for your change. That change is the only departure from the issue.

## 3. Design decisions

### 3.1 The value no longer depends on the price
Before, a pass mostly meant "market cap below about 23 times free cash flow". Now it means "cheap against its own cash flow, after debt". The issue chose the formula and all three rates. It expects far fewer passes: 23 of 70 stocks, against 67 of 116 before. Those counts were made before any currency handling and were not repeated here.

### 3.2 Companies that report in another currency score 0
You chose this, replacing the issue's conversion rule. On live data, Yahoo's cash and debt for these companies did not match their own balance sheets, so converting them gave wrong figures.

It affects 15 of 163 NZX tickers. Seven score 0 anyway because of their sector, which leaves eight: ARB, CRP, EBO, MEX, MHJ, MKR, SMI and VNT. Those eight were checked on live data on 2026-12-29, when the previous version of this summary was written:

- **MHJ is the one that loses a point.** It passed when its figures were converted, and passes comfortably on Yahoo's unconverted figures too. It now scores 0. It may be a cheap stock that this model no longer shows you.
- EBO and VNT would fail on their unconverted figures too.
- The other five have negative free cash flow, so they score 0 whatever the currency.

The alternative was to take cash and debt from the balance sheet and work out each statement's currency. That remains the way to bring conversion back, and the evidence and a check command are in `docs/TODO.md`.

### 3.3 Other stocks that are left out
Financial companies, stocks without positive free cash flow and stocks with missing figures score 0. The issue chose this until #11 adds a "not applicable" result. Until then, these stocks and those in §3.2 can reach at most 5, but are listed beside stocks that can reach 6, so they rank lower than they should.

The planner filled in the cases the issue left open:
- ASSUMED: a missing sector scores 0, because the model cannot confirm the stock is not a bank.
- ASSUMED: a missing reporting or trading currency scores 0, because it cannot be told whether the figures match the share price.
- ASSUMED: a market cap of zero or below counts as missing, because it is not a real price and would pass.
- ASSUMED: currency codes are compared exactly, so a share priced in pence (`GBp`) with accounts in pounds (`GBP`) scores 0. That is the safe result, and the project screens the NZX. It would matter if you screened London shares.

### 3.4 One growth case decides
The old model passed a stock if either 10% or 15% growth made it look cheap. Now only 10% counts. The issue chose this, and #18 will look at ranges.

## 4. Technical notes
- **Long-run growth must stay below the discount rate.** The three rates are settings in `config.py`. If you set these two equal, a scan crashes at the first stock the model applies to. If long-run growth is higher, the end value turns negative and the scores are meaningless, with no warning. Only a comment guards this. The current 2.5% and 15% are far apart, so nothing is wrong today.
- **Old and new scores cannot be compared.** Result files made before this change used the old model. The README and `docs/TODO.md` say so.
- **A failed company info fetch still stops a scan.** That was already so and is in `docs/TODO.md`.

## 5. Check before merging
- **MHJ's lost point (§3.2).** This is the visible cost of your change today. The model prints no reason, so you would not know from the results file.
- **No full market scan was run.** The calculation is tested on made-up stocks, and the eight tickers in §3.2 were checked live. How many NZX stocks now pass is not known.
- **Companies with no debt may be left out.** The model scores 0 if Yahoo gives no total debt figure, as the issue asked. If Yahoo leaves the figure blank for a debt-free company, instead of giving 0, that company loses the point however cheap it is. Whether this happens on the NZX was not checked.
- **Yahoo's figures for companies that report in NZD were not checked** against their balance sheets. The mismatch was only seen in companies that report in another currency.

## 6. Docs updated
- `docs/TODO.md`: added that a blank debt figure may exclude debt-free companies (§5). It already covers bringing conversion back, MHJ's lost pass, and the missing guard on the growth and discount rates (§4).
- `README.md` and `docs/manual-tests/discounted-cash-flow-model.md`: checked against the code as it stands, no change needed.

## 7. Manual testing for this branch
Run from the repo root in Bash, with the environment from `docs/TESTING_AND_EVALUATION.md` active. Only row 11 needs Yahoo Finance.

| Functionality | How to simulate/test | Expected output | Mode | Verified |
|---|---|---|---|---|
| 1. Value is discounted cash flow plus cash minus debt, and can be negative (offline) | `python -c "import discounted_cashflow as d; print(round(d.equity_value(100, 50, 200), 2), round(d.equity_value(100, 0, 1500), 2))"` | Exits 0 and prints `1165.24 -184.76` | cli | pending |
| 2. The buy price is 815.67: a market cap of 815 passes and 816 fails (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={**base, **k})), d.run('X'))[1]; print(f(marketCap=815), f(marketCap=816))"` | Exits 0 and prints `1 0` | cli | pending |
| 3. Debt above the value fails at any price, even a market cap of 1 (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={**base, **k})), d.run('X'))[1]; print(f(totalCash=0, totalDebt=1500, marketCap=1), f(totalCash=0, totalDebt=1500, marketCap=1000))"` | Exits 0 and prints `0 0` | cli | pending |
| 4. Doubling the market cap leaves the estimated value unchanged (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={**base, **k})), d.run('X'))[1]; real = d.equity_value; d.equity_value = lambda *a: (print(round(real(*a), 2)), real(*a))[1]; f(marketCap=400); f(marketCap=800)"` | Exits 0 and prints `1165.24` twice | cli | pending |
| 5. Banks and stocks with no sector score 0, while the same stock in another sector passes (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={**base, **k})), d.run('X'))[1]; print(f(sector='Financial Services'), f(sector=None), f())"` | Exits 0 and prints `0 0 1` | cli | pending |
| 6. Free cash flow that is zero, negative or missing scores 0 with no crash, even with plenty of cash (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={**base, **k})), d.run('X'))[1]; print([f(fcf=x, totalCash=10000) for x in (0, -100, None)])"` | Exits 0 with no traceback and prints `[0, 0, 0]` | cli | pending |
| 7. A missing market cap, cash or debt scores 0, but a real 0 for cash and debt is accepted (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={**base, **k})), d.run('X'))[1]; print(f(marketCap=None), f(totalCash=None), f(totalDebt=None), f(totalCash=0, totalDebt=0))"` | Exits 0 and prints `0 0 0 1` | cli | pending |
| 8. A stock that reports in another currency from the one it trades in scores 0, in either direction, while matching currencies pass (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={**base, **k})), d.run('X'))[1]; print(f(), f(currency='AUD', financialCurrency='AUD'), f(financialCurrency='AUD'), f(currency='AUD'))"` | Exits 0 and prints `1 1 0 0` | cli | pending |
| 9. An unknown currency scores 0 (offline, made-up stock) | `python -c "import discounted_cashflow as d; from types import SimpleNamespace as N; base = dict(sector='Industrials', marketCap=500, totalCash=50, totalDebt=200, currency='NZD', financialCurrency='NZD'); f = lambda fcf=100, **k: (setattr(d.yf, 'Ticker', lambda s: N(get_cashflow=lambda **a: {'y': {'Free Cash Flow': fcf}}, info={**base, **k})), d.run('X'))[1]; print(f(financialCurrency=None), f(currency=None), f(currency=None, financialCurrency=None))"` | Exits 0 and prints `0 0 0` | cli | pending |
| 10. The three rates in `config.py` change the value (offline) | `python -c "import config, discounted_cashflow as d; v = lambda: round(d.equity_value(100, 50, 200), 2); config.DCF_GROWTH_RATE = 0; print(v()); config.DCF_GROWTH_RATE = 0.10; config.DCF_DISCOUNT_RATE = 0.20; print(v()); config.DCF_DISCOUNT_RATE = 0.15; config.DCF_TERMINAL_GROWTH_RATE = 0; print(v())"` | Exits 0 and prints `554.57`, `734.56` and `1066.93` on separate lines | cli | pending |
| 11. A real company that reports in another currency scores 0 with no exchange rate request (needs Yahoo Finance). MHJ.NZ trades in NZD and reports in AUD | `python -c "import yfinance as yf, discounted_cashflow as d; real = yf.Ticker; i = real('MHJ.NZ').info; seen = []; yf.Ticker = lambda s: (seen.append(s), real(s))[1]; print(i.get('currency'), i.get('financialCurrency'), d.run('MHJ.NZ'), seen)"` | Exits 0 and prints `NZD AUD 0 ['MHJ.NZ']`. If either currency prints `None`, or there is a 401, 429 or rate limit error, the row could not be checked; try later | cli | pending |

### Verification run
- Skipped (--skip-verify)
- The Verify stage has not run, so the rows stay `pending`. Separately, the Claude session coordinating this work ran all 11 rows on your laptop on 2026-12-29, outside the Verify stage, at commit `4dbda90`, and each gave exactly the expected output, including row 11 on live data. No code has changed since.
- The full test suite was run again for this summary, and all 170 tests passed.

## 8. Ready to merge? / Suggested further changes?
**Ready, once you have done your formal review.** Every acceptance criterion that still applies is met, and the wrong conversion that held back the first version is gone.

No change is needed before merging. Three could follow separately:
- Stop with a clear message when long-run growth is not below the discount rate (§4).
- Bring conversion back from balance sheet figures, which would let MHJ and similar stocks be judged again (§3.2).
- Check whether Yahoo leaves total debt blank for debt-free NZX companies (§5).

## Cloud handoff
Issue: #45
PR: #46
Branch: feat/issue-45-dcf-end-value
Base: dev
Plan: plan/issue-45-dcf-end-value.md
Reviewed: fe0ae8de91a3938f10bf1cfec90245991cf3dfde
Needs Verify: none
