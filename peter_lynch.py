import yfinance as yf

def get_stock_data(ticker_symbol):
    stock = yf.Ticker(ticker_symbol)
    
    # Get dividend yield
    dividend_yield = stock.info.get("dividendYield", None) # Returns None if the specified metric is not found in the dict
    if dividend_yield is not None:
        dividend_yield *= 100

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
    

def run(ticker, expected_1y_growth, trailing_PE):
    div_yield = get_stock_data(ticker)
    pl_expected_1y_growth = 100 * expected_1y_growth
    if div_yield is None:
        return 0
    else:
        return peter_lynch_val(pl_expected_1y_growth, div_yield, trailing_PE)

