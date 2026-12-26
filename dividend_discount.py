import math
import yfinance as yf
import config


def get_stock_data(ticker_symbol, treasury_10yr):
    """Fetch dividend history and estimate the cost of equity."""
    divs_dict = {str(year): 0 for year in range(2020, 2025)}
    no_div = False
    stock = yf.Ticker(ticker_symbol)
    
    try:
        for datetime, div in stock.dividends.items():
            for i in range(2024, 2019, -1):
                if str(datetime).startswith(str(i)):
                    divs_dict[str(i)] += div
        last_5yr_divs = list(divs_dict.values())
    except TypeError as e:
        print(e)
        no_div = True
    
    beta = stock.info.get('beta', None)
    if beta is None:
        beta = 1
    cost_of_equity = treasury_10yr + beta * (config.EXPECTED_MARKET_RETURN - treasury_10yr)

    return last_5yr_divs, cost_of_equity, no_div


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



def calc_value(avg_div_growth, cost_of_equity, last_dividend):
    """Calculate the dividend discount value with a margin of safety.

    Return None if the cost of equity does not exceed the dividend growth,
    where the Gordon growth model is not valid.
    """
    # isclose: rounding must not turn equal rates into an enormous value.
    if cost_of_equity <= avg_div_growth or math.isclose(cost_of_equity, avg_div_growth):
        return None
    next_year_div = last_dividend * (1 + avg_div_growth)
    value = next_year_div / (cost_of_equity - avg_div_growth)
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
    last_5yr_divs, cost_of_equity, no_div = get_stock_data(ticker, treasury_10yr)
    if no_div is True or curr_price is None:
        return 0
    else:
        avg_div_growth = dividend_average_growth(last_5yr_divs)
        if avg_div_growth is not None:
            intrinsic_value = calc_value(avg_div_growth, cost_of_equity, last_5yr_divs[-1])
            if intrinsic_value is None:
                return 0
            return result(intrinsic_value, curr_price, ticker)
        else:
            return 0
