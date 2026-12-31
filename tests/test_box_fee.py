import unittest

from shop.pricing import box_fee


class BoxFeeTest(unittest.TestCase):
    def test_flat_fee_is_57_cents(self):
        self.assertEqual(box_fee(), 57)


if __name__ == "__main__":
    unittest.main()
