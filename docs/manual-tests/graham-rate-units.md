# Graham formula rate units

Set up the environment as described in
[Local verification setup](../TESTING_AND_EVALUATION.md#local-verification-setup)
and run each command from the repo root with it active. On Windows, use Git Bash.

- Graham scores in result files made before #6 used the wrong units, so don't
  compare them with newer ones.
- `run_analysis_one_stock` expects the AAA yield as a fraction. Passing `5.9`
  instead of `0.059` gives no error, but the value is 100 times too low and the
  Graham check nearly always fails.

| Functionality | How to simulate/test | Expected output | Mode |
|---|---|---|---|
| The Graham buy price is 25.58 for EPS 2.00, growth 8% and AAA yield 5.9% | `python -c "import benjamin_graham as b; print([b.run('X', 0.059, p, 2.0, 0.08) for p in (25.57, 25.59)])"` | Prints `[1, 0]`: a pass just below the buy price and a fail just above it | cli |
| A forecast fall in earnings of more than 4.25% fails the Graham check at any price, for a profitable company | `python -c "import benjamin_graham as b; print([b.run('X', 0.059, 0.01, 2.0, g) for g in (-0.04, -0.05)])"` | Prints `[1, 0]` | cli |
| Zero or negative earnings always fail the Graham check, even with a steep forecast fall | `python -c "import benjamin_graham as b; print([b.run('X', 0.059, 0.01, e, g) for e in (-2.0, 0) for g in (0.08, -0.10)])"` | Prints `[0, 0, 0, 0]` | cli |
| The full scan turns typed percentages into fractions (the stock analysis is replaced by a print, so no network is used) | `printf '4.78\n5.9\n' \| python -c "import master, yfinance as yf; from types import SimpleNamespace as N; master.NZX_TICKERS = ['X']; yf.Tickers = lambda s: N(tickers={'X.NZ': None}); master.print_to_csv = lambda d: None; master.run_analysis_one_stock = lambda s, t, a: print('yields', round(t, 4), round(a, 4)); master.evaluate_market()"` | Exits 0. After the two prompts, prints `yields 0.0478 0.059`, then `1/1` | cli |
| The old unused constants are gone | `git grep -nE "PE_NO_GROWTH\|AVG_AA_BOND_YIELD_PERCENT" -- '*.py'` | Prints nothing and exits 1 | cli |
| The unit convention is documented | `grep -A 2 "### Units for rates" README.md` | Prints the heading, then a paragraph starting `In code, every rate is a decimal fraction` | cli |
