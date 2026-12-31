import unittest

from shop.pricing import locker_fee


class LockerFeeTest(unittest.TestCase):
    def test_flat_fee_is_163_cents(self):
        self.assertEqual(locker_fee(), 163)


if __name__ == "__main__":
    unittest.main()
