# PR #32: test harness and a single margin-of-safety setting

[Issue #1](https://github.com/Archerenno/Lode/issues/1) · [PR #32](https://github.com/Archerenno/Lode/pull/32) · base `dev`

## 1. Criticality
Criticality: med

- Technical risk: med. The change touches five valuation models at once, adds a dependency (`pytest`), and the setup guide it adds is checked by no automated test. The specific risk is a model applying the wrong margin, which would show stocks as cheap or expensive when they are not. The tests check each model at 30% and at 50%. Reverting the PR would put everything right, because it stores and migrates nothing.
- Design decisions: med. The margin of safety becomes a setting that can be changed in one place (§3.1). The default is still 30%, so scores do not change.
- Considered higher: high on design, because the margin of safety is a core rule. It did not apply because neither the rule nor its default changes.
- Criteria resting only on testing-table rows: rows 1 and 5 (`pytest` installing from `requirements.txt`; the documented single-stock command)

## 2. What was built

### 2.1 One margin of safety
Five models estimate what a share or company is worth, then only call it a buy if the price is well below that. The "well below" part was a separate hard-coded `* 0.7` in each model, so trying a stricter margin meant finding and editing them all. It is now one number, `MARGIN_OF_SAFETY = 0.30` in `config.py`, and all five use it. In Python `1 - 0.30` is exactly `0.7`, so today's results are identical.

### 2.2 An offline test suite
Before this, a maths fix could not be shown to work or to stay working. There are now 42 tests. Each model has at least one whose expected answer is worked out by hand in a comment. Others run the whole single-stock analysis on a made-up stock that should score 6 and one that should score 0.

The tests never contact Yahoo Finance. They use a stand-in for the data library (`tests/conftest.py`), and any attempt to reach the network fails the test.

### 2.3 The main script can be loaded safely
Loading `master.py` from other code used to start a live analysis immediately. The sample analysis now runs only when the script is run directly, which the tests and the documented single-stock command depend on. `python master.py` behaves as before.

### 2.4 Compared with the plan
No divergence. All six acceptance criteria were built as planned.

## 3. Design decisions

### 3.1 The margin of safety is a setting
This touches the buy decision in five of the six models, which is the core of the product. Before, the margin was fixed unless you edited five files. Now one edit changes them all together. The issue chose this. It also means models cannot have different margins, which could matter if some estimates deserve more caution than others.

### 3.2 Peter Lynch is left out
The Peter Lynch check compares growth plus dividend yield with the P/E ratio. It never estimates a value, so there is nothing to take a margin off, and changing the setting does not affect its result. This was the planner's assumption. The alternative, a stricter pass mark, would have changed current scores.

## 4. Technical notes

- **Made-up test data.** The planner chose synthetic figures because Yahoo is unreachable from the build machine. They make the arithmetic easy to check, but if Yahoo's real data has a different shape from the stand-in, the tests would still pass while a real run failed or scored wrongly.
- **Known bugs are not locked in.** Inputs were chosen so the expected answers should stay right after #5 (cost of equity) and #6 (Graham units) are fixed. The other side of this is that passing tests do not mean those formulas are correct, so scores are still unreliable until both are merged.
- **The `0.7` check is broad.** One test fails if the number `0.7` appears in any top-level Python file or test, whatever it is used for. A future, unrelated `0.7` will trip it and the check will need narrowing.
- **Existing dividend test.** It moved into `tests/` unchanged, as the planner assumed. The new dividend maths tests are in a separate file, `tests/test_dividend_model.py`.

## 5. Check before merging

- **No live analysis has been run on this branch.** Yahoo Finance is blocked in the cloud session, so both live commands (rows 5 and 6) stop with a connection error. The model changes are small and tested, but the documented command has never been seen to succeed. Running row 5 on the laptop would settle it.
- **Two problems were noticed and left alone.** The discounted cash flow model crashes when a stock's free cash flow is exactly 0, which would stop a full scan. It has no issue yet, so it is recorded in `docs/TODO.md`. The Investing with Tom model is described as 10 years but grows and discounts over 9, which #16 already covers.

## 6. Docs updated

- `README.md`: lists the new files and `pytest`, explains how to change the margin, and corrects the sample call to match `master.py` (the mismatch predates this PR).
- `docs/TESTING_AND_EVALUATION.md`: setup guide added by the build; now also points to the manual tests.
- `docs/manual-tests/margin-of-safety-and-test-suite.md`: new, holds the table below.
- `docs/TODO.md`: new, records the free cash flow crash.
- `docs/NEXT_STEPS.md`: marks #1 as done.

## 7. Manual testing for this branch

Run from the repo root with the environment from `docs/TESTING_AND_EVALUATION.md` active.

| # | Functionality | How to simulate/test | Expected output | Mode | Verified |
|---|---|---|---|---|---|
| 1 | Dependencies install from scratch, including `pytest` | From the repo root: `python -m venv /tmp/lode-check && /tmp/lode-check/bin/pip install -q -r requirements.txt && /tmp/lode-check/bin/python -m pytest --version` | Exits 0 and prints `pytest` followed by a version of 8 or higher | cli | 👤 steps not reproducible as written: the row uses `bin/`, but a Windows venv has `Scripts/` (literal run exited 127). With `Scripts/` substituted it exited 0 and printed `pytest 9.2.0` |
| 2 | The full suite passes | `python -m pytest` | Exits 0; the last line says `42 passed` | cli | ✅ auto: exit 0, `42 passed in 0.44s` |
| 3 | Importing the main script does nothing | `python -c "import master"` | Exits 0 and prints nothing | cli | ✅ auto: exit 0, no output |
| 4 | Changing the one setting moves a buy price | `python -c "import config, dividend_discount as d; print(round(d.calc_value(0.05, 0.10, 2.0), 2)); config.MARGIN_OF_SAFETY = 0.5; print(round(d.calc_value(0.05, 0.10, 2.0), 2))"` | Prints `29.4`, then `21.0` | cli | ✅ auto: exit 0, printed `29.4` then `21.0` |
| 5 | Documented single-stock analysis works on live data (needs Yahoo Finance) | Run the command under "Single-stock analysis" in `docs/TESTING_AND_EVALUATION.md` | Exits 0. Prints `Value Score for FCG.NZ: N`, then a list `['FCG.NZ', '<company name>', N]` with the same whole number N from 0 to 6. The name is not `Not Found` | cli | ✅ auto: exit 0, `Value Score for FCG.NZ: 4`, then `['FCG.NZ', 'Fonterra Co-operative Group Lim', 4]` |
| 6 | Running the script still analyses the sample stock (needs Yahoo Finance) | `python master.py` | Exits 0 and prints one line, `Value Score for FCG.NZ: N`, with N from 0 to 6 | cli | ✅ auto: exit 0, one line `Value Score for FCG.NZ: 4` |

### Verification run
- Commit: a64945b · Date: 2026-12-26 · Result: PARTIAL
- ✅ 5 · ❌ 0 · 👤 1 (of which 1 was an automatable row that could not run)
- Row 1: the command is written for a POSIX venv layout and fails on Windows at `/tmp/lode-check/bin/pip`. The same steps with `Scripts/` in place of `bin/` passed, but that is not the row as written.
- Run on Windows with Python 3.12.15, in a new `.venv` built from `requirements.txt`.

## 8. Ready to merge? / Suggested further changes?

Ready to merge. The review approved the code at `c7ffd25` in one round, and all 42 tests pass. No further changes are needed on this branch. Suggested follow-up: open an issue for the free cash flow crash in §5.

## Cloud handoff
Issue: #1
PR: #32
Branch: feat/issue-1-test-harness-margin-of-safety
Base: dev
Plan: plan/issue-1-test-harness-margin-of-safety.md
Reviewed: 7894e5693ca0bf1c989b7ac0776748e8d525eb40
Needs Verify: 5
