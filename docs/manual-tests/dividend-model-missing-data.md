# Dividend model with missing data

Set up the environment as described in
[Local verification setup](../TESTING_AND_EVALUATION.md#local-verification-setup)
and run each command from the repo root with it active. Made-up data stands in
for Yahoo Finance, so no row needs internet access.

| Functionality | How to simulate/test | Expected output | Mode |
|---|---|---|---|
| Yahoo Finance unreachable: the dividend model scores 0 instead of crashing | In Git Bash, macOS or Linux: `HTTPS_PROXY=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 python -c "import dividend_discount as d; print(d.run('FCG.NZ', 0.0478, 5))"` (the proxy address is deliberately dead) | Exits 0 with no traceback. Prints a line starting `Dividend fetch failed for FCG.NZ:`, and the last line is `0`. Other connection warnings may appear | cli |
| Dividend fetch raises an error | `python -c "from unittest.mock import patch, PropertyMock as P; import dividend_discount as d; patch('yfinance.Ticker.dividends', new_callable=P, side_effect=ConnectionError('down')).start(); print(d.run('X.NZ', 0.10, 5))"` | Exits 0 and prints `Dividend fetch failed for X.NZ: down`, then `0` | cli |
| Dividend fetch returns nothing | `python -c "from unittest.mock import patch, PropertyMock as P; import dividend_discount as d; patch('yfinance.Ticker.dividends', new_callable=P, return_value=None).start(); print(d.run('X.NZ', 0.10, 5))"` | Exits 0 and prints `Dividend fetch failed for X.NZ: no data returned`, then `0` | cli |
| Stock that has never paid a dividend | `python -c "from unittest.mock import patch, PropertyMock as P; import dividend_discount as d; patch('yfinance.Ticker.dividends', new_callable=P, return_value={}).start(); patch('yfinance.Ticker.info', new_callable=P, return_value={'beta': 0}).start(); print(d.run('X.NZ', 0.10, 5))"` | Exits 0 and prints only `0` | cli |
| Stock with a zero dividend in one year (three years ago) | `python -c "import datetime; from unittest.mock import patch, PropertyMock as P; import dividend_discount as d; y = datetime.date.today().year; patch('yfinance.Ticker.dividends', new_callable=P, return_value={f'{y-n}-06-01': 0 if n == 3 else 1 for n in range(1, 6)}).start(); patch('yfinance.Ticker.info', new_callable=P, return_value={'beta': 0}).start(); print(d.run('X.NZ', 0.10, 5))"` | Exits 0 and prints only `0` | cli |
| Stock that paid every year is still valued and can pass | `python -c "import datetime; from unittest.mock import patch, PropertyMock as P; import dividend_discount as d; y = datetime.date.today().year; patch('yfinance.Ticker.dividends', new_callable=P, return_value={f'{y-n}-06-01': 1 for n in range(1, 6)}).start(); patch('yfinance.Ticker.info', new_callable=P, return_value={'beta': 0}).start(); print(d.run('X.NZ', 0.10, 5))"` | Exits 0 and prints only `1` | cli |
