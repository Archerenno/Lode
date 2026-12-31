import pytest

import benjamin_graham as bg

# Zero growth and a 4.4% AAA yield, so the formula reduces to
#   value     = 2 * (8.5 + 2*0) * 4.4 / 4.4 = 17.00
#   buy price = 17.00 * (1 - 0.30)          = 11.90


def run(price):
    return bg.run("X", AAA_bond_yield=0.044, curr_price=price, ttm_eps=2,
                  expected_1y_growth=0)


def test_passes_just_below_the_buy_price():
    assert run(11.89) == 1


def test_fails_just_above_the_buy_price():
    assert run(11.91) == 0


def test_value_scales_down_with_a_higher_bond_yield():
    # Doubling the yield to 8.8% halves the value to 8.50, buy price 5.95.
    assert bg.run("X", 0.088, 5.94, 2, 0) == 1
    assert bg.run("X", 0.088, 5.96, 2, 0) == 0


def test_missing_data_fails():
    assert bg.run("X", 0.044, None, 2, 0) == 0
    assert bg.run("X", 0.044, 1.0, None, 0) == 0


# EPS 2.00, growth 8%, AAA yield 5.9%:
#   value     = 2 * (8.5 + 2*8) * 4.4 / 5.9 = 36.54
#   buy price = 36.54 * (1 - 0.30)          = 25.58
@pytest.mark.parametrize("price, expected", [(25.57, 1), (25.59, 0)])
def test_growth_and_yield_are_converted_to_percentages(price, expected):
    assert bg.run("X", 0.059, price, 2.00, 0.08) == expected


@pytest.mark.parametrize("eps", [-2.0, 0])
def test_non_positive_eps_fails_even_with_steep_negative_growth(eps):
    # At -10% growth the multiplier 8.5 + 2g is negative, as is a loss.
    assert bg.run("X", 0.059, 5.0, eps, -0.10) == 0


def test_positive_eps_with_steep_negative_growth_fails():
    assert bg.run("X", 0.059, 0.01, 2.0, -0.05) == 0
