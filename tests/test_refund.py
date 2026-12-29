import itertools
import unittest

from shop.pricing import bulk_price
from shop.refund import allocate_refund


class AllocateRefundTests(unittest.TestCase):
    def test_table(self):
        cases = [
            ("equal lines split 3 and 2", [(3, 1), (3, 1)], 5, [3, 2]),
            ("bulk discount applies", [(10, 10), (10, 1)], 10, [9, 1]),
            ("three-way tie favours lower index", [(1, 1), (1, 1), (1, 1)], 1, [1, 0, 0]),
            ("three-way tie, two leftover", [(1, 1), (1, 1), (1, 1)], 2, [1, 1, 0]),
            ("largest remainder wins over index", [(1, 1), (2, 1)], 1, [0, 1]),
            ("full refund", [(5, 2), (7, 3)], 31, [10, 21]),
            ("zero refund", [(5, 2), (7, 3)], 0, [0, 0]),
            ("zero refund, empty order", [], 0, []),
            ("zero refund, zero-value order", [(0, 5), (4, 0)], 0, [0, 0]),
            ("zero-value line gets nothing", [(0, 5), (4, 1)], 3, [0, 3]),
        ]
        for name, lines, refund, expected in cases:
            with self.subTest(name):
                self.assertEqual(allocate_refund(lines, refund), expected)

    def test_invalid(self):
        cases = [
            ("refund on empty order", [], 1),
            ("negative refund", [(5, 1)], -1),
            ("refund above total", [(5, 1)], 6),
            ("refund above discounted total", [(10, 10)], 91),
            ("refund on zero-value order", [(0, 3)], 1),
            ("negative price", [(-1, 1)], 0),
            ("negative count", [(1, -1)], 0),
        ]
        for name, lines, refund in cases:
            with self.subTest(name):
                with self.assertRaises(ValueError):
                    allocate_refund(lines, refund)

    def test_exhaustive_small_orders(self):
        # Every order of 1-3 lines with unit price 0-3 and quantity 0-3, plus
        # bulk-discounted lines, and every valid refund for each.
        line_options = [(u, q) for u in range(4) for q in range(4)]
        line_options += [(1, 10), (3, 10), (7, 11)]
        orders = [[]]
        for n in (1, 2, 3):
            orders += [list(o) for o in itertools.product(line_options, repeat=n)]
        checked = 0
        for lines in orders:
            totals = [bulk_price(u, q) for u, q in lines]
            grand = sum(totals)
            for refund in range(grand + 1):
                result = allocate_refund(lines, refund)
                checked += 1
                self.assertEqual(len(result), len(lines))
                self.assertEqual(sum(result), refund, (lines, refund))
                for got, total, in zip(result, totals):
                    self.assertTrue(0 <= got <= total, (lines, refund, result))
                # Within one cent of the exact proportional share.
                for got, total in zip(result, totals):
                    exact = total * refund
                    self.assertTrue(
                        exact // grand <= got <= -(-exact // grand) if grand else got == 0,
                        (lines, refund, result),
                    )
                # Ties: equal totals never favour a later line.
                for i, j in itertools.combinations(range(len(lines)), 2):
                    if totals[i] == totals[j]:
                        self.assertGreaterEqual(result[i], result[j], (lines, refund))
        self.assertGreater(checked, 1000)


if __name__ == "__main__":
    unittest.main()
