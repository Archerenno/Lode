# Dividend discount model

Set up the environment as described in
[Local verification setup](../TESTING_AND_EVALUATION.md#local-verification-setup)
and run each command from the repo root with it active. On Windows, use Git Bash.
Every row runs offline, with made-up stock data.

| Functionality | How to simulate/test | Expected output | Mode |
|---|---|---|---|
| Cost of equity at a 4.8% treasury yield, for beta 1.0, beta 1.2 and no beta | `python -c "import types, yfinance as yf, dividend_discount as d; f = lambda b: (setattr(yf, 'Ticker', lambda s: types.SimpleNamespace(info={'beta': b}, dividends={})), round(d.get_stock_data('X', 0.048)[1], 4))[1]; print(f(1.0), f(1.2), f(None))"` | Prints `0.08 0.0864 0.08` | cli |
| Changing the expected market return setting to 10% changes the cost of equity (beta 1.2) | `python -c "import types, config, yfinance as yf, dividend_discount as d; config.EXPECTED_MARKET_RETURN = 0.10; yf.Ticker = lambda s: types.SimpleNamespace(info={'beta': 1.2}, dividends={}); print(round(d.get_stock_data('X', 0.048)[1], 4))"` | Prints `0.1104` | cli |
| No value when dividend growth equals or exceeds an 8% cost of equity; a normal value at 5% growth | `python -c "import dividend_discount as d; print(d.calc_value(0.08, 0.08, 1.0), d.calc_value(0.10, 0.08, 1.0), round(d.calc_value(0.05, 0.08, 1.0), 2))"` | Prints `None None 24.5` | cli |
| A stock with a flat dividend of 1.00 passes only below its buy price of 8.75 | `python -c "import types, yfinance as yf, dividend_discount as d; yf.Ticker = lambda s: types.SimpleNamespace(info={'beta': 1}, dividends={str(y) + '-06-01': 1.0 for y in range(2020, 2025)}); print(d.run('X', 0.048, 8.74), d.run('X', 0.048, 8.76))"` | Prints `1 0` | cli |
| A stock whose dividend grows 10% a year (above its 8% cost of equity) fails at any price | `python -c "import types, yfinance as yf, dividend_discount as d; yf.Ticker = lambda s: types.SimpleNamespace(info={'beta': 1}, dividends={str(2020 + n) + '-06-01': 1.1 ** n for n in range(5)}); print(d.run('X', 0.048, 0.01))"` | Prints `0` | cli |
| The code no longer calls the discount rate WACC | `git grep -n -i wacc -- "*.py"; echo "exit $?"` | Prints only `exit 1` (no matches) | cli |
