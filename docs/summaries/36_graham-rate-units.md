# Summary: Graham formula rate units (PR #36, issue #6)

## 1. Criticality
Criticality: med
Rated: 13088b83d0786ec518b3479e7f242082d3090159

- Technical risk: med. Two acceptance criteria (the documented convention and the removed constants) have no automated test, and more than one review round was needed: two of the four reviews declined it (§2.4). If the conversion were wrong, the Graham check would pass or fail the wrong stocks and shift their value score by one point, which could mislead a buying decision. The formula and all three ways of reaching it are tested on both sides of the buy price. Reverting the PR restores the old code, and result files can be rebuilt by scanning again.
- Design decisions: low. This is a bug fix that makes the check follow the formula it was meant to use (§3).
- Considered higher: high, because Graham results will change for many stocks. It didn't apply: nothing irreversible happens, and the way stocks are scored is the same.
- Before the change: med. It didn't move: the added earnings check only prevents wrong passes, and the merge with `dev` changed only test inputs for this feature.
- Criteria resting only on testing-table rows: 5, 6

## 2. What was built
### 2.1 The Graham value is now correct
Graham's formula estimates what a share is worth from its earnings, expected growth and the current AAA bond yield. It expects growth and yield as whole percentages (8 for 8%), but the code gave it growth as a fraction (0.08), so growth hardly counted. The single-stock path also gave it the yield as a fraction, which made values 100 times too high.

The formula in `benjamin_graham.py` now does both conversions itself. For earnings of 2.00 per share, 8% growth and a 5.9% yield:

| Path | Buy price before | Buy price now |
|---|---|---|
| Full market scan | 9.04 | 25.58 |
| Single stock, using the built-in sample's yield | 904.16 | 25.58 |

### 2.2 One convention for rates
Both paths now agree because rates are always passed around as fractions. The full scan still asks for percentages and divides the AAA yield by 100 as soon as it is typed, as it already did for the treasury yield (`evaluate_market` in `master.py`). The convention is written down in the README.

### 2.3 Constants
`PE_NO_GROWTH` (7) was removed: the formula uses 8.5, so using 7 would have changed the result. The 4.4 constant is now used by the formula and renamed `BASE_AAA_BOND_YIELD`, because it is an AAA yield, not AA.

### 2.4 Companies making a loss
Review found that correct units opened a new hole. When a company makes a loss and its earnings are forecast to fall by more than 4.25%, the formula multiplies two negatives and gets a positive value, so the company could pass. The Graham check (`run` in `benjamin_graham.py`) now fails any company with zero or negative earnings, and tests cover this.

A later review found that two test files newly added on `dev` still passed the yield in the old unit, which broke nine tests once merged. `dev` is now merged in and those tests use the fraction.

The earnings check is the only addition to the plan.

## 3. Design decisions
There are no conceptual changes. Users will notice different Graham results: in full scans more growing companies pass, and in single-stock runs the check is no longer almost always passed. Scores in older result files are not comparable with new ones.

Three choices were the planner's:

