import decimal
import unittest
from decimal import Decimal

from shop.quote import quote_cents


class QuoteCentsTests(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(quote_cents("0.005", 3), 2)
        self.assertEqual(quote_cents("1.25", 4), 500)
        self.assertEqual(quote_cents("7", 0), 0)
        self.assertEqual(quote_cents("0.004", 1), 0)
        self.assertEqual(quote_cents("0.005", 1), 1)
        self.assertEqual(quote_cents("0.0049999", 1), 0)

    def test_regression_low_precision_round_down(self):
        ctx = decimal.Context(prec=6, rounding=decimal.ROUND_DOWN)
        with decimal.localcontext(ctx):
            before = decimal.getcontext().copy()
            result = quote_cents("123456789012345678901234567890.000005", 1000)
            after = decimal.getcontext()
            self.assertEqual(after.prec, 6)
            self.assertEqual(after.rounding, decimal.ROUND_DOWN)
            self.assertEqual(after.flags, before.flags)
            self.assertEqual(after.traps, before.traps)
        self.assertEqual(result, 12345678901234567890123456789000001)

    def test_large_exact(self):
        price = "9" * 100 + "." + "9" * 100
        q = 10**12
        with decimal.localcontext(decimal.Context(prec=3)):
            got = quote_cents(price, q)
        ctx = decimal.Context(prec=1000, rounding=decimal.ROUND_HALF_UP)
        want = int((Decimal(price) * q * 100).quantize(Decimal(1), context=ctx))
        self.assertEqual(got, want)

    def test_invalid_price(self):
        for bad in ["", ".5", "5.", "-1", "+1", " 1", "1 ", "1\n", "1.5\n",
                    "1,5", "1e3", "1.2.3", "\u0661", "1\u06f2", "abc", None, 1, 1.5,
                    b"1"]:
            for qty in (0, 3):
                with self.subTest(bad=bad, qty=qty):
                    with self.assertRaises(ValueError):
                        quote_cents(bad, qty)

    def test_invalid_quantity(self):
        for bad in [-1, True, False, 1.0, "1", None, Decimal(1)]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    quote_cents("1.00", bad)

    def test_context_unchanged_on_error(self):
        ctx = decimal.Context(prec=5, rounding=decimal.ROUND_FLOOR)
        with decimal.localcontext(ctx):
            with self.assertRaises(ValueError):
                quote_cents("x", 1)
            self.assertEqual(decimal.getcontext().prec, 5)
            self.assertEqual(decimal.getcontext().rounding, decimal.ROUND_FLOOR)


if __name__ == "__main__":
    unittest.main()
