import unittest

from shop.handling import handling_charge


class HandlingChargeTest(unittest.TestCase):
    def test_whole_cents(self):
        self.assertEqual(handling_charge(1000, 10), 1100)

    def test_zero_rate(self):
        self.assertEqual(handling_charge(250, 0), 250)

    def test_exact_half_cent_rounds_up(self):
        # tax = 0.5 cent -> rounds up to 1
        self.assertEqual(handling_charge(10, 5), 11)
        # tax = 2.5 cents -> rounds up to 3
        self.assertEqual(handling_charge(50, 5), 53)

    def test_below_half_rounds_down(self):
        # tax = 0.4 cent -> 0
        self.assertEqual(handling_charge(8, 5), 8)


if __name__ == "__main__":
    unittest.main()
