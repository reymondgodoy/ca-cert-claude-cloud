import copy
import itertools
import random
import unittest

from shop.promotions import best_promotions


def brute_force(cart, offers):
    best = (0, [])
    for r in range(len(offers) + 1):
        for combo in itertools.combinations(offers, r):
            need = {}
            for _, req, _ in combo:
                for k, v in req.items():
                    need[k] = need.get(k, 0) + v
            if all(cart.get(k, 0) >= v for k, v in need.items()):
                total = sum(d for _, _, d in combo)
                ids = sorted(o[0] for o in combo)
                if total > best[0] or (total == best[0] and ids < best[1]):
                    best = (total, ids)
    return best


class MatchingTests(unittest.TestCase):
    def test_overlap_prefers_two_singles(self):
        offers = [("ab", {"A": 1, "B": 1}, 100), ("a", {"A": 1}, 55), ("b", {"B": 1}, 60)]
        self.assertEqual(best_promotions({"A": 1, "B": 1}, offers), (115, ["a", "b"]))

    def test_overlap_prefers_bundle(self):
        offers = [("ab", {"A": 1, "B": 1}, 200), ("a", {"A": 1}, 55), ("b", {"B": 1}, 60)]
        self.assertEqual(best_promotions({"A": 1, "B": 1}, offers), (200, ["ab"]))

    def test_no_offers(self):
        self.assertEqual(best_promotions({"A": 3}, []), (0, []))
        self.assertEqual(best_promotions({}, []), (0, []))

    def test_unavailable_item_or_short_stock(self):
        offers = [("x", {"Z": 1}, 10), ("y", {"A": 3}, 10)]
        self.assertEqual(best_promotions({"A": 2}, offers), (0, []))

    def test_each_offer_used_once(self):
        self.assertEqual(best_promotions({"A": 10}, [("a", {"A": 1}, 5)]), (5, ["a"]))

    def test_quantities_consumed(self):
        offers = [("a1", {"A": 2}, 10), ("a2", {"A": 2}, 7), ("a3", {"A": 1}, 4)]
        self.assertEqual(best_promotions({"A": 3}, offers), (14, ["a1", "a3"]))

    def test_tie_lexicographically_smallest_regardless_of_order(self):
        offers = [("b", {"A": 1}, 10), ("a", {"A": 1}, 10), ("c", {"A": 1}, 10)]
        for perm in itertools.permutations(offers):
            self.assertEqual(best_promotions({"A": 1}, list(perm)), (10, ["a"]))

    def test_tie_list_comparison_not_length(self):
        offers = [("b", {"A": 1}, 10), ("a", {"B": 1}, 4), ("c", {"B": 1}, 6)]
        # ['b','c'] and ... only one 10-total pair is possible; check ['a','b'] vs ['b','c']
        self.assertEqual(best_promotions({"A": 1, "B": 1}, offers), (16, ["b", "c"]))
        offers = [("b", {"A": 1}, 10), ("a", {"B": 1}, 5), ("z", {"B": 1}, 5)]
        self.assertEqual(best_promotions({"A": 1, "B": 1}, offers), (15, ["a", "b"]))
        offers = [("b", {"A": 1}, 10), ("a1", {"A": 1}, 4), ("a2", {"B": 1}, 6)]
        self.assertEqual(best_promotions({"A": 1, "B": 1}, offers), (16, ["a2", "b"]))

    def test_zero_discounts(self):
        self.assertEqual(best_promotions({"A": 1}, [("z", {"A": 1}, 0)]), (0, []))
        offers = [("b", {"A": 1}, 0), ("a", {"A": 1}, 0)]
        self.assertEqual(best_promotions({"A": 1}, offers), (0, []))

    def test_zero_discount_can_win_tie_break(self):
        # a prefix sorts first, so a useless zero-discount offer is not added
        offers = [("b", {"A": 1}, 10), ("a", {"B": 1}, 10), ("z", {"C": 1}, 0)]
        self.assertEqual(best_promotions({"A": 1, "B": 1, "C": 1}, offers), (20, ["a", "b"]))
        # equal totals 10: ['a', 'z'] < ['b'] by normal list comparison
        offers = [("b", {"A": 1}, 10), ("a", {"A": 1}, 10), ("z", {"C": 1}, 0)]
        self.assertEqual(best_promotions({"A": 1, "C": 1}, offers), (10, ["a"]))
        offers = [("b", {"A": 1}, 10), ("a", {"A": 1}, 10), ("a2", {"C": 1}, 0)]
        self.assertEqual(best_promotions({"A": 1, "C": 1}, offers), (10, ["a"]))
        offers = [("b", {"A": 1}, 10), ("a", {"A": 1}, 4), ("c", {"B": 1}, 6)]
        self.assertEqual(best_promotions({"A": 1, "B": 1}, offers), (16, ["b", "c"]))

    def test_inputs_unchanged(self):
        cart = {"A": 2, "B": 1}
        offers = [("p", {"A": 1, "B": 1}, 5), ("q", {"A": 1}, 3)]
        c, o = copy.deepcopy(cart), copy.deepcopy(offers)
        best_promotions(cart, offers)
        self.assertEqual(cart, c)
        self.assertEqual(offers, o)

    def test_huge_quantities(self):
        cart = {"A": 10**18}
        offers = [("a", {"A": 10**18}, 7), ("b", {"A": 1}, 3)]
        self.assertEqual(best_promotions(cart, offers), (7, ["a"]))

    def test_max_offers_matches_brute_force(self):
        rng = random.Random(1)
        for _ in range(30):
            n = rng.randint(0, 10)
            cart = {k: rng.randint(0, 3) for k in "ABC"}
            offers = [
                ("o%02d" % i,
                 {k: rng.randint(1, 2) for k in rng.sample("ABC", rng.randint(1, 3))},
                 rng.choice([0, 5, 10, 10, 25]))
                for i in range(n)
            ]
            self.assertEqual(best_promotions(cart, offers), brute_force(cart, offers))

    def test_eighteen_offers(self):
        offers = [("o%02d" % i, {"A": 1}, i) for i in range(18)]
        self.assertEqual(best_promotions({"A": 5}, offers), (17 + 16 + 15 + 14 + 13, ["o13", "o14", "o15", "o16", "o17"]))

    def test_too_many_offers(self):
        offers = [("o%02d" % i, {"A": 1}, 1) for i in range(19)]
        with self.assertRaises(ValueError):
            best_promotions({"A": 1}, offers)


