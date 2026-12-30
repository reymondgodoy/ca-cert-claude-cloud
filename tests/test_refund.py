import unittest

from shop.refund import split_refund


class SplitRefundTests(unittest.TestCase):
    def test_proportional(self):
        self.assertEqual(split_refund(50, [100, 300]), [13, 37])
        self.assertEqual(split_refund(100, [100, 300]), [25, 75])

    def test_tied_remainder(self):
        self.assertEqual(split_refund(2, [1, 1, 1]), [1, 1, 0])

    def test_largest_remainder_first(self):
        # exact shares 0.5, 1.5, 1.0: remainders tie at .5, lower index wins
        self.assertEqual(split_refund(3, [1, 3, 2]), [1, 1, 1])
        # exact shares 0.3, 1.1, 1.6: largest remainder (index 2) wins
        self.assertEqual(split_refund(3, [3, 11, 16]), [0, 1, 2])
        self.assertEqual(split_refund(1, [1, 2]), [0, 1])

    def test_zero_refund(self):
        self.assertEqual(split_refund(0, [5, 0, 7]), [0, 0, 0])
        self.assertEqual(split_refund(0, []), [])
        self.assertEqual(split_refund(0, [0, 0]), [0, 0])

    def test_zero_paid_lines_get_nothing(self):
        self.assertEqual(split_refund(5, [0, 5, 0]), [0, 5, 0])
        self.assertEqual(split_refund(1, [0, 1, 1]), [0, 1, 0])

    def test_full_refund(self):
        self.assertEqual(split_refund(10, [3, 3, 4]), [3, 3, 4])

    def test_invalid_values(self):
        bad = [
            (-1, [1]), (True, [1]), (1.0, [1]), ("1", [1]), (None, [1]),
            (1, [-1, 5]), (1, [True, 5]), (1, [1.5]), (1, ["1"]), (1, None),
            (1, 5), (1, [None]),
        ]
        for cents, lines in bad:
            with self.subTest(cents=cents, lines=lines):
                with self.assertRaises(ValueError):
                    split_refund(cents, lines)

    def test_exceeds_sum(self):
        with self.assertRaises(ValueError):
            split_refund(11, [5, 5])
        with self.assertRaises(ValueError):
            split_refund(1, [])

    def test_very_large_amounts(self):
        big = 10**30
        self.assertEqual(split_refund(2 * big, [big, big]), [big, big])
        out = split_refund(big + 1, [big, big, 1])
        self.assertEqual(sum(out), big + 1)
        self.assertEqual(split_refund(10**25, [10**30, 3 * 10**30]),
                         [25 * 10**23, 75 * 10**23])
        self.assertEqual(split_refund(2, [10**30, 10**30, 10**30]), [1, 1, 0])

    def test_sum_preserved(self):
        lines = [7, 13, 29, 0, 51]
        for c in range(sum(lines) + 1):
            self.assertEqual(sum(split_refund(c, lines)), c)


if __name__ == "__main__":
    unittest.main()
