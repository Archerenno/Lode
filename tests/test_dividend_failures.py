"""Dividend screen with missing, partly zero or unfetchable dividends (issue #2)."""
import importlib

import pandas as pd
import pytest
from curl_cffi import requests as curl_requests
from yfinance.exceptions import YFRateLimitError

import dividend_discount as dd

YEARS = range(2020, 2025)


def paid(amounts):
    return {f"{year}-06-01": amount for year, amount in zip(YEARS, amounts)}


def failing_fetch(stock, error):
    """Make reading stock.dividends raise, as a failed yfinance fetch does."""

    class Failing(type(stock)):
        @property
        def dividends(self):
            raise error

        @dividends.setter
        def dividends(self, value):
            pass

    stock.__class__ = Failing


# What yfinance 1.9.0 can raise from .dividends, plus the TypeError in issue #2.
FETCH_ERRORS = [
    curl_requests.exceptions.ConnectionError("down"),
    curl_requests.exceptions.Timeout("slow"),
    YFRateLimitError(),
    TypeError("bad data"),
]


@pytest.mark.parametrize("error", FETCH_ERRORS, ids=lambda e: type(e).__name__)
def test_fetch_that_raises_is_not_applicable(fake_market, capsys, error):
    failing_fetch(fake_market("X"), error)
    assert dd.run("X", 0.10, 5) == 0
    assert f"Dividend fetch failed for X: {error}" in capsys.readouterr().out


def test_fetch_that_returns_nothing_is_not_applicable(fake_market, capsys):
    stock = fake_market("X")
    stock.dividends = None
    stock.info = None  # any further read of this stock would crash
    assert dd.run("X", 0.10, 5) == 0
    assert "Dividend fetch failed for X" in capsys.readouterr().out


@pytest.mark.parametrize("dividends", [{}, pd.Series(dtype=float), paid([0] * 5)],
                         ids=["no-entries", "empty-series", "all-zero"])
def test_no_dividends_is_not_applicable(fake_market, dividends):
    fake_market("X", info={"beta": 0}).dividends = dividends
    assert dd.run("X", 0.10, 5) == 0


@pytest.mark.parametrize("zero_year", YEARS)
@pytest.mark.parametrize("listed", [True, False], ids=["zero", "missing"])
def test_a_year_without_dividends_is_not_applicable(fake_market, zero_year, listed):
    dividends = paid([1.0] * 5)
    if listed:
        dividends[f"{zero_year}-06-01"] = 0.0
    else:
        del dividends[f"{zero_year}-06-01"]
    fake_market("X", info={"beta": 0}, dividends=dividends)
    assert dd.run("X", 0.10, 5) == 0


# A zero last year also values at 0 through run(), so only the growth figure
# itself shows that the year was rejected.
def test_zero_in_the_last_year_has_no_growth_figure():
    assert dd.dividend_average_growth([1, 1, 1, 1, 0]) is None


# The stock passes the other five screens (see test_master.CHEAP), so a failed
# or empty dividend history costs it exactly the dividend point.
@pytest.mark.parametrize("case", ["raises", "none", "no-dividends", "zero-year"])
def test_analysis_still_scores_the_other_screens(fake_market, case):
    master = importlib.import_module("master")
    stock = fake_market(
        "X.NZ",
        info={"shortName": "Cheap Co", "currentPrice": 5, "trailingEps": 2,
              "trailingPE": 10, "beta": 0, "dividendYield": 0.0,
              "marketCap": 500, "totalCash": 0, "totalDebt": 0,
              "sector": "Industrials", "currency": "NZD", "financialCurrency": "NZD"},
        dividends=paid([1.0, 1.0, 0.0, 1.0, 1.0]),
        free_cash_flow=100,
        growth=0.15,
    )
    if case == "raises":
        failing_fetch(stock, YFRateLimitError())
    elif case == "none":
        stock.dividends = None
    elif case == "no-dividends":
        stock.dividends = {}

    assert master.run_analysis_one_stock(stock, 0.10, 4.4) == ["X.NZ", "Cheap Co", 5]
