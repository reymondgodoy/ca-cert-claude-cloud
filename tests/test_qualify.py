import unittest

from shop.qualify import qualifying_total


class QualifyingTotalTests(unittest.TestCase):
    def test_bulk_discount_applied(self):
        self.assertEqual(qualifying_total([(555, 10)]), 4995)

    def test_empty_order_is_zero(self):
        self.assertEqual(qualifying_total([]), 0)

    def test_boundary_nine_items_no_discount(self):
        self.assertEqual(qualifying_total([(100, 9)]), 900)

    def test_boundary_ten_items_discounted(self):
        self.assertEqual(qualifying_total([(100, 10)]), 900)

    def test_multiple_lines(self):
        self.assertEqual(qualifying_total([(250, 2), (555, 10)]), 500 + 4995)

    def test_zero_quantity(self):
        self.assertEqual(qualifying_total([(500, 0)]), 0)

    def test_negative_quantity_is_refused(self):
        with self.assertRaises(ValueError):
            qualifying_total([(100, -1)])

    def test_negative_quantity_in_one_line_refuses_order(self):
        with self.assertRaises(ValueError):
            qualifying_total([(100, 2), (100, -1)])


if __name__ == "__main__":
    unittest.main()
