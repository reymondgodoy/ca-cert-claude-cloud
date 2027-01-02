import unittest

from shop.kiosk_delivery import delivery_quote


class DeliveryQuoteTest(unittest.TestCase):
    def test_zero_is_free(self):
        self.assertEqual(delivery_quote(0), 0)

    def test_just_under_5000_is_free(self):
        self.assertEqual(delivery_quote(4999), 0)

    def test_5000_is_charged(self):
        self.assertEqual(delivery_quote(5000), 299)

    def test_just_over_5000_is_charged(self):
        self.assertEqual(delivery_quote(5001), 299)

    def test_just_under_20000_is_charged(self):
        self.assertEqual(delivery_quote(19999), 299)

    def test_20000_is_charged(self):
        self.assertEqual(delivery_quote(20000), 299)

    def test_over_20000_is_refused(self):
        with self.assertRaises(ValueError):
            delivery_quote(20001)

    def test_negative_is_refused(self):
        with self.assertRaises(ValueError):
            delivery_quote(-1)

    def test_non_integer_is_rejected(self):
        for bad in (5000.0, True, "5000"):
            with self.assertRaises(TypeError):
                delivery_quote(bad)


if __name__ == "__main__":
    unittest.main()
