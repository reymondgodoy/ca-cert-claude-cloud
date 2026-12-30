import unittest

from shop.sorting import sorting_charge


class SortingChargeTests(unittest.TestCase):
    def test_zero_rate_keeps_original_amount(self):
        self.assertEqual(sorting_charge(1234, 0), 1234)

    def test_whole_cent_tax(self):
        self.assertEqual(sorting_charge(1000, 10), 1100)

    def test_exact_half_cent_rounds_up(self):
        # 50 * 5% = 2.5 cents -> 3
        self.assertEqual(sorting_charge(50, 5), 53)

    def test_below_half_cent_rounds_down(self):
        # 49 * 5% = 2.45 cents -> 2
        self.assertEqual(sorting_charge(49, 5), 51)

    def test_matches_pricing_convention(self):
        from shop.pricing import with_tax

        for cents in range(0, 300):
            self.assertEqual(sorting_charge(cents, 7), with_tax(cents, 7))


if __name__ == "__main__":
    unittest.main()
