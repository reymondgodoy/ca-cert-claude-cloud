import unittest

from shop.freight_fee import freight_tax


class FreightTaxTests(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(freight_tax(0, 5), 0)
        self.assertEqual(freight_tax(100, 0), 0)

    def test_fractional_cent_below_half_rounds_down(self):
        self.assertEqual(freight_tax(49, 5), 2)  # 2.45

    def test_exactly_half_rounds_up(self):
        self.assertEqual(freight_tax(50, 5), 3)  # 2.50

    def test_large_integers(self):
        self.assertEqual(freight_tax(10**12, 7), 7 * 10**10)
        self.assertEqual(freight_tax(10**15 + 1, 5), 5 * 10**13)  # 0.05 cent rounds down


if __name__ == "__main__":
    unittest.main()
