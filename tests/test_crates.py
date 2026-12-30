import unittest

from shop.crates import shipping_crates


class CratesTests(unittest.TestCase):
    def test_exact_division(self):
        self.assertEqual(shipping_crates(16, 8), 2)

    def test_partial_crate(self):
        self.assertEqual(shipping_crates(17, 8), 3)

    def test_zero_units(self):
        self.assertEqual(shipping_crates(0, 8), 0)

    def test_very_large_order(self):
        self.assertEqual(shipping_crates(10**30 + 1, 10**15), 10**15 + 1)
        self.assertEqual(shipping_crates(10**30, 10**15), 10**15)

    def test_invalid_arguments(self):
        bad = [(-1, 8), (5, 0), (5, -2), (True, 8), (5, True), (5.0, 8), (5, 2.0), ("5", 8), (None, 8), (5, None)]
        for units, per_crate in bad:
            with self.subTest(units=units, per_crate=per_crate):
                with self.assertRaises(ValueError):
                    shipping_crates(units, per_crate)


if __name__ == "__main__":
    unittest.main()
