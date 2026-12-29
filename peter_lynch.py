import yfinance as yf
import snapshot
from inputs import is_finite_number, is_positive_number

def get_stock_data(ticker_symbol):
    stock = yf.Ticker(ticker_symbol)
    
    # Yahoo gives the dividend yield as a percentage already (2.5 means 2.5%).
    # A stock that pays no dividend has no yield, which counts as 0%.
    dividend_yield = stock.info.get("dividendYield", None)
    snapshot.record(dividend_yield=dividend_yield)
    if not is_positive_number(dividend_yield):
        dividend_yield = 0

    return dividend_yield

    


def peter_lynch_val(exp_growth, div_yield, PE_ratio):
    result = (exp_growth + div_yield) / PE_ratio
    if result < 1:
        return 0
    elif result >= 1 and result < 1.5:
        return 0
    elif result >= 1.5 and result < 2:
        return 1
    else:
        return 1
    

def run(ticker, expected_1y_growth, trailing_PE, ttm_eps):
    """Run the Lynch screen.

    No positive earnings and P/E, or no finite growth estimate, is a fail.
    """
    if not (is_positive_number(ttm_eps) and is_positive_number(trailing_PE)):
        return 0
    # Growth may be zero or negative, but NaN would fall through to a pass.
    if not is_finite_number(expected_1y_growth):
        return 0
    div_yield = get_stock_data(ticker)
    pl_expected_1y_growth = 100 * expected_1y_growth
    return peter_lynch_val(pl_expected_1y_growth, div_yield, trailing_PE)
