import unittest

from shop.packing import packing_total


class PackingTotalTests(unittest.TestCase):
    def test_zero_units_leaves_subtotal_unchanged(self):
        self.assertEqual(packing_total(1000, 0), 1000)

    def test_free_threshold(self):
        self.assertEqual(packing_total(1000, 2), 1000)

    def test_first_charge(self):
        self.assertEqual(packing_total(1000, 3), 1025)

    def test_cap_reached(self):
        self.assertEqual(packing_total(1000, 9), 1175)

    def test_above_cap(self):
        self.assertEqual(packing_total(1000, 50), 1175)

    def test_negative_inputs_refused(self):
        with self.assertRaises(ValueError):
            packing_total(-1, 3)
        with self.assertRaises(ValueError):
            packing_total(100, -1)


if __name__ == "__main__":
    unittest.main()
