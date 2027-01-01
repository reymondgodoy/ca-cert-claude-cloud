import unittest

from shop.carton_fees import handling_fee


class CartonFeesTests(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(handling_fee(0), 0)

    def test_one(self):
        self.assertEqual(handling_fee(1), 29)

    def test_several(self):
        self.assertEqual(handling_fee(5), 145)
        self.assertEqual(handling_fee(12), 348)

    def test_negative_is_refused(self):
        with self.assertRaises(ValueError):
            handling_fee(-1)


if __name__ == "__main__":
    unittest.main()
