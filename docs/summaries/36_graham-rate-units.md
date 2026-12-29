# Summary: Graham formula rate units (PR #36, issue #6)

## 1. Criticality
Criticality: med

- Technical risk: med. Two acceptance criteria (the documented convention and the removed constants) have no automated test. If the conversion were wrong, the Graham check would pass or fail the wrong stocks and shift their value score by one point, which could mislead a buying decision. The formula and all three ways of reaching it are tested on both sides of the buy price. Reverting the PR restores the old code, and result files can be rebuilt by scanning again.
- Design decisions: low. This is a bug fix that makes the check follow the formula it was meant to use (§3).
- Considered higher: high, because Graham results will change for many stocks. It didn't apply: nothing irreversible happens, and the way stocks are scored is the same.
- Criteria resting only on testing-table rows: 4, 5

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

There is no divergence from the plan.

## 3. Design decisions
There are no conceptual changes. Users will notice different Graham results: in full scans more growing companies pass, and in single-stock runs the check is no longer almost always passed. Scores in older result files are not comparable with new ones.

Three choices were the planner's:

- ASSUMED: decimal fractions are the convention, not percentages (because most of the code and yfinance's growth estimate already use them).
- ASSUMED: the prompts keep asking for percentages and convert at input (because that is what users type today).
- ASSUMED: using one-year analyst growth as Graham's g is left unchanged (because the issue covers units only). See §5.1 for its effect.

## 4. Technical notes
- **Changed input:** `run_analysis_one_stock` now expects the AAA yield as a fraction. Someone still passing `5.9` gets a value 100 times too low, so the Graham check nearly always fails, with no error.
- **Falling earnings:** a forecast fall of more than 4.25% now makes the value negative, so the check fails at any price. That follows from the formula.

## 5. What to check before merging
### 5.1 One-year growth now has a large effect
Graham meant long-term growth, but the code uses next year's estimate with no upper limit. While writing this summary, yfinance gave Air New Zealand (AIR.NZ) growth of 146%. That makes the multiplier on its earnings about 300, against about 11 before this fix. Such rebound stocks will pass the Graham check almost regardless of price. The old bug hid this. A cap is the likely remedy, and #17 looks for 5-year estimates.

### 5.2 A missing growth estimate counts as a pass
This was there before the PR and is not changed by it. yfinance returns "not a number" for Fonterra's (FCG.NZ) growth, which skips the 8% fallback. The Graham and InvestingPH checks then pass at any price, and so does Peter Lynch for a stock with a dividend yield. FCG.NZ is the built-in sample, so its live score (4 when run for this summary) does not show whether this fix works. Of ten NZX stocks tried, only FCG.NZ had this problem. It has no issue yet.

### 5.3 One rate doesn't follow the convention
The Peter Lynch check multiplies the dividend yield by 100, but yfinance 1.9.0 already returns a percentage (5.98 for FCG.NZ). The yield is therefore counted 100 times too high. #3 already covers this, and the README now names it as an exception.

## 6. Docs updated
- `README.md`: added the dividend yield exception to the units section.
- `docs/manual-tests/graham-rate-units.md`: new test table for this feature.
- `docs/manual-tests/margin-of-safety-and-test-suite.md`: the expected test count is now 50.
- `docs/TODO.md`: added the follow-ups from §5.1 and §5.2.
- `docs/NEXT_STEPS.md`: #4 and #6 are marked done, leaving #5 as the reason not to trust scans.

`docs/TESTING_AND_EVALUATION.md` was already corrected by the implementation.

## 7. Manual testing for this branch
Set up the environment as in `docs/TESTING_AND_EVALUATION.md`, then run each command from the repo root (on Windows, in Git Bash).

| Functionality | How to simulate/test | Expected output | Mode | Verified |
|---|---|---|---|---|
| 1. The Graham buy price is 25.58 for EPS 2.00, growth 8% and AAA yield 5.9% | `python -c "import benjamin_graham as b; print([b.run('X', 0.059, p, 2.0, 0.08) for p in (25.57, 25.59)])"` | Prints `[1, 0]`: a pass just below the buy price and a fail just above it | cli | pending |
| 2. A forecast fall in earnings of more than 4.25% always fails the Graham check | `python -c "import benjamin_graham as b; print([b.run('X', 0.059, 0.01, 2.0, g) for g in (-0.04, -0.05)])"` | Prints `[1, 0]` | cli | pending |
| 3. The full scan turns typed percentages into fractions (the stock analysis is replaced by a print, so no network is used) | `printf '4.78\n5.9\n' \| python -c "import master, yfinance as yf; from types import SimpleNamespace as N; master.NZX_TICKERS = ['X']; yf.Tickers = lambda s: N(tickers={'X.NZ': None}); master.print_to_csv = lambda d: None; master.run_analysis_one_stock = lambda s, t, a: print('yields', round(t, 4), round(a, 4)); master.evaluate_market()"` | Exits 0. After the two prompts, prints `yields 0.0478 0.059`, then `1/1` | cli | pending |
| 4. The old unused constants are gone | `git grep -nE "PE_NO_GROWTH\|AVG_AA_BOND_YIELD_PERCENT" -- '*.py'` | Prints nothing and exits 1 | cli | pending |
| 5. The unit convention is documented | `grep -A 2 "### Units for rates" README.md` | Prints the heading, then a paragraph starting `In code, every rate is a decimal fraction` | cli | pending |
| 6. The full suite passes | `python -m pytest` | Exits 0; the last line says `50 passed` | cli | pending |
| 7. Documented single-stock analysis works on live data (needs Yahoo Finance) | Run the command under "Single-stock analysis" in `docs/TESTING_AND_EVALUATION.md` | Exits 0. Prints `Value Score for FCG.NZ: N`, then a list `['FCG.NZ', '<company name>', N]` with the same whole number N from 0 to 6. The name is not `Not Found` | cli | pending |
| 8. Running the script still analyses the sample stock (needs Yahoo Finance) | `python master.py` | Exits 0 and prints one line, `Value Score for FCG.NZ: N`, with N from 0 to 6 | cli | pending |

### Verification run
- Skipped (this was built in a cloud session, where Verify doesn't run; it can run on the laptop with /autoship-land)

## 8. Recommendation
**Ready to merge?** Yes. The formula matches the issue's worked example, and review approved it in the first round.

**Suggested further changes?** None on this branch. Open issues for §5.1 and §5.2, ideally before relying on scan results.
