import unittest

from shop.packing_charge import packing_fee


class PackingFeeTests(unittest.TestCase):
    def test_zero_boxes(self):
        self.assertEqual(packing_fee(0, 100), 0)

    def test_even(self):
        self.assertEqual(packing_fee(2, 1000), 75)
        self.assertEqual(packing_fee(4, 1000), 150)

    def test_odd(self):
        self.assertEqual(packing_fee(1, 1000), 45)
        self.assertEqual(packing_fee(3, 1000), 120)

    def test_odd_capped(self):
        self.assertEqual(packing_fee(3, 100), 100)

    def test_even_capped(self):
        self.assertEqual(packing_fee(4, 100), 100)

    def test_limits(self):
        self.assertEqual(packing_fee(3, 120), 120)
        self.assertEqual(packing_fee(3, 119), 119)
        self.assertEqual(packing_fee(5, 0), 0)

    def test_invalid(self):
        for args in [(-1, 10), (1, -1), (True, 10), (1, False), (1.0, 10),
                     (1, 10.0), ("1", 10), (None, 10), (1, None)]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    packing_fee(*args)


if __name__ == "__main__":
    unittest.main()
