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
- Saves a snapshot of each full scan's inputs and results in `snapshots/`

## Files

- `master.py` - main orchestration script
- `snapshot.py` - writes the snapshot of each scan
- `config.py` - shared settings, including the margin of safety (`MARGIN_OF_SAFETY`)
- `tests/` - offline test suite, run with `python -m pytest`
- `benjamin_graham.py` - Benjamin Graham style valuation check
- `discounted_cashflow.py` - free cash flow based valuation
- `dividend_discount.py` - dividend discount model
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

## Snapshots

Each full scan also writes `snapshots/scan_<date>_<time>.jsonl`, in the project folder, so that picks can be checked later or re-scored after a model changes. An earlier snapshot is never overwritten. The single-stock sample run doesn't write one.

**Back these files up yourself.** Git ignores the folder because this repo is public and the data is Yahoo's, so the only copy is on your machine, and some of it (analyst growth estimates in particular) may not be available again. Don't commit or share them.

Each line is one JSON object:

- The first line (`"type": "scan"`) has the start time, git commit, whether tracked files had uncommitted changes (`git_dirty`), `yfinance` version, margin of safety and the two bond yields as you typed them.
- Each later line (`"type": "stock"`) has the ticker, market, time fetched, price, currency, the inputs the models use, each model's result and the total score. It is written as soon as the stock is finished, so a scan that stops partway keeps those stocks.

`null` means missing. For a model's result it means the model was not run. `growth_is_default` is `true` when the growth estimate could not be read and the 8% default was used. If Yahoo returned an empty estimate, the default is not used: `growth_estimate` is `null` and `growth_is_default` is `false`. A ticker Yahoo doesn't know has `"found": false` and no values.

Inputs are saved as Yahoo gave them, before a model replaces a missing beta with 1 or a missing dividend yield with 0. Infinite values are saved as the text `"Infinity"` or `"-Infinity"`. The field names are the project's own rather than Yahoo's, so the format can stay the same if the data source changes. `schema_version` on the first line is there to be raised if the format does change.

Uncommenting `evaluate_market()` counts as an uncommitted change, so `git_dirty` is `true` for a scan started that way. To scan without editing `master.py`, run `python -c "import master; master.evaluate_market()"` from the project folder.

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
- The dividend discount model scores `0` when it does not apply: no dividends, a year from 2020 to 2024 without one, or a failed dividend fetch. Most failed fetches print a message, but some look the same as a stock with no dividends, and the CSV does not show the difference.
- The project is currently focused on NZX symbols, which are appended with `.NZ` in `master.py`. However, it can be 
targeted towards the US market with some minor adjustments
- The codebase is not perfect and is still in progress as of June 2026

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for the full text.
