"""Checks on the raw values yfinance returns."""
import math
import numbers


def is_positive_number(value):
    """True only for a finite number above zero.

    yfinance can give None, 0, a negative number or the string 'Infinity'.
    """
    return isinstance(value, numbers.Real) and math.isfinite(value) and value > 0
