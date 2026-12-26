# Plan: guard the P/E-based models against missing or non-positive earnings

## Source

Issue #3. It depends on #1 (test harness), which is merged. Scope: `peter_lynch.py`,
`investing_PH.py`, `investing_w_tom.py`, `master.py`.

## Acceptance criteria

From the issue, word for word:

1. Missing, zero or negative earnings/P/E: Lynch returns an explicit fail (or not applicable), never a crash.
2. The same guard covers the other P/E-based models, `investing_PH` and `investing_w_tom` (`master.py:103-106`).
3. A missing dividend yield counts as 0%, so non-dividend growth stocks can still pass Lynch (currently `peter_lynch.py:31` returns 0 when the yield is `None`).
4. Check the units of yfinance's `dividendYield` against a real ticker. Newer yfinance versions may already return a percentage, in which case the `* 100` at `peter_lynch.py:9` inflates it 100x.
5. Regression tests.

## Approach

- New `inputs.py` with one check, "is a finite number above 0". It rejects
  `None`, 0, negatives, `'Infinity'`, infinity and NaN, so the three models
  share one rule.
- Each model's `run()` applies the check to both P/E and trailing EPS and returns
  0 (fail). The guard sits in the models, not in `master.py`, so no caller can
  reach the division or a false pass. A negative EPS with a negative P/E would
  otherwise give a positive value in the two intrinsic value models.
- `peter_lynch.run()` gains a `ttm_eps` argument so it can apply the same rule.
- `master.py` drops its `'Infinity'` string checks and no longer needs its own
  P/E and EPS checks.
- A dividend yield that is not a positive number counts as 0.
- Remove the `* 100`: `dividendYield` is treated as already being a percentage.

## dividendYield units

Criterion 4 is **not complete**: no check against a real ticker was run, because
Yahoo Finance is blocked in the build environment. The change rests on:

- yfinance 1.9.0 (installed from `yfinance>=1.8.0`) does not rescale the field.
  `scrapers/quote.py`, `_fetch_info`, copies Yahoo's value into `info`.
- Third-party reports of live values from yfinance 0.2.66 and 1.2.0 show a
  percentage: SPY 0.99 beside `yield` 0.0099
  (https://github.com/Fincept-Corporation/FinceptTerminal/issues/405), and AAPL
  0.32 and KO 2.27 beside `trailingAnnualDividendYield` 0.0031 and 0.0222
  (https://github.com/jayrav13/tenor-tui/issues/63).

To settle it, run this where Yahoo Finance is reachable:

```
python -c "
import yfinance as yf
print('yfinance', yf.__version__)
for s in ['KO', 'AAPL', 'SPK.NZ']:
    i = yf.Ticker(s).info
    print(s, i.get('dividendYield'), i.get('trailingAnnualDividendYield'), i.get('dividendRate'), i.get('currentPrice'))
"
```

The change is right if `dividendYield` is close to
`100 * dividendRate / currentPrice` (for KO, a number around 2 or 3, not 0.02).

## Assumptions

ASSUMED: "fail" (a score of 0) rather than a separate "not applicable" result (because the score is a count of passes, and N/A handling is left to #21)

ASSUMED: a missing, zero or negative trailing EPS fails all three models even when P/E is positive (because the issue says "earnings/P/E" and failing is the cautious result)

ASSUMED: `dividendYield` is already a percentage (because of the evidence above; if wrong, yields are understated 100x, which can only turn a Lynch pass into a fail)
