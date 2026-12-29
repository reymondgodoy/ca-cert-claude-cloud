import itertools
import unittest

from shop.basket_tax import allocate_tax
from shop.pricing import with_tax


class AllocateTaxTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(allocate_tax([], 20), [])

    def test_all_zero(self):
        self.assertEqual(allocate_tax([0, 0, 0], 25), [0, 0, 0])

    def test_zero_rate(self):
        self.assertEqual(allocate_tax([100, 200], 0), [0, 0])

    def test_tied_goes_to_lower_index(self):
        self.assertEqual(allocate_tax([1, 1], 50), [1, 0])
        self.assertEqual(allocate_tax([5, 5, 5], 20), [1, 1, 1])

    def test_zero_line_with_tie_example(self):
        self.assertEqual(allocate_tax([0, 2, 3], 10), [0, 0, 1])

    def test_unequal_lines(self):
        # total tax 20% of 1000 = 200, split 1:3
        self.assertEqual(allocate_tax([250, 750], 20), [50, 150])
        # total tax 2% of 400 = 8, split 1:3
        self.assertEqual(allocate_tax([100, 300], 2), [2, 6])
        # total tax 3 (rate 1%, 250 -> 3 after half-up), exact 1.2 / 1.8: remainder goes to the larger
        self.assertEqual(allocate_tax([100, 150], 1), [1, 2])
        self.assertEqual(allocate_tax([1, 2, 7], 33), [0, 1, 2])

    def test_half_cent(self):
        # 10% of 5 cents is half a cent; with_tax rounds up, so total tax is 1
        self.assertEqual(with_tax(5, 10) - 5, 1)
        self.assertEqual(allocate_tax([2, 3], 10), [0, 1])
        self.assertEqual(allocate_tax([5], 10), [1])
        # 10% of 4 cents is 0.4, rounds down to 0
        self.assertEqual(allocate_tax([1, 3], 10), [0, 0])

    def test_large_integers(self):
        big = 10**30
        lines = [big, 2 * big, 3 * big + 1]
        result = allocate_tax(lines, 7)
        total = sum(lines)
        self.assertEqual(sum(result), with_tax(total, 7) - total)
        self.assertTrue(all(isinstance(x, int) and x >= 0 for x in result))

    def test_input_not_mutated(self):
        lines = [3, 1, 2]
        allocate_tax(lines, 15)
        self.assertEqual(lines, [3, 1, 2])

    def test_invalid_input(self):
        for bad in ([-1], [1.5], [True]):
            with self.assertRaises(ValueError):
                allocate_tax(bad, 10)
        with self.assertRaises(ValueError):
            allocate_tax([1], -1)

    def test_conservation_exhaustive_small_baskets(self):
        for n in range(0, 4):
            for lines in itertools.product(range(0, 13), repeat=n):
                for rate in range(0, 31):
                    result = allocate_tax(list(lines), rate)
                    total = sum(lines)
                    self.assertEqual(len(result), n)
                    self.assertEqual(sum(result), with_tax(total, rate) - total)
                    for price, share in zip(lines, result):
                        if price == 0:
                            self.assertEqual(share, 0)


if __name__ == "__main__":
    unittest.main()
