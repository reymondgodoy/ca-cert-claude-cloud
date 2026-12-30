import itertools
import unittest

from shop.returns import allocate_returns


def oracle(lines, discount, returns):
    """Independent per-unit reference."""
    subs = [u * q for u, q in lines]
    total = sum(subs)
    shares = [discount * s // total if total else 0 for s in subs]
    rems = [discount * s % total if total else 0 for s in subs]
    left = discount - sum(shares)
    for i in sorted(range(len(lines)), key=lambda i: (-rems[i], i))[:left]:
        shares[i] += 1
    units = []
    for (u, q), s, sh in zip(lines, subs, shares):
        net = s - sh
        units.append([net // q + (1 if k < net % q else 0) for k in range(q)])
    pos = [0] * len(lines)
    out = []
    for i, n in returns:
        out.append(sum(units[i][pos[i]:pos[i] + n]))
        pos[i] += n
    return out


class AllocateReturnsTests(unittest.TestCase):
    def test_spec_example(self):
        self.assertEqual(allocate_returns([(5, 2), (10, 1)], 1, [(0, 1), (1, 1), (0, 1)]), [5, 10, 4])

    def test_zero_discount_preserves_unit_prices(self):
        self.assertEqual(allocate_returns([(7, 3), (0, 2), (13, 2)], 0, [(0, 2), (2, 1), (1, 2), (0, 1), (2, 1)]),
                         [14, 13, 0, 7, 13])

    def test_zero_discount_regression_named(self):
        self.test_zero_discount_preserves_unit_prices()

    def test_one_shot_iterators(self):
        self.assertEqual(allocate_returns(iter([(5, 2), (10, 1)]), 1, iter([(0, 1), (1, 1), (0, 1)])), [5, 10, 4])

    def test_split_equals_combined(self):
        lines = [(7, 5), (3, 4)]
        whole = allocate_returns(lines, 6, [(0, 5)])[0]
        parts = allocate_returns(lines, 6, [(0, 2), (0, 1), (0, 2)])
        self.assertEqual(sum(parts), whole)

    def test_tie_goes_to_lower_index(self):
        self.assertEqual(allocate_returns([(1, 1), (1, 1), (1, 1)], 1, [(0, 1), (1, 1), (2, 1)]), [0, 1, 1])

    def test_largest_remainder_wins(self):
        # shares of 1 over subtotals 3 and 7: remainders 3/10 and 7/10
        self.assertEqual(allocate_returns([(3, 1), (7, 1)], 1, [(0, 1), (1, 1)]), [3, 6])

    def test_zero_total_lines(self):
        self.assertEqual(allocate_returns([(0, 3), (5, 1)], 2, [(0, 3), (1, 1)]), [0, 3])
        self.assertEqual(allocate_returns([(0, 3)], 0, [(0, 2)]), [0])
        with self.assertRaises(ValueError):
            allocate_returns([(0, 3)], 1, [])

    def test_discount_over_total(self):
        with self.assertRaises(ValueError):
            allocate_returns([(5, 2)], 11, [])
        self.assertEqual(allocate_returns([(5, 2)], 10, [(0, 2)]), [0])

    def test_trillion_unit_line(self):
        q = 10**12
        out = allocate_returns([(3, q)], 1, [(0, 1), (0, q - 1)])
        self.assertEqual(out, [3, 3 * q - 1 - 3])
        self.assertEqual(sum(out), 3 * q - 1)

    def test_empty_returns(self):
        self.assertEqual(allocate_returns([], 0, []), [])
        self.assertEqual(allocate_returns([(1, 1)], 0, []), [])

    def test_invalid_inputs(self):
        bad = [
            ([(5, 2)], 0, [(0, 3)]),
            ([(5, 2)], 0, [(0, 2), (0, 1)]),
            ([(5, 2)], 0, [(-1, 1)]),
            ([(5, 2)], 0, [(1, 1)]),
            ([(5, 2)], 0, [(0, 0)]),
            ([(5, 2)], 0, [(0, -1)]),
            ([(5, 2)], 0, [(0,)]),
            ([(5, 2)], 0, [(0, 1, 1)]),
            ([(5, 2)], 0, [5]),
            ([(5, 2)], 0, [(True, 1)]),
            ([(5, 2)], 0, [(0, True)]),
            ([(5, 2)], 0, [(0.0, 1)]),
            ([(5, 2)], 0, [(0, 1.0)]),
            ([(5, 2)], True, []),
            ([(5, 2)], 1.0, []),
            ([(5, 2)], -1, []),
            ([(True, 2)], 0, []),
            ([(5, True)], 0, []),
            ([(5.5, 2)], 0, []),
            ([(-5, 2)], 0, []),
            ([(5, 0)], 0, []),
            ([(5, -2)], 0, []),
            ([(5,)], 0, []),
            ([5], 0, []),
        ]
        for lines, d, rets in bad:
            with self.subTest(lines=lines, d=d, rets=rets):
                with self.assertRaises(ValueError):
                    allocate_returns(lines, d, rets)

    def test_repeated_calls_have_no_shared_state(self):
        lines = [(5, 2), (10, 1)]
        rets = [(0, 1), (1, 1), (0, 1)]
        self.assertEqual(allocate_returns(lines, 1, rets), allocate_returns(lines, 1, rets))
        self.assertEqual(lines, [(5, 2), (10, 1)])

    def test_exhaustive_small_baskets(self):
        count = 0
        for unit_opts in itertools.product([0, 1, 2, 3], repeat=2):
            for qtys in itertools.product([1, 2, 3], repeat=2):
                lines = list(zip(unit_opts, qtys))
                total = sum(u * q for u, q in lines)
                for d in range(total + 1):
                    # a few return plans: all-singles in interleaved order, and one-shot full
                    singles = [i for i, q in qtys_enum(qtys) for _ in range(q)]
                    plans = [
                        [(i, 1) for i in singles],
                        [(i, 1) for i in reversed(singles)],
                        [(i, q) for i, q in enumerate(qtys)],
                    ]
                    for plan in plans:
                        got = allocate_returns(lines, d, plan)
                        self.assertEqual(got, oracle(lines, d, plan), (lines, d, plan))
                        self.assertEqual(sum(got), total - d)
                        count += 1
        self.assertGreater(count, 1000)

    def test_exhaustive_single_and_triple_lines(self):
        for lines in ([(1, 3)], [(2, 2), (0, 1), (3, 2)], [(1, 1), (1, 1), (1, 1)]):
            total = sum(u * q for u, q in lines)
            singles = [(i, 1) for i, (_, q) in enumerate(lines) for _ in range(q)]
            for d in range(total + 1):
                for perm in set(itertools.permutations(singles)):
                    got = allocate_returns(lines, d, list(perm))
                    self.assertEqual(got, oracle(lines, d, list(perm)))
                    self.assertEqual(sum(got), total - d)


def qtys_enum(qtys):
    return list(enumerate(qtys))


if __name__ == "__main__":
    unittest.main()
