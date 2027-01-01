import unittest

from shop.pricing import bulk_price, order_total, pallet_price, subtotal


class PalletTests(unittest.TestCase):
    def test_pallet_applies_from_100(self):
        self.assertEqual(pallet_price(25, 100), 2050)

    def test_below_threshold_keeps_bulk_price(self):
        self.assertEqual(pallet_price(25, 99), bulk_price(25, 99))
        self.assertEqual(pallet_price(25, 5), 125)

    def test_no_stacking_with_bulk(self):
        self.assertEqual(pallet_price(1000, 100), 82000)

    def test_rounds_half_up(self):
        self.assertEqual(pallet_price(1, 100), 82)
        self.assertEqual(pallet_price(3, 125), 308)  # 375 * 0.82 = 307.5

    def test_negative_quantity_refused(self):
        with self.assertRaises(ValueError):
            pallet_price(25, -1)

    def test_checkout_uses_pallet_price(self):
        self.assertEqual(subtotal([(25, 100)]), 2050)
        self.assertEqual(order_total([(25, 100)], 0), 2050 + 499)


if __name__ == "__main__":
    unittest.main()
