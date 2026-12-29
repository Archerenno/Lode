import yfinance as yf
import math
import config
import inputs

millnames = ['',' Thousand',' Million',' Billion',' Trillion']

# How many years of free cash flow to project before the end value.
YEARS = 10


def get_stock_data(ticker_symbol):
    """Fetch the latest free cash flow and the company info for a ticker."""
    stock = yf.Ticker(ticker_symbol)

    cashflow_dict = stock.get_cashflow(as_dict=True, pretty=True)
    if cashflow_dict:
        free_cash_flow = list(cashflow_dict.values())[0].get('Free Cash Flow')
    else:
        free_cash_flow = None

    return free_cash_flow, stock.info


def get_exchange_rate(from_currency, to_currency):
    """Units of to_currency per one from_currency, or None if unavailable."""
    if from_currency == to_currency:
        return 1
    pair = f"{from_currency}{to_currency}=X"
    try:
        rate = yf.Ticker(pair).info.get('regularMarketPrice')
    except Exception as error:
        print(f"Could not fetch the exchange rate {pair}: {error}")
        return None
    return rate if inputs.is_positive_number(rate) else None


def equity_value(fcf, cash, debt):
    """Value of the shares: discounted free cash flow plus cash, minus debt.

    Free cash flow grows for YEARS years, then forever at the long-run rate
    (the Gordon growth formula). The market price plays no part.
    """
    growth = 1 + config.DCF_GROWTH_RATE
    discount = 1 + config.DCF_DISCOUNT_RATE
    long_run = config.DCF_TERMINAL_GROWTH_RATE

    projected = sum(fcf * growth ** year / discount ** year
                    for year in range(1, YEARS + 1))
    end_value = (fcf * growth ** YEARS * (1 + long_run)
                 / (config.DCF_DISCOUNT_RATE - long_run))
    return projected + end_value / discount ** YEARS + cash - debt


def millify(n):
    """Format a large number with a scale suffix."""
    n = float(n)
    millidx = max(0,min(len(millnames)-1,
                        int(math.floor(0 if n == 0 else math.log10(abs(n))/3))))

    return '{:.2f}{}'.format(n / 10**(3 * millidx), millnames[millidx])



def run(ticker):
    """Run the discounted cash flow screen for one stock.

    Returns 1 if the market cap is below the buy price. Returns 0 if it isn't,
    or if the model doesn't apply to the stock.
    """
    free_cash_flow, info = get_stock_data(ticker)
    sector = info.get('sector')
    market_cap = info.get('marketCap')
    cash = info.get('totalCash')
    debt = info.get('totalDebt')
    trading_currency = info.get('currency')
    reporting_currency = info.get('financialCurrency')

    # Operating cash flow of a bank or lender mostly reflects deposits and loans.
    if not sector or sector == 'Financial Services':
        return 0
    if not (inputs.is_positive_number(free_cash_flow)
            and inputs.is_positive_number(market_cap)
            and inputs.is_finite_number(cash)
            and inputs.is_finite_number(debt)):
        return 0
    if not (trading_currency and reporting_currency):
        return 0

    # The accounts may be in another currency from the share price.
    rate = get_exchange_rate(reporting_currency, trading_currency)
    if rate is None:
        return 0

    value = equity_value(free_cash_flow * rate, cash * rate, debt * rate)
    return 1 if market_cap < value * (1 - config.MARGIN_OF_SAFETY) else 0
