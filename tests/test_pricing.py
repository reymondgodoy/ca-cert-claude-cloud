import unittest

from shop.pricing import bulk_price, line_total, subtotal, with_tax


class PricingTests(unittest.TestCase):
    def test_line_total(self):
        self.assertEqual(line_total(250, 4), 1000)

    def test_negative_quantity_is_refused(self):
        with self.assertRaises(ValueError):
            line_total(100, -1)

    def test_subtotal(self):
        self.assertEqual(subtotal([(250, 2), (125, 4)]), 1000)

    def test_tax_rounds_half_up(self):
        self.assertEqual(with_tax(1000, 12), 1120)
        self.assertEqual(with_tax(125, 10), 138)

    def test_bulk_price_discounts_ten_or_more(self):
        self.assertEqual(bulk_price(100, 10), 900)
        self.assertEqual(bulk_price(250, 20), 4500)

    def test_bulk_price_below_ten_is_line_total(self):
        self.assertEqual(bulk_price(100, 9), 900)
        self.assertEqual(bulk_price(100, 0), 0)

    def test_bulk_price_rounds_half_up(self):
        self.assertEqual(bulk_price(1, 10), 9)
        self.assertEqual(bulk_price(15, 10), 135)
        self.assertEqual(bulk_price(105, 10), 945)
        self.assertEqual(bulk_price(1, 15), 14)  # 13.5 -> 14
        self.assertEqual(bulk_price(3, 11), 30)  # 29.7 -> 30

    def test_subtotal_uses_bulk_price(self):
        self.assertEqual(subtotal([(100, 10), (250, 2)]), 900 + 500)


if __name__ == "__main__":
    unittest.main()
