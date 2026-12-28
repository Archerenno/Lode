"""Checks on the raw values yfinance returns."""
import math
import numbers


def is_finite_number(value):
    """True for any finite number, including zero and negatives."""
    return isinstance(value, numbers.Real) and math.isfinite(value)


def is_positive_number(value):
    """True only for a finite number above zero.

    yfinance can give None, 0, a negative number or the string 'Infinity'.
    """
    return is_finite_number(value) and value > 0
