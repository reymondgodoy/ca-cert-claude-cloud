import unittest

from shop.deposit import bottle_deposit


class BottleDepositTests(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(bottle_deposit(0, 0), 0)
        self.assertEqual(bottle_deposit(0, 4), 0)
        self.assertEqual(bottle_deposit(3, 0), 0)

    def test_partial_returns(self):
        self.assertEqual(bottle_deposit(2, 10), 30)

    def test_all_returned(self):
        self.assertEqual(bottle_deposit(4, 4), 60)

    def test_excess_returns_cap(self):
        self.assertEqual(bottle_deposit(5, 3), 45)

    def test_malformed_arguments(self):
        for bad in (-1, True, False, 1.0, "2", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    bottle_deposit(bad, 3)
                with self.assertRaises(ValueError):
                    bottle_deposit(3, bad)


if __name__ == "__main__":
    unittest.main()