class BoundsTests(unittest.TestCase):
    def check_bad(self, cart, offers):
        with self.assertRaises(ValueError):
            best_promotions(cart, offers)

    def test_bad_discounts(self):
        for bad in (-1, True, False, 1.5, "5", None):
            self.check_bad({"A": 1}, [("a", {"A": 1}, bad)])

    def test_bad_counts(self):
        for bad in (0, -1, True, 1.0, "1", None):
            self.check_bad({"A": 1}, [("a", {"A": bad}, 5)])

    def test_bad_cart_quantities(self):
        for bad in (-1, True, 1.0, "1", None):
            self.check_bad({"A": bad}, [])

    def test_invalid_even_if_inapplicable(self):
        good = ("g", {"A": 1}, 5)
        self.check_bad({"A": 1}, [good, ("x", {"Z": 1}, -5)])
        self.check_bad({"A": 1}, [good, ("x", {"Z": 99}, True)])
        self.check_bad({"A": 1}, [good, ("x", {"Z": True}, 5)])

    def test_structure_errors(self):
        self.check_bad({"A": 1}, [("a", {}, 5)])
        self.check_bad({"A": 1}, [("a", {"A": 1}, 5), ("a", {"A": 1}, 6)])
        self.check_bad({"A": 1}, [(1, {"A": 1}, 5)])

    def test_zero_discount_and_zero_stock_valid(self):
        self.assertEqual(best_promotions({"A": 0}, [("a", {"A": 1}, 0)]), (0, []))


if __name__ == "__main__":
    unittest.main()
