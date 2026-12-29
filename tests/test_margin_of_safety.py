import tokenize
from pathlib import Path

import pytest

import benjamin_graham as bg
import config
import discounted_cashflow as dc
import dividend_discount as dd
import investing_PH as ip
import investing_w_tom as iwt


def test_default_is_30_percent():
    assert config.MARGIN_OF_SAFETY == 0.30


# With a 50% margin every buy price is half the value. The values below are the
# ones worked out in each model's own test file.
@pytest.fixture
def half_margin(monkeypatch):
    monkeypatch.setattr(config, "MARGIN_OF_SAFETY", 0.50)


def test_graham_follows_the_setting(half_margin):
    # value 17.00, buy price 8.50
    assert bg.run("X", 4.4, 8.49, 2, 0) == 1
    assert bg.run("X", 4.4, 8.51, 2, 0) == 0


def test_dcf_follows_the_setting(half_margin, fake_market):
    # equity value 1165.24, buy price 582.62
    info = {"sector": "Industrials", "totalCash": 50, "totalDebt": 200,
            "currency": "NZD", "financialCurrency": "NZD"}
    fake_market("BELOW", info=dict(info, marketCap=582), free_cash_flow=100)
    fake_market("ABOVE", info=dict(info, marketCap=583), free_cash_flow=100)
    assert dc.run("BELOW") == 1
    assert dc.run("ABOVE") == 0


def test_dividend_model_follows_the_setting(half_margin):
    # value 42.00, buy price 21.00
    assert dd.calc_value(0.05, 0.10, 2.0) == pytest.approx(21.00)


def test_investing_ph_follows_the_setting(half_margin):
    # value 20.00, buy price 10.00
    assert ip.run("X", 2, 0.15, 9.99, 10) == 1
    assert ip.run("X", 2, 0.15, 10.01, 10) == 0


def test_investing_with_tom_follows_the_setting(half_margin):
    # value 20.00, buy price 10.00
    assert iwt.calc_intrinsic_val(2, 1 / 0.85 - 1, 10) == pytest.approx(10.00)


def test_no_hard_coded_margin_remains():
    root = Path(__file__).resolve().parent.parent
    found = []
    for path in [*root.glob("*.py"), *root.glob("tests/*.py")]:
        with tokenize.open(path) as source:
            for token in tokenize.generate_tokens(source.readline):
                if token.type == tokenize.NUMBER and token.string.lstrip("0").rstrip("0") == ".7":
                    found.append(f"{path.name}:{token.start[0]}")
    assert found == []
