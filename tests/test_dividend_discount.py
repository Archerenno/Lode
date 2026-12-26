import unittest
from importlib import reload
from types import SimpleNamespace
from unittest.mock import patch

import dividend_discount


class DividendDiscountTests(unittest.TestCase):
    def test_screen_is_independent_of_previous_stocks(self):
        def ticker(symbol):
            amount = {"A": 10, "B": 1}[symbol]
            dividends = {f"{year}-06-01": amount for year in range(2020, 2025)}
            return SimpleNamespace(dividends=dividends, info={"beta": 1})

        def scan(*symbols):
            # Start each scan with a fresh module, as in separate CLI runs.
            model = reload(dividend_discount)
            with patch.object(model.yf, "Ticker", side_effect=ticker):
                return [model.run(symbol, 0.09, 20) for symbol in symbols]

        alone = scan("B")
        self.assertEqual(alone, [0])
        self.assertEqual(scan("A", "B"), [1, *alone])
