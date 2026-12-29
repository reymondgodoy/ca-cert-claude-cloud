import unittest

from shop.deposit_fee import deposit_tax


class DepositTaxTests(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(deposit_tax(0, 5), 0)
        self.assertEqual(deposit_tax(100, 0), 0)

    def test_fractional_cent_below_half_rounds_down(self):
        self.assertEqual(deposit_tax(49, 5), 2)  # 2.45

    def test_exactly_half_rounds_up(self):
        self.assertEqual(deposit_tax(50, 5), 3)  # 2.5

    def test_large_integers(self):
        self.assertEqual(deposit_tax(10**15, 7), 7 * 10**13)
        self.assertEqual(deposit_tax(10**15 + 50, 5), 5 * 10**13 + 3)  # 2.5 -> 3


if __name__ == "__main__":
    unittest.main()
