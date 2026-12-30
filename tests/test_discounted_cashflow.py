import pytest

import discounted_cashflow as dc


def test_growth_at_the_discount_rate():
    # FCF 100, price/FCF 10, 15% growth discounted at 15%: each of the 10 years
    # is worth 100 today (1000 in total). The terminal value
    # 100 * 1.15^10 * 10 is worth 1000 today. Intrinsic value = 2000.
    assert dc.growth_15percent(100, 10) == pytest.approx(2000)


def test_growth_below_the_discount_rate():
    # 10% growth discounted at 15%: year n is worth 100 * r^n, r = 1.1/1.15 = 22/23.
    # Years 1-10 sum to 100 * r * (1 - r^10) / (1 - r) = 2200 * (1 - r^10).
    # Terminal value is worth 1000 * r^10. With r^10 = 0.6411335 the total is
    # 2200 - 1200 * 0.6411335 = 1430.6398.
    assert dc.growth_10percent(100, 10) == pytest.approx(1430.6398, abs=1e-3)


def test_value_range_adds_cash_then_takes_the_margin_off():
    # (1000 + 200) * 0.70 = 840 and (2000 + 200) * 0.70 = 1540
    assert dc.value_range(1000, 2000, 200) == (pytest.approx(840), pytest.approx(1540))


# FCF 100 and market cap 1000 give price/FCF 10, so the upper (15% growth)
# intrinsic value is 2000. With cash C the upper buy price is (2000 + C) * 0.70.
def screen(fake_market, market_cap=1000, cash=0, fcf=100):
    fake_market("X", info={"marketCap": market_cap, "totalCash": cash},
                free_cash_flow=fcf)
    return dc.run("X")


def test_passes_when_market_cap_is_below_the_value_range(fake_market):
    assert screen(fake_market) == 1


def test_fails_when_market_cap_is_above_the_value_range(fake_market):
    # FCF 100, market cap 5000: price/FCF 50, upper value 1000 + 5000 = 6000,
    # buy price 4200 < 5000.
    assert screen(fake_market, market_cap=5000) == 0


def test_market_cap_equal_to_the_upper_buy_price_fails():
    assert dc.result(840, 1540, 1540, "X") == 0
    assert dc.result(840, 1540, 840, "X") == 1


@pytest.mark.parametrize("missing", ["market_cap", "cash", "fcf"])
def test_missing_data_fails(fake_market, missing):
    assert screen(fake_market, **{missing: None}) == 0


# At 15% growth each projected year is worth 100 today and the terminal value
# 1000, so five years give 500 + 1000.
def test_growth_at_the_discount_rate_follows_the_horizon(monkeypatch):
    monkeypatch.setattr(dc, "YEARS", 5)
    assert dc.growth_15percent(100, 10) == pytest.approx(1500)


# As the 10% case above with five years: r^5 = (22/23)^5 = 0.8007081, so the
# total is 2200 - 1200 * 0.8007081 = 1239.1503.
def test_growth_below_the_discount_rate_follows_the_horizon(monkeypatch):
    monkeypatch.setattr(dc, "YEARS", 5)
    assert dc.growth_10percent(100, 10) == pytest.approx(1239.1503, abs=1e-3)
