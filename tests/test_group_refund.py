import copy
import itertools
import unittest

from shop.group_refund import allocate, refund
from shop.pricing import bulk_price, with_tax


def flat(nested):
    return [x for row in nested for x in row]


class AllocateTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(allocate([[(1, 1), (1, 1)], [(2, 1)]], 25), [[2, 1], [2]])

    def test_tie_goes_to_lower_index(self):
        # tax 1 across two equal lines
        self.assertEqual(allocate([[(1, 1), (1, 1)]], 25), [[2, 1]])

    def test_largest_remainder_before_index(self):
        # subtotal 5 + tax: weights 1 and 4, rate 50 -> total 8, tax 3 (shares 0.6, 2.4)
        r = allocate([[(1, 1)], [(4, 1)]], 50)
        self.assertEqual(sum(flat(r)), 8)
        self.assertEqual(r, [[2], [6]])

    def test_empty_and_zero(self):
        self.assertEqual(allocate([], 20), [])
        self.assertEqual(allocate([[]], 20), [[]])
        self.assertEqual(allocate([[], [(0, 5)], [(3, 0)]], 20), [[], [0], [0]])

    def test_zero_group_gets_no_tax(self):
        self.assertEqual(allocate([[(0, 3)], [(10, 1)]], 10), [[0], [11]])

    def test_bulk_discount_and_total(self):
        groups = [[(100, 10), (33, 3)], [(7, 12)]]
        subtotal = sum(bulk_price(u, q) for g in groups for u, q in g)
        self.assertEqual(sum(flat(allocate(groups, 13))), with_tax(subtotal, 13))

    def test_large_integers(self):
        big = 10**30
        groups = [[(big, 3), (big + 1, 10)], [(big - 1, 7)]]
        subtotal = sum(bulk_price(u, q) for g in groups for u, q in g)
        self.assertEqual(sum(flat(allocate(groups, 7))), with_tax(subtotal, 7))

    def test_no_mutation(self):
        groups = [[(1, 1), (1, 1)], [(2, 1)]]
        snapshot = copy.deepcopy(groups)
        allocate(groups, 25)
        self.assertEqual(groups, snapshot)

    def test_invalid(self):
        for bad in (None, [None], [[(1,)]], [[(1, 2, 3)]], [[(-1, 1)]], [[(1, -1)]],
                    [[(1.0, 1)]], [[(1, True)]], [[(True, 1)]], [[("1", 1)]], "ab"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                allocate(bad, 10)
        for rate in (-1, 1.5, True, None):
            with self.assertRaises(ValueError):
                allocate([[(1, 1)]], rate)


class RefundTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(refund([[(1, 3)]], 50, [[1]], [[2]]), [[3]])

    def test_extra_cents_to_earliest_units(self):
        g = [[(1, 3)]]  # allocated 5 -> units 2,2,1
        self.assertEqual(refund(g, 50, [[0]], [[1]]), [[2]])
        self.assertEqual(refund(g, 50, [[1]], [[1]]), [[2]])
        self.assertEqual(refund(g, 50, [[2]], [[1]]), [[1]])

    def test_bulk_discount_preserved(self):
        g = [[(100, 10)]]  # 900 pre-tax
        self.assertEqual(refund(g, 0, [[0]], [[1]]), [[90]])
        self.assertEqual(refund(g, 0, [[0]], [[10]]), [[900]])

    def test_zero_and_empty(self):
        self.assertEqual(refund([], 5, [], []), [])
        self.assertEqual(refund([[]], 5, [[]], [[]]), [[]])
        self.assertEqual(refund([[(5, 0)], [(5, 2)]], 5, [[0], [0]], [[0], [0]]), [[0], [0]])

    def test_no_mutation(self):
        g, b, n = [[(1, 3)]], [[1]], [[2]]
        snaps = copy.deepcopy((g, b, n))
        refund(g, 50, b, n)
        self.assertEqual((g, b, n), snaps)

    def test_large(self):
        big = 10**30
        g = [[(big, 10**12)]]
        total = flat(allocate(g, 9))[0]
        self.assertEqual(refund(g, 9, [[0]], [[10**12]]), [[total]])
        half = refund(g, 9, [[0]], [[10**12 // 2]])[0][0]
        rest = refund(g, 9, [[10**12 // 2]], [[10**12 - 10**12 // 2]])[0][0]
        self.assertEqual(half + rest, total)

    def test_invalid_requests(self):
        g = [[(1, 3), (2, 1)], [(5, 2)]]
        z = [[0, 0], [0]]
        bads = [
            ([[0, 0]], z),                       # wrong group count
            ([[0], [0]], z),                     # wrong row length
            ([[0, 0], [0, 0]], z),
            ("x", z),
            ([[0, 0], None], z),
            ([[0, -1], [0]], z),
            ([[0, 0.0], [0]], z),
            ([[0, True], [0]], z),
            ([[0, "1"], [0]], z),
            ([[4, 0], [0]], z),                  # exceeds purchase
            ([[0, 0], [3]], z),
        ]
        for now, before in bads:
            with self.assertRaises(ValueError, msg=repr(now)):
                refund(g, 10, before, now)
            with self.assertRaises(ValueError, msg=repr(now)):
                refund(g, 10, now, z)
        with self.assertRaises(ValueError):  # before + now exceeds purchase
            refund(g, 10, [[2, 0], [0]], [[2, 0], [0]])
        with self.assertRaises(ValueError):
            refund(g, 10, z, [[0, 2], [0]])
        with self.assertRaises(ValueError):
            refund([[(1, 1)]], True, [[0]], [[0]])


def vectors(groups):
    """Every nested quantity vector with each count in 0..quantity."""
    ranges = [range(q + 1) for g in groups for _, q in g]
    for combo in itertools.product(*ranges):
        it = iter(combo)
        yield [[next(it) for _ in g] for g in groups]


def add(a, b):
    return [[x + y for x, y in zip(ra, rb)] for ra, rb in zip(a, b)]


def zeros(groups):
    return [[0] * len(g) for g in groups]


class ConservationTests(unittest.TestCase):
    BASKETS = [
        [[(1, 3)]],
        [[(1, 1), (1, 1)], [(2, 1)]],
        [[(7, 2), (3, 3)], [(5, 2)], []],
        [[(0, 2), (9, 1)], [(4, 2)]],
        [[(1, 2)], [(1, 2)], [(1, 1)]],
    ]

    def test_two_step_conservation(self):
        for groups in self.BASKETS:
            for rate in (0, 7, 25, 50, 99):
                alloc = allocate(groups, rate)
                everything = list(vectors(groups))
                for first in everything:
                    first_refund = refund(groups, rate, zeros(groups), first)
                    for second in vectors([[(0, q - f) for (_, q), f in zip(g, fr)]
                                           for g, fr in zip(groups, first)]):
                        step = refund(groups, rate, first, second)
                        combined = refund(groups, rate, zeros(groups), add(first, second))
                        self.assertEqual(add(first_refund, step), combined)
                        for row in step:
                            for x in row:
                                self.assertGreaterEqual(x, 0)
                full = [[q for _, q in g] for g in groups]
                self.assertEqual(refund(groups, rate, zeros(groups), full), alloc)

    def test_every_sequential_return_order_sums_to_allocation(self):
        groups = [[(7, 2), (3, 2)], [(5, 1)]]
        units = [(gi, li) for gi, g in enumerate(groups) for li, (_, q) in enumerate(g) for _ in range(q)]
        for rate in (0, 13, 50):
            alloc = allocate(groups, rate)
            for order in set(itertools.permutations(units)):
                done = zeros(groups)
                total = zeros(groups)
                for gi, li in order:
                    now = zeros(groups)
                    now[gi][li] = 1
                    got = refund(groups, rate, done, now)
                    total = add(total, got)
                    done = add(done, now)
                self.assertEqual(total, alloc)

    def test_bulk_line_all_chunkings(self):
        groups = [[(7, 10)]]
        alloc = allocate(groups, 13)
        for cuts in itertools.product((0, 1), repeat=9):
            sizes, run = [], 1
            for c in cuts:
                if c:
                    sizes.append(run)
                    run = 1
                else:
                    run += 1
            sizes.append(run)
            done, total = 0, 0
            for s in sizes:
                total += refund(groups, 13, [[done]], [[s]])[0][0]
                done += s
            self.assertEqual([[total]], alloc)


if __name__ == "__main__":
    unittest.main()
