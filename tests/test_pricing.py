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

    def test_bulk_price_under_ten_is_usual_total(self):
        self.assertEqual(bulk_price(250, 9), 2250)
        self.assertEqual(bulk_price(250, 0), 0)

    def test_bulk_price_ten_or_more_gets_ten_percent_off(self):
        self.assertEqual(bulk_price(250, 10), 2250)
        self.assertEqual(bulk_price(100, 20), 1800)

    def test_bulk_price_rounds_half_up(self):
        self.assertEqual(bulk_price(1, 10), 9)  # 9.0
        self.assertEqual(bulk_price(5, 11), 50)  # 49.5 -> 50
        self.assertEqual(bulk_price(3, 11), 30)  # 29.7 -> 30
        self.assertEqual(bulk_price(1, 11), 10)  # 9.9 -> 10

    def test_bulk_price_negative_quantity_is_refused(self):
        with self.assertRaises(ValueError):
            bulk_price(100, -1)


if __name__ == "__main__":
    unittest.main()
