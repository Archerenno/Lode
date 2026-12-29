"""Which years of dividends the model looks at."""
from datetime import date

import pytest

import dividend_discount as dd


# One payment of 1.00 in each year of the range, plus any extras. With beta 0 and
# flat dividends the buy price is 7.00, as worked out in
# tests/test_dividend_model.py.
def paid_screen(fake_market, years, extra=None):
    dividends = {f"{year}-06-01": 1.0 for year in years}
    dividends.update(extra or {})
    fake_market("X", info={"beta": 0}, dividends=dividends)
    return dd.run("X", 0.10, 6.99)


# A part year's small total would look like a dividend cut if it were counted.
@pytest.mark.parametrize("today", [date(2025, 1, 1), date(2025, 12, 31)])
def test_current_year_is_left_out(fake_market, freeze_today, today):
    freeze_today(today)
    assert paid_screen(fake_market, range(2020, 2025), {"2025-01-01": 0.01}) == 1


# A large old payment would make the growth negative if it were counted.
def test_years_before_the_last_five_are_left_out(fake_market):
    assert paid_screen(fake_market, range(2020, 2025), {"2019-12-31": 100.0}) == 1


@pytest.mark.parametrize("this_year", [2026, 2031])
def test_the_five_years_follow_the_date(fake_market, freeze_today, this_year):
    freeze_today(date(this_year, 1, 1))
    assert paid_screen(fake_market, range(this_year - 5, this_year)) == 1


@pytest.mark.parametrize("gap", [2020, 2024])
def test_each_end_of_the_five_years_needs_a_dividend(fake_market, gap):
    years = [year for year in range(2019, 2026) if year != gap]
    assert paid_screen(fake_market, years) == 0


# Four steady years are not enough, even though the current year has paid.
def test_the_current_year_cannot_stand_in_for_a_missing_one(fake_market):
    assert paid_screen(fake_market, [2021, 2022, 2023, 2024, 2025]) == 0


# Two payments of 0.50 make each year's 1.00; keeping only one would halve it.
def test_payments_in_the_same_year_are_added_together(fake_market):
    half_yearly = {f"{year}-{day}": 0.5
                   for year in range(2020, 2025) for day in ("03-01", "09-01")}
    fake_market("X", info={"beta": 0}, dividends=half_yearly)
    assert dd.run("X", 0.10, 6.99) == 1
