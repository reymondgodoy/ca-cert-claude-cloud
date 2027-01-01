import unittest

from shop.courier_tax import courier_tax


class CourierTaxTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(courier_tax(200, 7), 14)

    def test_zero_subtotal(self):
        self.assertEqual(courier_tax(0, 7), 0)

    def test_zero_rate(self):
        self.assertEqual(courier_tax(1000, 0), 0)

    def test_exact_amount(self):
        self.assertEqual(courier_tax(1000, 12), 120)

    def test_exact_half_cent_rounds_up(self):
        self.assertEqual(courier_tax(125, 10), 13)  # 12.5 -> 13
        self.assertEqual(courier_tax(50, 1), 1)  # 0.5 -> 1

    def test_below_half_cent_rounds_down(self):
        self.assertEqual(courier_tax(149, 10), 15)  # 14.9 -> 15
        self.assertEqual(courier_tax(140, 10), 14)
        self.assertEqual(courier_tax(49, 1), 0)  # 0.49 -> 0

    def test_returns_int(self):
        self.assertIsInstance(courier_tax(200, 7), int)


if __name__ == "__main__":
    unittest.main()
