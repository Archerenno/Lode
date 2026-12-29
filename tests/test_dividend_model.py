import pytest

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

