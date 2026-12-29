import yfinance as yf
import config
from inputs import is_positive_number


def investing_ph_val(ttm_eps, expected_1y_growth, trailing_PE, curr_price):
    """Check whether the stock meets the investingPH model rule."""
    fiv = ttm_eps * ((1 + expected_1y_growth)**5)*trailing_PE
    piv = fiv / (1.15 ** 5)
    max_buy_mos_adjusted = piv * (1 - config.MARGIN_OF_SAFETY)
    if max_buy_mos_adjusted <= curr_price:
        return 0
    else:
        return 1

    

def run(ticker, ttm_eps, expected_1y_growth, curr_price, trailing_PE):
    """Run the PH investing screen for one stock."""
    if not (is_positive_number(ttm_eps) and is_positive_number(trailing_PE)):
        return 0
    return investing_ph_val(ttm_eps, expected_1y_growth, trailing_PE, curr_price)

