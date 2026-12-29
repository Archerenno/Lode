import yfinance as yf
import config
import datetime as dt

# How many complete calendar years of dividends the model looks at.
DIVIDEND_YEARS = 5


def get_stock_data(ticker_symbol, treasury_10yr):
    """Fetch dividend history and estimate the cost of equity.

    Dividends are totalled by calendar year of ex-dividend date, not fiscal
    year, over the last complete years. The current year is partial, so it is
    left out.
    """
    this_year = dt.date.today().year
    divs_dict = {str(year): 0 for year in range(this_year - DIVIDEND_YEARS, this_year)}
    stock = yf.Ticker(ticker_symbol)
    
    try:
        dividends = stock.dividends
    except Exception as e:
        # yfinance raises unrelated types for network, rate limit and data errors
        print(f"Dividend fetch failed for {ticker_symbol}: {e}")
        dividends = None
    else:
        if dividends is None:
            print(f"Dividend fetch failed for {ticker_symbol}: no data returned")
    if dividends is None:
        return None, None, True

    for datetime, div in dividends.items():
        for i in divs_dict:
            if str(datetime).startswith(i):
                divs_dict[i] += div
    last_5yr_divs = list(divs_dict.values())

    beta = stock.info.get('beta', None)
    if beta is None:
        beta = 1
    cost_of_equity = treasury_10yr + beta * (treasury_10yr - 0.08)

    return last_5yr_divs, cost_of_equity, False


def dividend_average_growth(last_5yr_divs):
    """Calculate the average dividend growth over the last five years."""
    div_growths = []
    if last_5yr_divs[0] == 0:
        return None
    for i in range(1, len(last_5yr_divs[1:]) + 1):
        if last_5yr_divs[i] == 0:
            return None
        growth = (last_5yr_divs[i] - last_5yr_divs[i - 1]) / last_5yr_divs[i - 1]
        div_growths.append(growth)
    avg_div_growth = sum(div_growths)/len(div_growths)
    return avg_div_growth



def calc_value(avg_div_growth, wacc, last_dividend):
    """Calculate the dividend discount value with a margin of safety."""
    next_year_div = last_dividend * (1 + avg_div_growth)
    value = next_year_div / (wacc - avg_div_growth)
    value_mos_adjusted = value * (1 - config.MARGIN_OF_SAFETY)
    return value_mos_adjusted


def result(intrinsic_value, curr_price, ticker):
    """Return a simple pass or fail result for the dividend screen."""
    if curr_price >= intrinsic_value:
        return 0
    else:
        return 1


def run(ticker, treasury_10yr, curr_price):
    """Run the dividend discount screen for one stock."""
    last_5yr_divs, wacc, no_div = get_stock_data(ticker, treasury_10yr)
    if no_div is True or curr_price is None:
        return 0
    else:
        avg_div_growth = dividend_average_growth(last_5yr_divs)
        if avg_div_growth is not None:
            intrinsic_value = calc_value(avg_div_growth, wacc, last_5yr_divs[-1])
            return result(intrinsic_value, curr_price, ticker)
        else:
            return 0
