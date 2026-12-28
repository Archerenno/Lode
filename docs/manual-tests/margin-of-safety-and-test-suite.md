# Margin of safety and test suite

Set up the environment as described in
[Local verification setup](../TESTING_AND_EVALUATION.md#local-verification-setup)
and run each command from the repo root with it active.

| Functionality | How to simulate/test | Expected output | Mode |
|---|---|---|---|
| Dependencies install from scratch, including `pytest` | From the repo root: `python -m venv /tmp/lode-check && /tmp/lode-check/bin/pip install -q -r requirements.txt && /tmp/lode-check/bin/python -m pytest --version` (on Windows, in Git Bash, use `Scripts/` in place of `bin/`) | Exits 0 and prints `pytest` followed by a version of 8 or higher | cli |
| The full suite passes | `python -m pytest` | Exits 0; the last line counts only `passed` tests, with none failed | cli |
| Importing the main script does nothing | `python -c "import master"` | Exits 0 and prints nothing | cli |
| Changing the one setting moves a buy price | `python -c "import config, dividend_discount as d; print(round(d.calc_value(0.05, 0.10, 2.0), 2)); config.MARGIN_OF_SAFETY = 0.5; print(round(d.calc_value(0.05, 0.10, 2.0), 2))"` | Prints `29.4`, then `21.0` | cli |
| Documented single-stock analysis works on live data (needs Yahoo Finance) | Run the command under "Single-stock analysis" in `docs/TESTING_AND_EVALUATION.md` | Exits 0. Prints `Value Score for FCG.NZ: N`, then a list `['FCG.NZ', '<company name>', N]` with the same whole number N from 0 to 6. The name is not `Not Found` | cli |
| Running the script still analyses the sample stock (needs Yahoo Finance) | `python master.py` | Exits 0 and prints one line, `Value Score for FCG.NZ: N`, with N from 0 to 6 | cli |
