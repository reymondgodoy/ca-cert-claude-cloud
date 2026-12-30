import unittest

from shop.handling import handling_total


class HandlingTotalTests(unittest.TestCase):
    def test_zero_units_leaves_subtotal_unchanged(self):
        self.assertEqual(handling_total(1000, 0), 1000)

    def test_free_threshold(self):
        self.assertEqual(handling_total(1000, 1), 1000)
        self.assertEqual(handling_total(1000, 2), 1000)

    def test_first_charge(self):
        self.assertEqual(handling_total(1000, 3), 1025)

    def test_cap_reached(self):
        # 2 free + 7 charged = 175 extra, exactly the cap
        self.assertEqual(handling_total(1000, 9), 1175)

    def test_above_cap(self):
        self.assertEqual(handling_total(1000, 10), 1175)
        self.assertEqual(handling_total(1000, 1000), 1175)

    def test_negative_cents_refused(self):
        with self.assertRaises(ValueError):
            handling_total(-1, 3)

    def test_negative_units_refused(self):
        with self.assertRaises(ValueError):
            handling_total(1000, -1)


if __name__ == "__main__":
    unittest.main()
