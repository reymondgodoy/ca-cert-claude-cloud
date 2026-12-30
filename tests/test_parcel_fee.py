import unittest

from shop.parcel_fee import parcel_tax


class ParcelTaxTests(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(parcel_tax(0, 5), 0)

    def test_fraction_below_half(self):
        self.assertEqual(parcel_tax(49, 5), 2)

    def test_exactly_half(self):
        self.assertEqual(parcel_tax(50, 5), 3)

    def test_large_integers(self):
        self.assertEqual(parcel_tax(10**18, 7), 7 * 10**16)
        self.assertEqual(parcel_tax(10**18 + 1, 5), 5 * 10**16)


if __name__ == "__main__":
    unittest.main()
