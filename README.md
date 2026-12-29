# Stocks Analysis Project

A small Python project for screening stocks with a few value-investing models. The main workflow pulls market data from `yfinance`, runs several valuation checks, and writes results to a dated CSV file.

## What it does

- Loads a list of NZX tickers from `master.py`
- Fetches live stock data with `yfinance`
- Evaluates each stock using multiple valuation methods:
  - Benjamin Graham
  - Discounted cash flow
  - Peter Lynch Investing Model
  - Dividend discount model
  - Two investing models that originated from YT:
    - [InvestingPH Intrinsic Value Calculation](https://www.youtube.com/watch?v=eg7ipb-16Uo&list=PLefV4cLy6ox0eCFYCmEF09Wrupec_YMhH&index=13&t=468s)
    - [InvestingWithTom]()
- Exports results to `nz_stocks_<date>.csv`

## Files

- `master.py` - main orchestration script
- `config.py` - shared settings, including the margin of safety (`MARGIN_OF_SAFETY`)
- `tests/` - offline test suite, run with `python -m pytest`
- `benjamin_graham.py` - Benjamin Graham style valuation check
- `discounted_cashflow.py` - free cash flow based valuation (see [Discounted cash flow model](#discounted-cash-flow-model))
- `dividend_discount.py` - dividend discount model, using dividends from the last five complete calendar years (by ex-dividend date, not company fiscal year; the current year is left out, so the window moves every 1 January)
- `peter_lynch.py` - Peter Lynch style valuation check
- `investing_PH.py` - InvestingPH model
- `investing_w_tom.py` - Investing with Tom model
- `inputs.py` - shared checks that a value from `yfinance` is a finite number, or a finite number above zero
- `nz_stocks_*.csv` - generated output files
- `us_company_tickers.json` - ticker reference data

## Requirements

- Python 3.10+ recommended
- `yfinance`
- `pytest` (for the tests)

Create a virtual environment and install the dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

## Usage

The project is currently driven from `master.py`.

### Run a single sample analysis

`master.py` currently ends by running a sample analysis for `FCG.NZ`:

```python
run_analysis_one_stock(yf.Ticker("FCG.NZ"), 0.0478, 0.059)
```

This is useful for quick testing while developing.

### Run the full NZX scan

To process the full ticker list:

1. Uncomment `evaluate_market()` at the bottom of `master.py`
2. Comment out or remove the sample `run_analysis_one_stock(...)` call
3. Run the script

When prompted, enter:

- The 10-year Treasury yield for the market you are analysing
- The AAA bond yield for the same market

The script will write progress updates to the terminal and save results in batches of 10 stocks.

### Change the margin of safety

Edit `MARGIN_OF_SAFETY` in `config.py`. It is the fraction taken off each estimated value to get the buy price, so `0.30` means 30% below. It applies to every model except Peter Lynch, which is a ratio check with no estimated value.

In code, read it as `config.MARGIN_OF_SAFETY` rather than with `from config import ...`, so that tests can change it.

### Discounted cash flow model

The model grows the latest free cash flow (FCF) by 10% a year for ten years, adds an end value for the years after that (the Gordon growth formula, with 2.5% long-run growth), and discounts both at 15% a year, the return asked for. It then adds cash and subtracts total debt. A stock passes if its market cap is below that equity value less the margin of safety. Today's price plays no part in the value.

The three rates are `DCF_GROWTH_RATE`, `DCF_DISCOUNT_RATE` and `DCF_TERMINAL_GROWTH_RATE` in `config.py`. If a company reports in a different currency from the one its shares trade in, FCF, cash and debt are converted at Yahoo's current exchange rate. That conversion is not reliable yet, because Yahoo's figures for those companies are not always in the currency it names (see [docs/TODO.md](docs/TODO.md)). Companies that report in the currency they trade in are not affected.

The model does not apply, and scores `0`, if:

- the sector is Financial Services or missing
- FCF is zero, negative or missing
- market cap, cash or total debt is missing
- either currency is missing, or the currencies differ and no exchange rate is available

## Output

Each run writes a CSV file named like:

```text
nz_stocks_2026-06-20.csv
```

The file contains:

- Ticker
- Company name
- Combined value score

Three of the models rely on the P/E ratio: Peter Lynch, InvestingPH and Investing with Tom. A stock scores `0` on all three if its trailing earnings per share or its P/E is missing, zero or negative. The CSV does not show whether a `0` means "too expensive" or "no usable earnings".

A stock with no dividend yield counts as yielding 0% in the Peter Lynch model, so it can still pass on growth alone. If the growth estimate isn't a usable number, the stock fails that model.

The Peter Lynch model used to multiply Yahoo's dividend yield by 100, and no longer does. Dividend payers therefore score lower on that model than in result files made before this change, so don't compare scores across it.

The discounted cash flow model was also replaced. It used to take its end value from today's price, ignored debt, ran on banks and mixed currencies. Scores from before and after that change are not comparable.

## Branching and contributing

- `main` is the default, stable branch. Please don't open feature or fix pull requests against it.
- `dev` is the base branch for all work, and is merged into `main` when it's ready.

To contribute a change:

1. Create a branch from `dev`, for example `feat/<short-name>` or `fix/<short-name>`
2. Open a pull request with `dev` as the base branch. GitHub selects `main` by default, so you'll need to change it
3. Link the issue it addresses, if there is one

## Notes

- The valuation rules are simplified scoring checks for my own personal use and entertainment, these are not professional
indicators and should not be interpreted as financial advice
- Some `yfinance` fields may be missing for certain tickers, so a stock may return a score of `0` if required data is unavailable.
- The dividend discount model scores `0` when it does not apply: no dividends, one of the last five complete calendar years without one, or a failed dividend fetch. Most failed fetches print a message, but some look the same as a stock with no dividends, and the CSV does not show the difference.
- The project is currently focused on NZX symbols, which are appended with `.NZ` in `master.py`. However, it can be 
targeted towards the US market with some minor adjustments
- The codebase is not perfect and is still in progress as of June 2026

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for the full text.
