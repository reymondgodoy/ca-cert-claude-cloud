import unittest
from fractions import Fraction

from shop.pricing import bulk_price, order_total, pallet_price, subtotal


def independent(unit, qty):
    """Reference price using exact rationals and explicit half-up rounding."""
    total = Fraction(unit * qty)
    if qty >= 100:
        total *= Fraction(82, 100)
    elif qty >= 10:
        total *= Fraction(90, 100)
    return int(total + Fraction(1, 2)) // 1 if total >= 0 else 0


class PalletTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(pallet_price(25, 100), 2050)
        self.assertEqual(order_total([(27, 220)], 0), 5370)
        self.assertEqual(subtotal([(27, 220)]), 4871)

    def test_threshold_boundary(self):
        self.assertEqual(pallet_price(100, 99), bulk_price(100, 99))
        self.assertEqual(pallet_price(100, 100), 8200)
        self.assertLess(pallet_price(100, 100), bulk_price(100, 100))

    def test_negative_quantity_refused(self):
        with self.assertRaises(ValueError):
            pallet_price(10, -1)

    def test_every_quantity_0_to_225(self):
        for unit in (1, 3, 25, 27, 99, 1999):
            for qty in range(226):
                self.assertEqual(pallet_price(unit, qty), independent(unit, qty), (unit, qty))
                self.assertEqual(subtotal([(unit, qty)]), independent(unit, qty), (unit, qty))

    def test_half_cent_rounds_up(self):
        # 1 * 125 * 0.82 = 102.5 -> 103
        self.assertEqual(pallet_price(1, 125), 103)
        # 1 * 150 * 0.82 = 123.0
        self.assertEqual(pallet_price(1, 150), 123)


class ShippingTests(unittest.TestCase):
    def test_crossing_threshold_via_pallet_discount(self):
        # 100 * 61 = 6100 list; pallet 5002 -> free shipping
        self.assertEqual(subtotal([(61, 100)]), 5002)
        self.assertEqual(order_total([(61, 100)], 0), 5002)

    def test_just_under_threshold_pays_shipping(self):
        # 100 * 60 = 6000 -> 4920 < 5000
        self.assertEqual(order_total([(60, 100)], 0), 4920 + 499)

    def test_exactly_at_threshold_is_free(self):
        self.assertEqual(order_total([(5000, 1)], 0), 5000)
        self.assertEqual(order_total([(4999, 1)], 0), 4999 + 499)

    def test_stays_above_threshold(self):
        self.assertEqual(order_total([(100, 100)], 0), 8200)

    def test_mixed_basket(self):
        lines = [(27, 220), (100, 9), (100, 10), (25, 100)]
        expected = 4871 + 900 + 900 + 2050
        self.assertEqual(subtotal(lines), expected)
        self.assertEqual(order_total(lines, 10), expected + (expected * 10 + 50) // 100)

    def test_mixed_basket_below_threshold(self):
        lines = [(100, 5), (100, 10)]
        self.assertEqual(order_total(lines, 0), 500 + 900 + 499)


if __name__ == "__main__":
    unittest.main()
