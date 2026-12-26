import yfinance as yf
import config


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
    return investing_ph_val(ttm_eps, expected_1y_growth, trailing_PE, curr_price)

