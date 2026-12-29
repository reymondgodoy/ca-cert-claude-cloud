import decimal
import unittest

from shop.price_entry import parse_price


class ParsePriceTests(unittest.TestCase):
    def test_valid_values(self):
        cases = {
            "0": 0, "7": 700, "7.5": 750, "7.00": 700, "0.01": 1,
            "001.005": 101, "98.765": 9877, "0.004": 0, "0.005": 1,
            "0.994": 99, "0.995": 100,
        }
        for text, cents in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_price(text), cents)

    def test_large_values_are_exact(self):
        self.assertEqual(parse_price("9" * 80), int("9" * 80) * 100)
        self.assertEqual(parse_price("9" * 80 + "." + "9" * 80), int("9" * 80) * 100 + 100)
        self.assertEqual(parse_price("1" * 80 + "." + "4" * 80), int("1" * 80) * 100 + 44)
        self.assertEqual(parse_price("0." + "0" * 79 + "1"), 0)

    def test_invalid_values(self):
        bad = ["", ".", "1.", ".5", "-1", "+1", "1e3", "1_0", " 1", "1 ", "7.00\n",
               "\n7", "1.2.3", "1,5", "NaN", "Infinity", "\u0661", "1.\u0662",
               "\uff11", "9" * 81, "1." + "9" * 81, "0x10"]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_price(text)

    def test_non_strings(self):
        for value in [None, 5, 5.5, b"5", decimal.Decimal("5"), ["5"]]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_price(value)

    def test_independent_of_caller_context(self):
        with decimal.localcontext() as ctx:
            ctx.prec = 2
            ctx.rounding = decimal.ROUND_DOWN
            ctx.traps[decimal.Inexact] = True
            ctx.traps[decimal.Rounded] = True
            ctx.clear_flags()
            self.assertEqual(parse_price("98.765"), 9877)
            self.assertEqual(parse_price("9" * 80), int("9" * 80) * 100)
            with self.assertRaises(ValueError):
                parse_price("7.00\n")
            self.assertFalse(any(ctx.flags.values()))
            self.assertEqual(ctx.prec, 2)

    def test_caller_flags_preserved(self):
        with decimal.localcontext() as ctx:
            ctx.clear_flags()
            ctx.flags[decimal.Clamped] = True
            parse_price("1.005")
            self.assertEqual([s for s, v in ctx.flags.items() if v], [decimal.Clamped])


if __name__ == "__main__":
    unittest.main()
