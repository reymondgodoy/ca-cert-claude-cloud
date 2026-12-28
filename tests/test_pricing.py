import unittest

from shop.pricing import (
    bulk_price,
    line_total,
    order_total,
    order_total_with_coupon,
    subtotal,
    with_tax,
)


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

    def test_coupon_takes_percentage_off_goods(self):
        # 10000 - 15% = 8500, + 10% tax = 9350, free shipping
        self.assertEqual(order_total_with_coupon([(10000, 1)], 10, 15), 9350)

    def test_coupon_of_zero_equals_order_total(self):
        for lines in ([(1000, 4)], [(5000, 1)], [(556, 10)], []):
            self.assertEqual(
                order_total_with_coupon(lines, 10, 0), order_total(lines, 10)
            )

    def test_coupon_rounds_half_up(self):
        # 105 * 50% = 52.5 -> 53, plus shipping
        self.assertEqual(order_total_with_coupon([(105, 1)], 0, 50), 53 + 499)

    def test_coupon_can_drop_order_below_free_shipping(self):
        # 5100 is over the line, but 5100 - 10% = 4590 pays shipping
        self.assertEqual(order_total([(5100, 1)], 0), 5100)
        self.assertEqual(order_total_with_coupon([(5100, 1)], 0, 10), 4590 + 499)

    def test_full_coupon_leaves_only_shipping(self):
        self.assertEqual(order_total_with_coupon([(1000, 1)], 10, 100), 499)

    def test_coupon_outside_0_to_100_is_refused(self):
        for bad in (-1, 101):
            with self.assertRaises(ValueError):
                order_total_with_coupon([(1000, 1)], 0, bad)


if __name__ == "__main__":
    unittest.main()
