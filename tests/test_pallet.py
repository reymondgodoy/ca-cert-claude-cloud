import unittest

from shop.pricing import bulk_price, order_total, pallet_price, subtotal


class PalletTests(unittest.TestCase):
    def test_pallet_discount_from_100(self):
        self.assertEqual(pallet_price(25, 100), 2050)

    def test_below_100_is_bulk_price(self):
        self.assertEqual(pallet_price(25, 99), bulk_price(25, 99))
        self.assertEqual(pallet_price(25, 5), 125)

    def test_rounds_half_up(self):
        self.assertEqual(pallet_price(1, 100), 82)
        self.assertEqual(pallet_price(5, 101), 414)  # 505*0.82 = 414.1
        self.assertEqual(pallet_price(1, 125), 103)  # 102.5 -> 103

    def test_negative_quantity_refused(self):
        with self.assertRaises(ValueError):
            pallet_price(25, -1)

    def test_checkout_uses_pallet_price(self):
        self.assertEqual(subtotal([(25, 100)]), 2050)
        self.assertEqual(order_total([(25, 100)], 10), 2255 + 499)


if __name__ == "__main__":
    unittest.main()
