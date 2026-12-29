"""Shared fixtures. No test may reach Yahoo Finance or any other network.

All stock data here is made up for the tests; none of it is recorded market data.
"""
import datetime
import socket
from types import SimpleNamespace

import pytest
import yfinance as yf
from curl_cffi import requests as curl_requests


class FakeTicker:
    """Stands in for yf.Ticker with just the attributes the models read."""

    def __init__(self, symbol, info=None, dividends=None, free_cash_flow=None,
                 growth=None, listed=True):
        self.ticker = symbol
        self.info = info or {}
        self.dividends = dividends or {}
        self._free_cash_flow = free_cash_flow
        self._growth = growth
        self._listed = listed

    def get_cashflow(self, as_dict=False, pretty=False):
        if self._free_cash_flow is None:
            return {}
        return {"2025-06-30": {"Free Cash Flow": self._free_cash_flow}}

    def get_growth_estimates(self, as_dict=False):
        if self._growth is None:
            return {}
        return {"stockTrend": {"+1y": self._growth}}

    def history(self, period=None):
        return SimpleNamespace(empty=not self._listed)


@pytest.fixture(autouse=True)
def freeze_today(monkeypatch):
    """Freeze datetime.date.today() so results don't change with the calendar.

    Every test starts on 2025-06-15. Call freeze_today(date) to move it.
    """
    def freeze(today):
        class FrozenDate(datetime.date):
            @classmethod
            def today(cls):
                return today

        monkeypatch.setattr(datetime, "date", FrozenDate)

    freeze(datetime.date(2025, 6, 15))
    return freeze


def _blocked(*args, **kwargs):
    pytest.fail("a test tried to use the network")


@pytest.fixture(autouse=True)
def fake_market(monkeypatch):
    """Replace yfinance with a dict of FakeTickers and block real requests.

    Tests add stocks with fake_market(symbol, ...). Asking for any other symbol
    fails the test.
    """
    stocks = {}

    def ticker(symbol, *args, **kwargs):
        if symbol not in stocks:
            pytest.fail(f"no fake data for {symbol}")
        return stocks[symbol]

    def add(symbol, **data):
        stocks[symbol] = FakeTicker(symbol, **data)
        return stocks[symbol]

    monkeypatch.setattr(yf, "Ticker", ticker)
    monkeypatch.setattr(yf, "Tickers", _blocked)
    # yfinance sends its requests through curl_cffi, which bypasses Python
    # sockets, so both have to be blocked.
    monkeypatch.setattr(curl_requests.Session, "request", _blocked)
    monkeypatch.setattr(socket.socket, "connect", _blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", _blocked)
    return add
