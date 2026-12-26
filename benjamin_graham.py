import yfinance as yf
import config

PE_NO_GROWTH = 7
AVG_AA_BOND_YIELD_PERCENT = 4.4


def benj_graham(ttm_eps, curr_AAA_bond_yield, expected_1y_growth, curr_price, ticker):
    """Check whether the stock meets the Benjamin Graham style value rule."""
    value = (ttm_eps * (8.5 + (2 * expected_1y_growth)) * 4.4)/curr_AAA_bond_yield
    value_mos_adjusted = value * (1 - config.MARGIN_OF_SAFETY)
    if value_mos_adjusted <= curr_price:
        return 0
    else:
        return 1

    

def run(ticker, AAA_bond_yield, curr_price, ttm_eps, expected_1y_growth):
    """Run the Benjamin Graham screen for one stock."""
    if ttm_eps is None or curr_price is None:
        return 0
    else:
        return benj_graham(ttm_eps, AAA_bond_yield, expected_1y_growth, curr_price, ticker)

