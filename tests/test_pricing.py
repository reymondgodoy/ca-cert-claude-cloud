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
        self.assertEqual(bulk_price(250, 10), 2250)
        self.assertEqual(bulk_price(100, 20), 1800)

    def test_bulk_price_below_ten_is_line_total(self):
        self.assertEqual(bulk_price(250, 9), 2250)
        self.assertEqual(bulk_price(333, 1), 333)
        self.assertEqual(bulk_price(100, 0), 0)

    def test_bulk_price_rounds_half_up(self):
        # 10 * 105 = 1050; 90% = 945 exactly
        self.assertEqual(bulk_price(105, 10), 945)
        # 10 * 1 = 10; 90% = 9
        self.assertEqual(bulk_price(1, 10), 9)
        # 11 * 5 = 55; 90% = 49.5 -> 50
        self.assertEqual(bulk_price(5, 11), 50)
        # 13 * 1 = 13; 90% = 11.7 -> 12
        self.assertEqual(bulk_price(1, 13), 12)
        # 15 * 1 = 15; 90% = 13.5 -> 14
        self.assertEqual(bulk_price(1, 15), 14)

    def test_bulk_price_refuses_negative_quantity(self):
        with self.assertRaises(ValueError):
            bulk_price(100, -1)


if __name__ == "__main__":
    unittest.main()
