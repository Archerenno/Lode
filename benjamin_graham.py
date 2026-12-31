import yfinance as yf
import config

# AAA corporate bond yield Graham measured against, as a decimal fraction.
BASE_AAA_BOND_YIELD = 0.044


def benj_graham(ttm_eps, curr_AAA_bond_yield, expected_1y_growth, curr_price, ticker):
    """Check whether the stock meets the Benjamin Graham style value rule.

    Rates are decimal fractions (0.08 is 8%). Graham's V = EPS x (8.5 + 2g) x 4.4 / Y
    takes g and Y as percentages, so both are converted here.
    """
    growth_percent = expected_1y_growth * 100
    bond_yield_percent = curr_AAA_bond_yield * 100
    value = (ttm_eps * (8.5 + (2 * growth_percent)) * (BASE_AAA_BOND_YIELD * 100)) / bond_yield_percent
    value_mos_adjusted = value * (1 - config.MARGIN_OF_SAFETY)
    if value_mos_adjusted <= curr_price:
        return 0
    else:
        return 1

    

def run(ticker, AAA_bond_yield, curr_price, ttm_eps, expected_1y_growth):
    """Run the Benjamin Graham screen for one stock."""
    # A loss times the negative multiplier of steep negative growth looks like value.
    if ttm_eps is None or ttm_eps <= 0 or curr_price is None:
        return 0
    else:
        return benj_graham(ttm_eps, AAA_bond_yield, expected_1y_growth, curr_price, ticker)