- ASSUMED: decimal fractions are the convention, not percentages (because most of the code and yfinance's growth estimate already use them).
- ASSUMED: the prompts keep asking for percentages and convert at input (because that is what users type today).
- ASSUMED: using one-year analyst growth as Graham's g is left unchanged (because the issue covers units only). See §5.1 for its effect.

## 4. Technical notes
- **Changed input:** `run_analysis_one_stock` now expects the AAA yield as a fraction. Someone still passing `5.9` gets a value 100 times too low, so the Graham check nearly always fails, with no error.
- **Falling earnings:** for a profitable company, a forecast fall of more than 4.25% now makes the value negative, so the check fails at any price. Companies with zero or negative earnings always fail.

## 5. What to check before merging
### 5.1 One-year growth now has a large effect
Graham meant long-term growth, but the code uses next year's estimate with no upper limit. When this summary was first written, yfinance gave Air New Zealand (AIR.NZ) growth of 146%. That makes the multiplier on its earnings about 300, against about 11 before this fix. A profitable stock with a rebound forecast like this will pass the Graham check almost regardless of price. Air New Zealand itself fails, because its trailing earnings are negative. The old bug hid this. #44 covers it by capping growth at 15%, and #17 looks for 5-year estimates.

### 5.2 A missing growth estimate counts as a pass
This was there before the PR and is not changed by it. yfinance returns "not a number" (NaN) for stocks without an estimate, which skips the 8% fallback. The Graham and InvestingPH checks then pass at any price. #44 covers Graham and #41 covers InvestingPH. According to #44, 95 of the 163 NZX tickers with a price had no estimate on 2026-12-29, so this affects much of a scan. FCG.NZ, the built-in sample, had none when first checked, so its live score does not show whether this fix works.

Trailing earnings of NaN also pass the Graham check, because the new check in §2.4 doesn't catch NaN. That was also so before this PR, and neither issue mentions it. No real stock was seen with this.

### 5.3 One rate doesn't follow the convention
The Peter Lynch check keeps the dividend yield as a percentage, as yfinance gives it. #3 fixed the extra multiplication by 100, and the README names this as an exception.

## 6. Docs updated
- `README.md`: added the "Units for rates" section.
- `docs/manual-tests/graham-rate-units.md`: new test table for this feature, with notes on old result files and the yield's unit.
- `docs/manual-tests/unusable-earnings-and-dividend-yield.md`: row 6 now passes the AAA yield as a fraction.
- `docs/TODO.md`: added the follow-up from §5.1. The one from §5.2 was already there. Both now name the issues that cover them, and the NaN earnings case is noted.
- `docs/NEXT_STEPS.md`: #3 and #6 are marked done, leaving #5 as the reason not to trust scans.
- `docs/TESTING_AND_EVALUATION.md`: the single-stock command and its explanation use fractions for both yields.

## 7. Manual testing for this branch
Set up the environment as in `docs/TESTING_AND_EVALUATION.md`, then run each command from the repo root (on Windows, in Git Bash).

| Functionality | How to simulate/test | Expected output | Mode | Verified |
|---|---|---|---|---|
| 1. The Graham buy price is 25.58 for EPS 2.00, growth 8% and AAA yield 5.9% | `python -c "import benjamin_graham as b; print([b.run('X', 0.059, p, 2.0, 0.08) for p in (25.57, 25.59)])"` | Prints `[1, 0]`: a pass just below the buy price and a fail just above it | cli | pending |
| 2. A forecast fall in earnings of more than 4.25% fails the Graham check at any price, for a profitable company | `python -c "import benjamin_graham as b; print([b.run('X', 0.059, 0.01, 2.0, g) for g in (-0.04, -0.05)])"` | Prints `[1, 0]` | cli | pending |
| 3. Zero or negative earnings always fail the Graham check, even with a steep forecast fall | `python -c "import benjamin_graham as b; print([b.run('X', 0.059, 0.01, e, g) for e in (-2.0, 0) for g in (0.08, -0.10)])"` | Prints `[0, 0, 0, 0]` | cli | pending |
| 4. The full scan turns typed percentages into fractions (the stock analysis is replaced by a print, so no network is used) | `printf '4.78\n5.9\n' \| python -c "import master, yfinance as yf; from types import SimpleNamespace as N; master.NZX_TICKERS = ['X']; yf.Tickers = lambda s: N(tickers={'X.NZ': None}); master.print_to_csv = lambda d: None; master.run_analysis_one_stock = lambda s, t, a: print('yields', round(t, 4), round(a, 4)); master.evaluate_market()"` | Exits 0. After the two prompts, prints `yields 0.0478 0.059`, then `1/1` | cli | pending |
| 5. The old unused constants are gone | `git grep -nE "PE_NO_GROWTH\|AVG_AA_BOND_YIELD_PERCENT" -- '*.py'` | Prints nothing and exits 1 | cli | pending |
| 6. The unit convention is documented | `grep -A 2 "### Units for rates" README.md` | Prints the heading, then a paragraph starting `In code, every rate is a decimal fraction` | cli | pending |
| 7. The full suite passes | `python -m pytest` | Exits 0; the last line counts only `passed` tests, with none failed | cli | pending |
| 8. Documented single-stock analysis works on live data (needs Yahoo Finance) | Run the command under "Single-stock analysis" in `docs/TESTING_AND_EVALUATION.md` | Exits 0. Prints `Value Score for FCG.NZ: N`, then a list `['FCG.NZ', '<company name>', N]` with the same whole number N from 0 to 6. The name is not `Not Found` | cli | pending |
| 9. Running the script still analyses the sample stock (needs Yahoo Finance) | `python master.py` | Exits 0 and prints one line, `Value Score for FCG.NZ: N`, with N from 0 to 6 | cli | pending |

### Verification run
- Skipped (this was built in a cloud session, where Verify doesn't run; it can run on the laptop with /autoship-land)

## 8. Recommendation
**Ready to merge?** Yes. The formula matches the issue's worked example, and review approved it after dev was merged in and two test files were updated to the new unit.

**Suggested further changes?** None on this branch. Do #44 soon after, ideally before relying on scan results, and include NaN earnings in it.

## Cloud handoff
Issue: #6
PR: #36
Branch: feat/issue-6-graham-rate-units
Base: dev
Plan: plan/issue-6-graham-rate-units.md
Reviewed: a84e24c91d7cf37c084b7c625cf4cc8cb3032901
Needs Verify: none
