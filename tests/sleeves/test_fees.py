import unittest

from shop.sleeves.fees import packing_fee


class PackingFeeTests(unittest.TestCase):
    def test_zero_items_cost_nothing(self):
        self.assertEqual(packing_fee(0), 0)

    def test_one_item(self):
        self.assertEqual(packing_fee(1), 31)

    def test_four_items_cost_124_cents(self):
        self.assertEqual(packing_fee(4), 124)

    def test_several_items_use_the_same_unit_price(self):
        self.assertEqual(packing_fee(10), 310)

    def test_negative_quantity_is_refused(self):
        with self.assertRaises(ValueError):
            packing_fee(-1)


if __name__ == "__main__":
    unittest.main()
