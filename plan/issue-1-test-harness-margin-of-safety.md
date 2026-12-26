# Plan: test harness and a single margin-of-safety setting

## Source

Issue #1 (all sections). Related bugs that this work must not fix or lock in:
#2, #3, #5, #6.

## Acceptance criteria

- [ ] `pytest` added to `requirements.txt`; tests live in `tests/`.
- [ ] Tests never hit the network: yfinance data is supplied as recorded fixtures or mocks.
- [ ] One config value `MARGIN_OF_SAFETY = 0.30` (e.g. `config.py`); every model's buy price is `value * (1 - MARGIN_OF_SAFETY)`. No `0.7` literals remain.
- [ ] At least one test per model's core calculation, with the hand-worked expected value explained in a comment.
- [ ] `master.py` runs only under `if __name__ == "__main__":`, so importing it does no analysis or network calls.
- [ ] `docs/TESTING_AND_EVALUATION.md` exists with a `## Local verification setup` section in the format from `.claude/skills/verify/SKILL.md` (CLI app: how to run a single-stock analysis and the full test suite).

## Approach

- `config.py` holds `MARGIN_OF_SAFETY`. Models use `config.MARGIN_OF_SAFETY` at
  call time (not `from config import ...`), so a test can change the value and
  show that every model follows it.
- `master.py`: move the sample run and the commented `evaluate_market()` under a
  main guard. No other behaviour changes.
- `tests/conftest.py` replaces `yf.Ticker` and `yf.Tickers` with a fake and
  blocks sockets and `curl_cffi` requests for every test. Blocking sockets alone
  is not enough, because yfinance sends requests through `curl_cffi`.
- Move `test_dividend_discount.py` into `tests/` unchanged.
- Test inputs are chosen so the expected results stay true after the open bugs
  are fixed (for example beta 0 for cost of equity, zero growth for Graham).

## Assumptions

- ASSUMED: Peter Lynch has no buy price and gets no margin of safety (because it
  is a ratio screen with no estimated value, and adding one would change results).
- ASSUMED: fixtures are hand-made synthetic values, not recorded Yahoo data
  (because Yahoo is unreachable from the build machine; the issue allows mocks).
- ASSUMED: the existing dividend test moves to `tests/` (because the criterion
  says tests live there).
- ASSUMED: the README is left alone (because permanent docs are updated at
  Summarize; its `python master.py` instructions still work).
