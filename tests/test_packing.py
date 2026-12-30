import unittest

from shop.packing import packing_charge


class PackingChargeTest(unittest.TestCase):
    def test_no_rounding_needed(self):
        self.assertEqual(packing_charge(200, 10), 220)

    def test_zero_rate(self):
        self.assertEqual(packing_charge(199, 0), 199)

    def test_exact_half_cent_rounds_up(self):
        # tax = 10 * 5 / 100 = 0.5 cent -> 1 cent
        self.assertEqual(packing_charge(10, 5), 11)
        # tax = 150 * 5 / 100 = 7.5 cents -> 8 cents
        self.assertEqual(packing_charge(150, 5), 158)

    def test_below_half_rounds_down(self):
        # tax = 0.4 cent -> 0
        self.assertEqual(packing_charge(8, 5), 8)

    def test_returns_int(self):
        self.assertIsInstance(packing_charge(150, 5), int)


if __name__ == "__main__":
    unittest.main()
