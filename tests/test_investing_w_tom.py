import pytest

import investing_w_tom as iwt

# Growth of 1/0.85 - 1 exactly offsets each year's 0.85 discount, so:
#   intrinsic value = EPS * P/E = 2 * 10 = 20.00
#   buy price       = 20.00 * 0.70       = 14.00
GROWTH = 1 / 0.85 - 1


def test_buy_price():
    assert iwt.calc_intrinsic_val(2, GROWTH, 10) == pytest.approx(14.00)


def test_passes_below_the_buy_price_and_fails_above():
    assert iwt.run("X", 13.99, 2, GROWTH, 10) == 1
    assert iwt.run("X", 14.01, 2, GROWTH, 10) == 0
