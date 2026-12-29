"""No usable earnings or P/E fails every P/E-based model without crashing."""
import importlib

import pytest

import investing_PH as ip
import investing_w_tom as iwt
import peter_lynch as pl

NAN = float("nan")
INF = float("inf")
UNUSABLE = [None, 0, 0.0, -10, "Infinity", INF, NAN]

# Each model with inputs that pass when EPS is 2 and P/E is 10.
MODELS = {
    "lynch": lambda eps, pe: pl.run("X", 0.30, pe, eps),
    "investing_ph": lambda eps, pe: ip.run("X", eps, 0.15, 1, pe),
    "investing_w_tom": lambda eps, pe: iwt.run("X", 1, eps, 0.15, pe),
}


@pytest.fixture(params=MODELS)
def model(request, fake_market):
    fake_market("X", info={"dividendYield": 2.0})
    return MODELS[request.param]


def test_usable_inputs_pass(model):
    assert model(2, 10) == 1


@pytest.mark.parametrize("bad", UNUSABLE)
def test_unusable_pe_fails(model, bad):
    assert model(2, bad) == 0


@pytest.mark.parametrize("bad", UNUSABLE)
def test_unusable_eps_fails(model, bad):
    assert model(bad, 10) == 0


# Two negatives multiply to a positive value, which must not pass.
def test_negative_eps_and_pe_fail(model):
    assert model(-2, -10) == 0


# A stock that passes DCF and the dividend screen, so a score of 2 or 3 means
# those still ran and the three P/E-based models (and Graham) did not pass.
STOCK = dict(
    dividends={f"{year}-06-01": 1.0 for year in range(2020, 2025)},
    free_cash_flow=100,
    growth=0.15,
)
INFO = {"shortName": "Loss Co", "currentPrice": 5, "trailingEps": 2,
        "trailingPE": 10, "beta": 0,
        "marketCap": 500, "totalCash": 0, "totalDebt": 0,
        "sector": "Industrials", "currency": "NZD", "financialCurrency": "NZD"}


@pytest.mark.parametrize("changes, score", [
    ({}, 6),
    # P/E alone is unusable: DCF, Graham and dividend still pass.
    ({"trailingPE": None}, 3),
    ({"trailingPE": 0}, 3),
    ({"trailingPE": "Infinity"}, 3),
    ({"trailingPE": -10}, 3),
    # Graham also needs earnings, leaving DCF and dividend.
    ({"trailingEps": None}, 2),
    ({"trailingEps": 0}, 2),
    ({"trailingEps": -2, "trailingPE": None}, 2),
    ({"trailingEps": -2, "trailingPE": -10}, 2),
])
def test_full_analysis_with_unusable_earnings(fake_market, changes, score):
    master = importlib.import_module("master")
    stock = fake_market("X.NZ", info=dict(INFO, **changes), **STOCK)
    assert master.run_analysis_one_stock(stock, 0.10, 4.4) == [
        "X.NZ", "Loss Co", score]
