import pytest

import config
import discounted_cashflow as dc

NAN = float("nan")


def screen(fake_market, fcf=100, **changes):
    """Run the model on a made-up stock. A change of None means "missing"."""
    info = {"sector": "Industrials", "marketCap": 500, "totalCash": 50,
            "totalDebt": 200, "currency": "NZD", "financialCurrency": "NZD"}
    info.update(changes)
    fake_market("X", info=info, free_cash_flow=fcf)
    return dc.run("X")


# 10% growth discounted at 15% over ten years, plus the end value, is worth
# 13.1524 times the latest free cash flow today.
def test_equity_value():
    assert dc.equity_value(100, 50, 200) == pytest.approx(1165.24, abs=0.01)


# Buy price 1165.24 * 0.70 = 815.67.
@pytest.mark.parametrize("market_cap, score", [(815, 1), (816, 0)])
def test_buy_price(fake_market, market_cap, score):
    assert screen(fake_market, marketCap=market_cap) == score


def test_market_cap_equal_to_the_buy_price_fails(fake_market):
    buy_price = dc.equity_value(100, 50, 200) * (1 - config.MARGIN_OF_SAFETY)
    assert screen(fake_market, marketCap=buy_price) == 0


@pytest.mark.parametrize("market_cap", [0.01, 1, 1000])
def test_debt_above_the_value_fails_at_any_price(fake_market, market_cap):
    assert dc.equity_value(100, 0, 1500) == pytest.approx(-184.76, abs=0.01)
    assert screen(fake_market, totalCash=0, totalDebt=1500,
                  marketCap=market_cap) == 0


def test_doubling_the_market_cap_leaves_the_value_unchanged(fake_market,
                                                            monkeypatch):
    values = []
    real = dc.equity_value

    def record(*args):
        values.append(real(*args))
        return values[-1]

    monkeypatch.setattr(dc, "equity_value", record)
    screen(fake_market, marketCap=400)
    screen(fake_market, marketCap=800)
    assert values == [pytest.approx(1165.24, abs=0.01)] * 2


@pytest.mark.parametrize("setting, value, expected", [
    # No growth for ten years: 100 * 5.018769 = 501.88, end value
    # 100 * 1.025 / 0.125 / 1.15^10 = 202.69, less 150 net debt.
    ("DCF_GROWTH_RATE", 0.0, 554.56),
    # Discounting at 20% lowers every part.
    ("DCF_DISCOUNT_RATE", 0.20, 734.56),
    # Nothing grows after year 10.
    ("DCF_TERMINAL_GROWTH_RATE", 0.0, 1066.93),
])
def test_value_follows_the_settings(monkeypatch, setting, value, expected):
    monkeypatch.setattr(config, setting, value)
    assert dc.equity_value(100, 50, 200) == pytest.approx(expected, abs=0.01)


def test_default_settings():
    assert (config.DCF_GROWTH_RATE, config.DCF_DISCOUNT_RATE,
            config.DCF_TERMINAL_GROWTH_RATE) == (0.10, 0.15, 0.025)


# With growth equal to the discount rate each projected year is worth 100, so
# five years give 500 and the end value 100 * 1.025 / 0.125 = 820.
def test_value_follows_the_horizon(monkeypatch):
    monkeypatch.setattr(dc, "YEARS", 5)
    monkeypatch.setattr(config, "DCF_GROWTH_RATE", 0.15)
    assert dc.equity_value(100, 0, 0) == pytest.approx(1320)


# FCF, cash and debt in AUD at 1.10 are FCF 110, cash 55, debt 220 in NZD:
# equity value 1281.76, buy price 897.23.
@pytest.mark.parametrize("market_cap, score", [(897, 1), (898, 0)])
def test_reporting_currency_is_converted(fake_market, market_cap, score):
    fake_market("AUDNZD=X", info={"regularMarketPrice": 1.10})
    assert screen(fake_market, financialCurrency="AUD",
                  marketCap=market_cap) == score
    assert screen(fake_market, fcf=110, totalCash=55, totalDebt=220,
                  marketCap=market_cap) == score


@pytest.mark.parametrize("rate", [None, 0, -1.1, NAN, "Infinity"])
def test_no_usable_exchange_rate_fails(fake_market, rate):
    fake_market("AUDNZD=X", info={"regularMarketPrice": rate})
    assert screen(fake_market, financialCurrency="AUD") == 0


def test_failed_exchange_rate_fetch_fails_and_says_so(fake_market, capsys):
    class Failing:
        @property
        def info(self):
            raise ConnectionError("no connection")

    pair = fake_market("AUDNZD=X")
    pair.__class__ = Failing
    assert screen(fake_market, financialCurrency="AUD") == 0
    assert "AUDNZD=X" in capsys.readouterr().out


@pytest.mark.parametrize("currency", ["currency", "financialCurrency"])
def test_unknown_currency_fails(fake_market, currency):
    assert screen(fake_market, **{currency: None}) == 0


@pytest.mark.parametrize("sector", ["Financial Services", None])
def test_financial_or_unknown_sector_fails(fake_market, sector):
    assert screen(fake_market, sector=sector) == 0


@pytest.mark.parametrize("fcf", [None, 0, -100, NAN])
def test_unusable_free_cash_flow_fails(fake_market, fcf):
    # Plenty of cash, so only the free cash flow check can fail the stock.
    assert screen(fake_market, fcf=fcf, totalCash=10000) == 0


def test_statement_without_free_cash_flow_fails(fake_market):
    screen(fake_market)
    stock = fake_market("Y", info={})
    stock.get_cashflow = lambda **kwargs: {"2025-06-30": {"Capital Expenditure": -1}}
    assert dc.run("Y") == 0


@pytest.mark.parametrize("field, bad", [
    ("marketCap", None), ("marketCap", 0), ("marketCap", -500),
    ("totalCash", None), ("totalCash", NAN),
    ("totalDebt", None), ("totalDebt", NAN),
])
def test_missing_figures_fail(fake_market, field, bad):
    assert screen(fake_market, **{field: bad}) == 0


# Zero is a real value for cash and debt, unlike a missing one.
def test_no_cash_and_no_debt_can_pass(fake_market):
    assert screen(fake_market, totalCash=0, totalDebt=0) == 1
