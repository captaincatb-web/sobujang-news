import unittest
from unittest.mock import patch

import pandas as pd

from src import stock_data

NAN = float("nan")


def _quote(closes):
    idx = pd.bdate_range(end="2026-12-23", periods=len(closes), tz="America/New_York")
    with patch.object(stock_data.yf, "Ticker") as ticker:
        ticker.return_value.history.return_value = pd.DataFrame({"Close": closes}, index=idx)
        return stock_data.get_quote("KLAC")


class GetQuoteNanTest(unittest.TestCase):
    def test_trailing_nan_uses_last_confirmed_close(self):
        q = _quote([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 110.0, NAN])
        self.assertEqual((q["price"], q["prev_close"]), (110.0, 105.0))
        self.assertAlmostEqual(q["change_pct"], 5 / 105 * 100)
        self.assertEqual(q["week_close"], 101.0)

    def test_all_nan_is_missing(self):
        self.assertIsNone(_quote([NAN, NAN]))


if __name__ == "__main__":
    unittest.main()
