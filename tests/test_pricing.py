import unittest

from shop.pricing import bulk_price, case_price, line_total, order_total, subtotal, with_tax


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

    def test_case_price_discounts_twelve_or_more(self):
        self.assertEqual(case_price(100, 12), 1056)
        self.assertEqual(case_price(250, 24), 5280)

    def test_case_price_below_twelve_is_line_total(self):
        self.assertEqual(case_price(100, 11), 1100)
        self.assertEqual(case_price(100, 0), 0)

    def test_case_price_rounds_to_nearest_cent(self):
        self.assertEqual(case_price(1, 12), 11)  # 10.56 -> 11
        self.assertEqual(case_price(1, 13), 11)  # 11.44 -> 11
        self.assertEqual(case_price(3, 17), 45)  # 44.88 -> 45
        self.assertEqual(case_price(25, 12), 264)  # exact

    def test_case_price_negative_quantity_is_refused(self):
        with self.assertRaises(ValueError):
            case_price(100, -1)

    def test_subtotal_uses_case_price_when_cheaper(self):
        self.assertEqual(subtotal([(100, 12), (250, 2)]), 1056 + 500)
        self.assertEqual(subtotal([(100, 11)]), 990)

    def test_subtotal_uses_bulk_price(self):
        self.assertEqual(subtotal([(100, 10), (250, 2)]), 900 + 500)

    def test_order_total_adds_shipping_under_fifty_dollars(self):
        # 4000 + 10% tax = 4400, plus 499 shipping (untaxed)
        self.assertEqual(order_total([(1000, 4)], 10), 4899)
        self.assertEqual(order_total([(4999, 1)], 0), 4999 + 499)

    def test_order_total_ships_free_from_fifty_dollars(self):
        self.assertEqual(order_total([(5000, 1)], 0), 5000)
        self.assertEqual(order_total([(2500, 2)], 10), 5500)

    def test_order_total_discount_counts_toward_free_shipping(self):
        # 10 x 556 = 5560 -> 5004 after bulk discount, still free shipping
        self.assertEqual(order_total([(556, 10)], 0), 5004)

    def test_order_total_of_empty_order_is_shipping_only(self):
        self.assertEqual(order_total([], 0), 499)


if __name__ == "__main__":
    unittest.main()
