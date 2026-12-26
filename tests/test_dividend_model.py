import pytest

import config
import dividend_discount as dd


def test_average_growth():
    # Each year is 10% above the last, so the average growth is 0.10.
    assert dd.dividend_average_growth([100, 110, 121, 133.1, 146.41]) == pytest.approx(0.10)


def test_calc_value():
    # next dividend = 2.00 * 1.05 = 2.10
    # value         = 2.10 / (0.10 - 0.05) = 42.00
    # buy price     = 42.00 * 0.70         = 29.40
    assert dd.calc_value(0.05, 0.10, 2.0) == pytest.approx(29.40)


# Flat dividends of 1.00 (growth 0) and beta 0 (cost of equity = the 10%
# treasury yield): value = 1.00 / 0.10 = 10.00, buy price = 7.00.
def screen(fake_market, price):
    fake_market("X", info={"beta": 0},
                dividends={f"{year}-06-01": 1.0 for year in range(2020, 2025)})
    return dd.run("X", 0.10, price)


def test_passes_below_the_buy_price(fake_market):
    assert screen(fake_market, 6.99) == 1


def test_fails_above_the_buy_price(fake_market):
    assert screen(fake_market, 7.01) == 0


def test_price_equal_to_the_buy_price_fails():
    assert dd.result(7.0, 7.0, "X") == 0


def test_missing_price_fails(fake_market):
    assert screen(fake_market, None) == 0


# CAPM: rf + beta * (8% - rf)
# beta 1.0: 4.8% + 1.0 * 3.2% = 8.00%
# beta 1.2: 4.8% + 1.2 * 3.2% = 8.64%
# No beta from Yahoo counts as 1.0.
@pytest.mark.parametrize("info, expected", [({"beta": 1.0}, 0.0800),
                                            ({"beta": 1.2}, 0.0864),
                                            ({}, 0.0800)])
def test_cost_of_equity(fake_market, info, expected):
    fake_market("X", info=info)
    _, cost_of_equity, _ = dd.get_stock_data("X", 0.048)
    assert cost_of_equity == pytest.approx(expected)


def test_cost_of_equity_follows_the_market_return_setting(fake_market, monkeypatch):
    # 4.8% + 1.2 * (10% - 4.8%) = 11.04%
    monkeypatch.setattr(config, "EXPECTED_MARKET_RETURN", 0.10)
    fake_market("X", info={"beta": 1.2})
    assert dd.get_stock_data("X", 0.048)[1] == pytest.approx(0.1104)


# Flat dividends of 1.00, rf 4.8%:
# beta 1.0: 1.00 / 0.0800 * 0.70 = 8.75
# beta 1.2: 1.00 / 0.0864 * 0.70 = 8.10
@pytest.mark.parametrize("beta, price, passes", [(1.0, 8.74, 1), (1.0, 8.76, 0),
                                                 (1.2, 8.10, 1), (1.2, 8.11, 0)])
def test_screen_discounts_at_the_cost_of_equity(fake_market, beta, price, passes):
    fake_market("X", info={"beta": beta},
                dividends={f"{year}-06-01": 1.0 for year in range(2020, 2025)})
    assert dd.run("X", 0.048, price) == passes


# Cost of equity is 8% (rf 4.8%, beta 1). Growth at or above it, including a
# rate that only differs by rounding, gives no value.
@pytest.mark.parametrize("growth", [0.08, 0.08 - 1e-15, 0.08 + 1e-15, 0.10])
def test_no_value_when_growth_reaches_cost_of_equity(growth):
    assert dd.calc_value(growth, 0.08, 1.0) is None


def test_value_when_growth_is_just_below_cost_of_equity():
    # 1.00 * 1.079 / (0.080 - 0.079) * 0.70 = 755.30
    assert dd.calc_value(0.079, 0.08, 1.0) == pytest.approx(755.30)


@pytest.mark.parametrize("growth", [0.08, 0.10])
def test_screen_fails_when_growth_reaches_cost_of_equity(fake_market, growth):
    fake_market("X", info={"beta": 1},
                dividends={f"{2020 + n}-06-01": (1 + growth) ** n for n in range(5)})
    assert dd.run("X", 0.048, 0.01) == 0
