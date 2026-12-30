import itertools
import random
import unittest

from shop.bundles import minimum_bill


def brute(prices, offers):
    """Independent exhaustive enumeration over every subset of offers."""
    prices, offers = list(prices), list(offers)
    best = None
    for k in range(len(offers) + 1):
        for combo in itertools.combinations(range(len(offers)), k):
            spans = sorted((offers[i][0], offers[i][1]) for i in combo)
            if any(a[1] > b[0] for a, b in zip(spans, spans[1:])):
                continue
            covered = set()
            for i in combo:
                covered.update(range(offers[i][0], offers[i][1]))
            total = sum(offers[i][2] for i in combo)
            total += sum(p for j, p in enumerate(prices) if j not in covered)
            key = (total, k, combo)
            if best is None or key < best:
                best = key
    return best[0], best[2]


class BundleTests(unittest.TestCase):
    def test_basic_and_one_shot_iterables(self):
        self.assertEqual(minimum_bill(iter([5, 5, 5]), iter([(0, 2, 7)])), (12, (0,)))
        self.assertEqual(minimum_bill([5, 5], [(0, 2, 10)]), (10, ()))

    def test_empty(self):
        self.assertEqual(minimum_bill([], []), (0, ()))

    def test_adjacent_and_out_of_order(self):
        self.assertEqual(minimum_bill([9, 9, 9, 9], [(2, 4, 1), (0, 2, 1)]), (2, (0, 1)))

    def test_duplicates_are_separate(self):
        self.assertEqual(minimum_bill([9, 9], [(0, 2, 1), (0, 2, 1)]), (1, (0,)))

    def test_fewer_offers_preferred_on_equal_total(self):
        offers = [(0, 1, 1), (1, 2, 1), (0, 2, 2)]
        self.assertEqual(minimum_bill([9, 9], offers), (2, (2,)))

    def test_ties_between_multi_offer_schedules(self):
        prices = [9, 9, 9, 9]
        # Several two-offer schedules cost the same; input order differs from
        # checkout order, so the lexicographic index tuple decides.
        offers = [(2, 4, 1), (0, 2, 2), (2, 4, 2), (0, 2, 1)]
        self.assertEqual(minimum_bill(prices, offers), (2, (0, 3)))
        offers = [(2, 4, 2), (0, 2, 1), (0, 2, 2), (2, 4, 1)]
        self.assertEqual(minimum_bill(prices, offers), (2, (1, 3)))
        offers = [(0, 2, 1), (2, 4, 2), (2, 4, 1), (0, 2, 2)]
        self.assertEqual(minimum_bill(prices, offers), (2, (0, 2)))
        # Equal total and count, different input order of the same checkout slots.
        offers = [(2, 4, 1), (0, 2, 1), (2, 4, 1), (0, 2, 1)]
        self.assertEqual(minimum_bill(prices, offers), (2, (0, 1)))

    def test_invalid_losing_offer_still_rejected(self):
        with self.assertRaises(ValueError):
            minimum_bill([1, 1], [(0, 1, 0), (0, 3, 10**9)])
        with self.assertRaises(ValueError):
            minimum_bill([1, 1], [(0, 2, 0), (1, 1, 0)])

    def test_validation(self):
        bad_offers = [
            (True, 1, 1), (0, 1, True), (0.0, 1, 1), (0, 1, 1.5), (0, 1, -1),
            (-1, 1, 1), (1, 1, 1), (1, 0, 1), (0, 5, 1), (0, 1), (0, 1, 1, 1),
            "abc", None, 7,
        ]
        for offer in bad_offers:
            with self.subTest(offer=offer), self.assertRaises(ValueError):
                minimum_bill([1, 2], [(0, 2, 100), offer])
        for prices in ([True], [1.0], [-1], ["1"], [None]):
            with self.subTest(prices=prices), self.assertRaises(ValueError):
                minimum_bill(prices, [])
        with self.assertRaises(ValueError):
            minimum_bill([], [(0, 1, 1)])

    def test_huge_integers(self):
        big = 2**70
        self.assertEqual(minimum_bill([big, big], [(0, 2, 2**65)]), (2**65, (0,)))
        self.assertEqual(minimum_bill([big, 1], []), (big + 1, ()))

    def test_many_adjacent_offers(self):
        n = 2000
        prices = [10] * n
        offers = [(i, i + 1, 1) for i in range(n)]
        self.assertEqual(minimum_bill(prices, offers), (n, tuple(range(n))))
        offers.reverse()
        self.assertEqual(minimum_bill(prices, offers), (n, tuple(range(n))))

    def test_against_exhaustive_enumeration(self):
        rng = random.Random(12345)
        for _ in range(1500):
            n = rng.randint(0, 7)
            prices = [rng.randint(0, 6) for _ in range(n)]
            offers = []
            for _ in range(rng.randint(0, 9) if n else 0):
                a = rng.randint(0, n - 1)
                b = rng.randint(a + 1, n)
                offers.append((a, b, rng.randint(0, 8)))
            self.assertEqual(minimum_bill(iter(prices), iter(offers)),
                             brute(prices, offers), (prices, offers))


if __name__ == "__main__":
    unittest.main()
