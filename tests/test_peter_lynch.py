import pytest

import peter_lynch as pl


# score = (growth % + dividend yield %) / P/E, and 1.5 or more passes.
# The yield is 0 here, so with P/E 10 the pass mark is 15% growth.
@pytest.mark.parametrize("growth, expected", [
    (0.14, 0),  # 14 / 10 = 1.4
    (0.15, 1),  # 15 / 10 = 1.5
    (0.25, 1),  # 25 / 10 = 2.5
])
def test_screen(fake_market, growth, expected):
    fake_market("X", info={"dividendYield": 0.0})
    assert pl.run("X", growth, 10, 2) == expected


def test_dividend_yield_counts_towards_the_score():
    # (10 + 5) / 10 = 1.5 passes; growth alone (1.0) would not.
    assert pl.peter_lynch_val(10, 5, 10) == 1


# 14% growth and P/E 10 score 1.4 alone, so the yield decides the result.
# Yahoo's dividendYield is a percentage: 1.0 means 1%, giving 1.5.
@pytest.mark.parametrize("dividend_yield, expected", [
    (1.0, 1),   # 15 / 10 = 1.5
    (0.99, 0),  # 14.99 / 10 is just short
])
def test_dividend_yield_is_read_as_a_percentage(fake_market, dividend_yield,
                                                expected):
    fake_market("X", info={"dividendYield": dividend_yield})
    assert pl.run("X", 0.14, 10, 2) == expected


@pytest.mark.parametrize("info", [
    {},
    {"dividendYield": None},
    {"dividendYield": float("nan")},
])
def test_missing_dividend_yield_counts_as_zero(fake_market, info):
    fake_market("X", info=info)
    assert pl.run("X", 0.15, 10, 2) == 1  # 15 / 10 = 1.5 on growth alone
    assert pl.run("X", 0.14, 10, 2) == 0
