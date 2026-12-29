import importlib
import runpy
from pathlib import Path
from types import SimpleNamespace

import pytest
import yfinance as yf

MASTER_PATH = str(Path(__file__).resolve().parent.parent / "master.py")

# Made-up stock that passes all six screens at a price of 5:
# DCF: price/FCF 10, upper buy price 2000 * 0.70 = 1400 > market cap 1000.
# Graham: 2 * (8.5 + 2*15) * 4.4 / 4.4 * 0.70 = 53.9 > 5. Lynch: (15 + 0) / 10 = 1.5.
# Dividend: buy price 7 > 5. InvestingPH: buy price 14 > 5.
# Investing with Tom: 20 * (1.15 * 0.85)^9 * 0.70 = 11.4 > 5.
CHEAP = dict(
    info={"shortName": "Cheap Co", "currentPrice": 5, "trailingEps": 2,
          "trailingPE": 10, "marketCap": 1000, "totalCash": 0, "beta": 0,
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
    assert master.run_analysis_one_stock(stock, 0.10, 0.044) == ["X.NZ", name, score]


def test_unlisted_stock_is_reported_as_not_found(master, fake_market):
    stock = fake_market("GONE.NZ", listed=False)
    assert master.run_analysis_one_stock(stock, 0.10, 0.044) == ["GONE.NZ", "Not Found", 0]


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


# A stock only the Graham screen can pass (no cash flow, dividends or P/E), so
# the score shows which side of the Graham buy price it is on. With EPS 2, growth
# 8% and an AAA yield of 5.9% the buy price is 25.58.
def graham_only(price):
    return dict(info={"shortName": "G Co", "currentPrice": price,
                      "trailingEps": 2.00}, growth=0.08)


BOTH_SIDES = pytest.mark.parametrize("price, score", [(25.57, 1), (25.59, 0)])


@BOTH_SIDES
def test_single_stock_graham_buy_price(master, fake_market, price, score):
    stock = fake_market("X.NZ", **graham_only(price))
    assert master.run_analysis_one_stock(stock, 0.0478, 0.059)[2] == score


@BOTH_SIDES
def test_full_market_graham_buy_price(master, fake_market, monkeypatch, price, score):
    stock = fake_market("X.NZ", **graham_only(price))
    typed = iter(["4.78", "5.9"])  # percentages, as the prompts ask
    written = []
    monkeypatch.setattr("builtins.input", lambda prompt: next(typed))
    monkeypatch.setattr(master, "NZX_TICKERS", ["X"])
    monkeypatch.setattr(yf, "Tickers",
                        lambda symbols: SimpleNamespace(tickers={"X.NZ": stock}))
    monkeypatch.setattr(master, "print_to_csv", written.extend)

    master.evaluate_market()

    assert written[1] == ["X.NZ", "G Co", score]


@BOTH_SIDES
def test_sample_script_graham_buy_price(fake_market, capsys, price, score):
    fake_market("FCG.NZ", **graham_only(price))
    runpy.run_path(MASTER_PATH, run_name="__main__")
    assert f"Value Score for FCG.NZ: {score}" in capsys.readouterr().out
