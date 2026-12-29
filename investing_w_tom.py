import yfinance as yf
import config
from inputs import is_positive_number


def calc_intrinsic_val(ttm_eps, expected_1y_growth, trailing_PE):
    """Estimate a future share value using growth and P/E."""
    eps_by_year = [ttm_eps]
    for i in range(1, 10):
        ttm_eps = ttm_eps + (ttm_eps * expected_1y_growth)
        eps_by_year.append(ttm_eps)
    eps_10yrs = eps_by_year[-1]
    share_value_10yrs = eps_10yrs * trailing_PE
    for i in range(1, 10):
        share_value_10yrs *= 0.85
    intrinsic_val = share_value_10yrs
    intrinsic_val_mos = intrinsic_val * (1 - config.MARGIN_OF_SAFETY)
    return intrinsic_val_mos


def result(intrinsic_val, curr_price, ticker):
    """Return a simple pass or fail result."""
    if intrinsic_val >= curr_price:
        return 1
    else:
        return 0



def run(ticker, curr_price, ttm_eps, expected_1y_growth, trailing_PE):
    """Run this investing screen for one stock."""
    if not (is_positive_number(ttm_eps) and is_positive_number(trailing_PE)):
        return 0
    value = calc_intrinsic_val(ttm_eps, expected_1y_growth, trailing_PE)
    return result(value, curr_price, ticker)
