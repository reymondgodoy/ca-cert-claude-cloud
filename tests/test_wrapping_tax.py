import unittest

from shop.wrapping_tax import wrapping_tax_charge


class WrappingTaxTest(unittest.TestCase):
    def test_zero_rate_keeps_original_amount(self):
        self.assertEqual(wrapping_tax_charge(250, 0), 250)

    def test_exact_half_cent_rounds_up(self):
        # 10 * 5% = 0.5 cents -> rounds up to 1
        self.assertEqual(wrapping_tax_charge(10, 5), 11)
        # 30 * 5% = 1.5 cents -> 2
        self.assertEqual(wrapping_tax_charge(30, 5), 32)

    def test_below_half_rounds_down(self):
        self.assertEqual(wrapping_tax_charge(9, 5), 9)

    def test_whole_cent_tax(self):
        self.assertEqual(wrapping_tax_charge(200, 10), 220)


if __name__ == "__main__":
    unittest.main()
