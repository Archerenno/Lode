import importlib
import runpy
from pathlib import Path

import pytest
import yfinance as yf

MASTER_PATH = str(Path(__file__).resolve().parent.parent / "master.py")

# Made-up stock that passes all six screens at a price of 5:
# DCF: buy price 13.1524 * 100 * 0.70 = 920.67 > market cap 500.
# Graham: at least 17.6 * 0.70 = 12.32 > 5. Lynch: (15 + 0) / 10 = 1.5.
# Dividend: buy price 7 > 5. InvestingPH: buy price 14 > 5.
# Investing with Tom: 20 * (1.15 * 0.85)^9 * 0.70 = 11.4 > 5.
CHEAP = dict(
    info={"shortName": "Cheap Co", "currentPrice": 5, "trailingEps": 2,
          "trailingPE": 10, "beta": 0,
          "marketCap": 500, "totalCash": 0, "totalDebt": 0,
          "sector": "Industrials", "currency": "NZD", "financialCurrency": "NZD",
          "dividendYield": 0.0},
    dividends={f"{year}-06-01": 1.0 for year in range(2020, 2025)},
    free_cash_flow=100,
    growth=0.15,
)

# The same business at a price far above every buy price, with 5% growth.
DEAR = dict(CHEAP, growth=0.05,
            info=dict(CHEAP["info"], shortName="Dear Co", currentPrice=1000,
                      marketCap=5000))


# Imported inside a fixture, not at the top of the file, so that the network is
# already blocked if importing master.py ever starts an analysis again.
@pytest.fixture
def master(fake_market):
    return importlib.import_module("master")


@pytest.mark.parametrize("data, name, score", [(CHEAP, "Cheap Co", 6),
                                               (DEAR, "Dear Co", 0)])
def test_single_stock_analysis(master, fake_market, data, name, score):
    stock = fake_market("X.NZ", **data)
    assert master.run_analysis_one_stock(stock, 0.10, 4.4) == ["X.NZ", name, score]


def test_unlisted_stock_is_reported_as_not_found(master, fake_market):
    stock = fake_market("GONE.NZ", listed=False)
    assert master.run_analysis_one_stock(stock, 0.10, 4.4) == ["GONE.NZ", "Not Found", 0]


def test_importing_does_nothing(monkeypatch, capsys):
    def used(*args, **kwargs):
        raise AssertionError("yfinance was used on import")

    monkeypatch.setattr(yf, "Ticker", used)
    monkeypatch.setattr(yf, "Tickers", used)
    monkeypatch.setattr("builtins.input", used)
    runpy.run_path(MASTER_PATH, run_name="master")
    assert capsys.readouterr().out == ""


def test_running_as_a_script_analyses_the_sample_stock(fake_market, capsys):
    fake_market("FCG.NZ", **CHEAP)
    runpy.run_path(MASTER_PATH, run_name="__main__")
    assert "Value Score for FCG.NZ:" in capsys.readouterr().out
