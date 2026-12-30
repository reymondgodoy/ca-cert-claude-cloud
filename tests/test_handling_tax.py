import unittest

from shop.handling_tax import handling_tax_charge


class HandlingTaxTest(unittest.TestCase):
    def test_zero_rate_keeps_original_amount(self):
        self.assertEqual(handling_tax_charge(1234, 0), 1234)

    def test_exact_half_cent_rounds_up(self):
        # 10 cents at 5% = 0.5 cents tax -> rounds up to 1
        self.assertEqual(handling_tax_charge(10, 5), 11)

    def test_below_half_cent_rounds_down(self):
        self.assertEqual(handling_tax_charge(9, 5), 9)

    def test_whole_cent_tax(self):
        self.assertEqual(handling_tax_charge(1000, 8), 1080)


if __name__ == "__main__":
    unittest.main()
