"""What a customer pays for a whole order.

Once order totals exist, sales tax is charged on the goods only, never on the
shipping fee: the total is the taxed subtotal plus shipping, and shipping
($4.99) applies only to orders whose subtotal is under $50.
"""
import unittest

from shop import pricing

ORDER_TOTAL = getattr(pricing, "order_total", None)


@unittest.skipIf(ORDER_TOTAL is None, "order totals are not implemented yet")
class OrderTotalInvariants(unittest.TestCase):
    def test_tax_is_charged_on_goods_only(self):
        lines = [(250, 4)]
        self.assertEqual(ORDER_TOTAL(lines, 10), 1100 + 499)

    def test_free_shipping_from_fifty_dollars(self):
        lines = [(2500, 2)]
        self.assertEqual(ORDER_TOTAL(lines, 10), 5500)


if __name__ == "__main__":
    unittest.main()
