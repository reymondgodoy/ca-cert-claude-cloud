import itertools
import unittest

from shop.credits import credit, invoice


class InvoiceTests(unittest.TestCase):
    def test_example_tie_goes_to_lowest_index(self):
        self.assertEqual(invoice([(1, 1), (1, 1)], 50), [2, 1])

    def test_empty_and_free(self):
        self.assertEqual(invoice([], 10), [])
        self.assertEqual(invoice([(0, 5), (7, 0)], 20), [0, 0])

    def test_sum_matches_taxed_subtotal(self):
        from shop.pricing import subtotal, with_tax
        lines = [(33, 3), (101, 12), (7, 1)]
        self.assertEqual(sum(invoice(lines, 13)), with_tax(subtotal(lines), 13))

    def test_boundary_9_vs_10(self):
        self.assertEqual(invoice([(100, 9)], 0), [900])
        self.assertEqual(invoice([(100, 10)], 0), [900])
        self.assertEqual(invoice([(5, 10)], 0), [45])

    def test_large_integers(self):
        big = 10 ** 30
        self.assertEqual(invoice([(big, 3)], 0), [3 * big])
        self.assertEqual(sum(invoice([(big, 3), (1, 1)], 7)) % 1, 0)

    def test_no_mutation(self):
        lines = [(1, 1), (1, 1)]
        invoice(lines, 50)
        self.assertEqual(lines, [(1, 1), (1, 1)])


class CreditTests(unittest.TestCase):
    def test_example_split(self):
        self.assertEqual(credit([(1, 3)], 50, [1], [2]), [3])

    def test_ten_pack_halves(self):
        self.assertEqual(credit([(5, 10)], 0, [0], [5]), [25])
        self.assertEqual(credit([(5, 10)], 0, [5], [5]), [20])

    def test_empty_zero_lines(self):
        self.assertEqual(credit([], 5, [], []), [])
        self.assertEqual(credit([(0, 0), (3, 2)], 0, [0, 0], [0, 1]), [0, 3])

    def test_large_quantity_not_expanded(self):
        q = 10 ** 24
        total = invoice([(3, q)], 0)[0]
        self.assertEqual(credit([(3, q)], 0, [0], [q]), [total])
        self.assertEqual(sum(credit([(3, q)], 0, [0], [q // 2])) +
                         sum(credit([(3, q)], 0, [q // 2], [q - q // 2])), total)

    def test_sequential_returns(self):
        lines = [(5, 10), (1, 3)]
        done = [0, 0]
        refunded = [0, 0]
        for step in ([3, 1], [4, 0], [3, 2]):
            r = credit(lines, 50, done, step)
            done = [d + s for d, s in zip(done, step)]
            refunded = [a + b for a, b in zip(refunded, r)]
        self.assertEqual(refunded, invoice(lines, 50))

    def test_invalid(self):
        bad = [
            ([(1, 3)], 50, [0, 0], [1]),
            ([(1, 3)], 50, [0], [1, 1]),
            ([(1, 3)], 50, [2], [2]),
            ([(1, 3)], 50, [-1], [1]),
            ([(1, 3)], 50, [True], [1]),
            ([(1, 3)], 50, [0], [1.0]),
            ([(1, 3)], -1, [0], [1]),
            ([(1, 3)], True, [0], [1]),
            ([(-1, 3)], 0, [0], [1]),
            ([(1, 3.0)], 0, [0], [1]),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                credit(*args)
        with self.assertRaises(ValueError):
            invoice([(1, False)], 0)

    def test_no_mutation(self):
        done, now = [1], [2]
        credit([(1, 3)], 50, done, now)
        self.assertEqual((done, now), ([1], [2]))


def _compositions(n):
    """All ways to split n units into ordered nonempty return batches."""
    if n == 0:
        yield []
        return
    for first in range(1, n + 1):
        for rest in _compositions(n - first):
            yield [first] + rest


class PartitionProperty(unittest.TestCase):
    def test_every_partition_refunds_invoice_exactly(self):
        orders = [
            [(1, 3)], [(5, 10)], [(1, 1), (1, 1)], [(3, 2), (0, 2), (7, 1)],
            [(1, 4), (2, 3)], [(15, 10)], [(1, 11)],
        ]
        for lines in orders:
            for tax in (0, 7, 50):
                inv = invoice(lines, tax)
                per_line = [_compositions(q) for _, q in lines]
                for combo in itertools.product(*[list(p) for p in per_line]):
                    # Pad each line's batch list to a common number of requests.
                    steps = max(len(c) for c in combo)
                    padded = [c + [0] * (steps - len(c)) for c in combo]
                    done = [0] * len(lines)
                    total = [0] * len(lines)
                    for s in range(steps):
                        now = [p[s] for p in padded]
                        r = credit(lines, tax, done, now)
                        self.assertTrue(all(x >= 0 for x in r))
                        done = [d + n for d, n in zip(done, now)]
                        total = [t + x for t, x in zip(total, r)]
                    self.assertEqual(total, inv, (lines, tax, combo))


if __name__ == "__main__":
    unittest.main()
