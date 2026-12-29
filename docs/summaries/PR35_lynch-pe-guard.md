# PR #35: fail the P/E-based models on unusable earnings or P/E

Issue #3. Plan: `plan/issue-3-lynch-pe-guard.md`. Approved at c0a8912, declined by the thorough review (§2.4), then fixed and approved at b8a473d.

## 1. Criticality
Criticality: med

- Technical risk: med. Acceptance criterion 4 (the unit of Yahoo's dividend yield) is not verified and no automated test can cover it, and the change touches three models plus the main script. It also needed more than one review round, because the first version let a stock with an unusable growth estimate pass Lynch (§2.4, now fixed and tested). If the unit is wrong, dividend payers get too little credit in one of six checks, so some good stocks lose a point (§4.1). Nothing is stored except result files that a new scan recreates, so reverting the PR and scanning again puts everything right.
- Design decisions: med. The change is contained but affects a core part, the score: dividend payers no longer pass Lynch almost automatically (§3.1), a stock without usable earnings fails three checks (§3.2), and one without a dividend can now pass Lynch (§3.3). Users will see different scores, but the six checks and how they add up are the same.
- Considered higher: high on the design axis, for "a core rule that users rely on changes". It doesn't apply because these fixes bring Lynch back to the published ratio in the issue instead of adopting a new rule. High technical risk doesn't apply either, because a revert undoes everything.
- Criteria resting only on testing-table rows: 7

## 2. What was built

### 2.1 Stocks with no usable earnings
A company that makes a loss, or has only just broken even, has no meaningful P/E ratio. Yahoo may then send nothing, 0, a negative number or the word "Infinity". The old code handled only some of these. A P/E of 0 could stop the Lynch check, and with it a whole market scan, with a division by zero. Negative earnings with a negative P/E were worse, because they multiply to a positive value and could pass a loss-making stock as cheap.

Now Lynch, InvestingPH and Investing with Tom each ask the same question first: are earnings per share and P/E both real numbers above zero? If not, the stock scores 0 on that check and the scan continues. The question lives in one small new file, `inputs.py`, so the three can't drift apart. Each model asks it itself, so it holds however the model is called, and `master.py` no longer needs its own partial checks.

### 2.2 Dividend yield in the Lynch check
Lynch adds growth and dividend yield, then divides by P/E. A stock with no yield used to fail outright. It now counts as yielding 0% and is judged on growth alone. The yield is also no longer multiplied by 100, on the belief that Yahoo already sends a percentage. **That belief is not verified** (§5.1).

### 2.3 Compared with the plan
The code matches the plan, with one addition from review: Lynch also fails a stock whose growth estimate is not a finite number. Criteria 1, 2, 3 and 5 are met and covered by automated tests (112 pass). Criterion 4 is not met: the code was changed, but the check against a real ticker that the criterion asks for has not succeeded.

### 2.4 What the review caught
The first version of this PR introduced a false pass. Failing every stock with no yield had been hiding another problem: when the growth estimate is NaN ("not a number"), every comparison is false and Lynch's last branch is a pass. Once a missing yield counted as 0%, a stock with no dividend and a NaN growth estimate passed, where it failed before the PR.

Lynch now fails any stock whose growth estimate is not a finite number, whether or not it pays a dividend. Dividend payers with a NaN estimate passed even before this PR, so that older false pass is gone too. Zero and negative growth are real estimates and are still scored. Tests cover each of these cases.

## 3. Design decisions

### 3.1 Dividend payers no longer pass Lynch almost automatically
Lynch is one of the six checks in the score, which is the product's main output. Assuming Yahoo sends percentages, a 2.27% yield used to count as 227%, enough to pass nearly any stock paying a normal dividend. For example, a stock with 5% growth, a 2.27% yield and a P/E of 25 passed before and fails now. Expect many dividend payers to score one point lower than in older result files, so don't compare scores across this change. The issue asked for the unit to be checked. The implementation chose to change it on indirect evidence instead of leaving the `* 100` in place until the check could be done.

### 3.2 No usable earnings means a fail, not "not applicable"
A loss-making stock scores 0 on the three checks, and the results file doesn't say why. The issue allowed either outcome. The planner chose a fail (`ASSUMED:`) because the score is a count of passes, and left "not applicable" to #21. The cost is that "too expensive" and "can't be judged" look the same.

The planner also assumed (`ASSUMED:`) that missing, zero or negative earnings fail a stock even when Yahoo gives a positive P/E. Such data contradicts itself, and failing is the cautious reading. A stock with a real P/E but a gap in Yahoo's earnings field could pass Lynch before and can't now.

### 3.3 Growth stocks without a dividend can pass Lynch
Before, a stock with no yield always failed Lynch, whatever its growth. Now 15% growth at a P/E of 10 passes. The issue asked for this. It applies only when there is a usable growth estimate, since growth is then all there is to judge (§2.4).

## 4. Technical notes

### 4.1 If the dividend unit is wrong
The third planner assumption (`ASSUMED:`) is that `dividendYield` is already a percentage. If Yahoo sends a fraction, a 2.5% yield counts as 0.025%. That can turn a Lynch pass into a fail, never the reverse, so the harm is an overlooked stock and not a false recommendation. If the old code was wrong, as believed, its error was in the more harmful direction.

### 4.2 The unit might not be constant
In the yfinance 1.9.0 source, stock details are merged from two Yahoo requests. If one fails quietly, the yield could come from the other, possibly as a fraction. This comes from reading the source and has not been seen happening. The effect would be the same understated yield as §4.1, but only on some runs.

### 4.3 Changed function call
`peter_lynch.run` now also needs the trailing earnings per share. `master.py` is the only caller and passes it.

## 5. Before you decide to merge

### 5.1 Criterion 4 is outstanding
The Yahoo hosts were allowed for the cloud session on 2026-12-28, and the check was tried twice with yfinance 1.9.0, then once more with the row 7 command while writing the first version of this summary. Each time Yahoo refused the requests (HTTP 429 for the crumb, 401 for the data) and every field came back as `None`. This neither confirms nor contradicts the change.

The evidence is therefore indirect: yfinance copies Yahoo's value without rescaling it, and two third-party reports from older versions (0.2.66 and 1.2.0) show percentages. The reviewer could not open those reports. The automated tests show only that the code treats the number as a percentage, not that Yahoo sends one. Row 7 is the only thing that can settle it, and it has to run from a connection Yahoo answers, such as your laptop.

### 5.2 Found but not fixed
A NaN growth estimate still passes Benjamin Graham and InvestingPH, for the reason in §2.4, so such a stock can gain up to two points it hasn't earned. Both behaved this way before this PR, and growth estimates are outside issue #3. It is worth a follow-up; the check now used in Lynch would fix both.

## 6. Docs updated
- `README.md`: explains how missing earnings, missing yields and unusable growth estimates are scored, and lists `inputs.py`.
- `docs/TODO.md`: records the unverified dividend unit and the NaN growth pass in Benjamin Graham and InvestingPH.
- `docs/manual-tests/unusable-earnings-and-dividend-yield.md`: new, rows 1 to 8 below.
- `docs/manual-tests/margin-of-safety-and-test-suite.md`: the test suite row had a fixed count of 42, which this branch makes wrong.
- The plan and the PR description: both said Yahoo was blocked, which is no longer why the check is outstanding.

## 7. Manual testing for this branch

Set up as in `docs/TESTING_AND_EVALUATION.md` and run from the repo root. On Windows, use Git Bash.

| Functionality | How to simulate/test | Expected output | Mode | Verified |
|---|---|---|---|---|
| 1. A missing, zero, negative, `'Infinity'` or NaN P/E fails Lynch, InvestingPH and Investing with Tom, with no crash (offline) | `python -c "import peter_lynch as p, investing_PH as h, investing_w_tom as t; bad = [None, 0, -10, 'Infinity', float('nan')]; print([p.run('X', 0.30, b, 2) for b in bad], [h.run('X', 2, 0.15, 1, b) for b in bad], [t.run('X', 1, 2, 0.15, b) for b in bad])"` | Exits 0 and prints `[0, 0, 0, 0, 0] [0, 0, 0, 0, 0] [0, 0, 0, 0, 0]` | cli | ✅ auto: exit 0, printed three lists of `[0, 0, 0, 0, 0]` |
| 2. Missing, zero or negative earnings fail the same three models even when P/E is positive (offline) | `python -c "import peter_lynch as p, investing_PH as h, investing_w_tom as t; bad = [None, 0, -2]; print([p.run('X', 0.30, 10, b) for b in bad], [h.run('X', b, 0.15, 1, 10) for b in bad], [t.run('X', 1, b, 0.15, 10) for b in bad])"` | Exits 0 and prints `[0, 0, 0] [0, 0, 0] [0, 0, 0]` | cli | ✅ auto: exit 0, printed `[0, 0, 0] [0, 0, 0] [0, 0, 0]` |
| 3. Negative earnings with a negative P/E do not multiply into a pass, while the same stock with positive values passes (offline) | `python -c "import investing_PH as h, investing_w_tom as t; print(h.run('X', -2, 0.15, 1, -10), t.run('X', 1, -2, 0.15, -10), h.run('X', 2, 0.15, 1, 10), t.run('X', 1, 2, 0.15, 10))"` | Exits 0 and prints `0 0 1 1` | cli | ✅ auto: exit 0, printed `0 0 1 1` |
| 4. A stock with no dividend yield can pass Lynch on growth alone: 15% growth at P/E 10 passes, 14% does not (offline, made-up stock) | `python -c "import peter_lynch as p; from types import SimpleNamespace as N; p.yf = N(Ticker=lambda s: N(info={})); print(p.run('X', 0.15, 10, 2), p.run('X', 0.14, 10, 2))"` | Exits 0 and prints `1 0` | cli | ✅ auto: exit 0, printed `1 0` |
| 5. The code reads a yield of 2.27 as 2.27%, so a stock with 5% growth and P/E 25 fails Lynch (offline, made-up stock). This does not show which unit Yahoo sends; row 7 does | `python -c "import peter_lynch as p; from types import SimpleNamespace as N; p.yf = N(Ticker=lambda s: N(info={'dividendYield': 2.27})); print(p.run('X', 0.05, 25, 2))"` | Exits 0 and prints `0` (it was `1` when the yield was multiplied by 100) | cli | ✅ auto: exit 0, printed `0` |
| 6. The whole analysis finishes and scores a stock with a P/E of 0, and one with negative earnings (offline, made-up stock) | `python -c "import master; from types import SimpleNamespace as N; s = lambda pe, eps: N(ticker='X.NZ', info={'shortName': 'Test Co', 'currentPrice': 5, 'trailingEps': eps, 'trailingPE': pe, 'dividendYield': 2.0}, dividends={}, history=lambda period: N(empty=False), get_cashflow=lambda **k: {}, get_growth_estimates=lambda **k: {'stockTrend': {'+1y': 0.15}}); f = lambda *a: (setattr(master.yf, 'Ticker', lambda t: s(*a)), master.run_analysis_one_stock(s(*a), 0.10, 4.4))[1]; print(f(10, 2)); print(f(0, 2)); print(f(-10, -2))"` | Exits 0 with no traceback. The three printed lists are `['X.NZ', 'Test Co', 4]` (usable values), `['X.NZ', 'Test Co', 1]` (P/E of 0) and `['X.NZ', 'Test Co', 0]` (negative earnings), each after a `Value Score for X.NZ:` line with the same score | cli | ✅ auto: exit 0, no traceback, scores 4, 1, 0 in both the score lines and the lists |
| 7. Yahoo sends `dividendYield` as a percentage (needs Yahoo Finance) | `python -c "import yfinance as yf; print('yfinance', yf.__version__); f = lambda i: (i.get('dividendYield'), i.get('dividendRate'), i.get('currentPrice')); [print(s, 'dividendYield', y, 'dividendRate', r, 'currentPrice', p, 'expected yield', round(100 * r / p, 2) if r and p else None) for s in ['KO', 'AAPL', 'SPK.NZ'] for y, r, p in [f(yf.Ticker(s).info)]]"` | For all three stocks the values are present, and `dividendYield` is close to `expected yield`, which is `100 * dividendRate / currentPrice`. KO is about 2 to 3. A KO value near 0.02 is a **fail**: the yield is a fraction and the code is wrong. If every value is `None`, or there is a 401, 429 or rate limit error, the row **could not be checked**; that is not a pass. Try again later or from another connection | cli | ✅ auto: yfinance 1.9.0; yield vs expected: KO 2.23 vs 2.23, AAPL 0.31 vs 0.31, SPK.NZ 6.93 vs 6.88 |
| 8. A stock whose growth estimate is NaN, missing or infinite fails Lynch, with or without a dividend, while negative growth is still scored: -5% growth with a 20% yield at P/E 10 passes (offline, made-up stock) | `python -c "import peter_lynch as p; from types import SimpleNamespace as N; f = lambda g, info: (setattr(p, 'yf', N(Ticker=lambda s: N(info=info))), p.run('X', g, 10, 2))[1]; bad = [float('nan'), None, float('inf')]; print([f(g, {}) for g in bad], [f(g, {'dividendYield': 2.0}) for g in bad], f(-0.05, {'dividendYield': 20.0}))"` | Exits 0 and prints `[0, 0, 0] [0, 0, 0] 1` | cli | ✅ auto: exit 0, printed `[0, 0, 0] [0, 0, 0] 1` |
| 9. The full test suite passes (offline) | `python -m pytest` | Exits 0; the last line says `112 passed` | cli | ✅ auto: exit 0, `112 passed` |

### Verification run
- Commit: a49fc09 · Date: 2026-12-29 · Result: PASS
- ✅ 9 · ❌ 0 · 👤 0 (of which 0 were automatable rows that could not run)

## 8. Ready to merge? / Suggested further changes?
Not yet. The code is approved and I suggest no code changes, but run row 7 first. If it passes, criterion 4 is met and the PR is ready: remove the first entry in `docs/TODO.md`. If KO shows about 0.02, send it back to restore the conversion to a percentage. If Yahoo refuses again, criterion 4 stays unverified, and merging means accepting the risk in §4.1.

## Cloud handoff
Issue: #3
PR: #35
Branch: feat/issue-3-lynch-pe-guard
Base: dev
Plan: plan/issue-3-lynch-pe-guard.md
Reviewed: b5fa0ec02c5f5a5488dec9fe4071a803bfc8fa88
Needs Verify: 7
