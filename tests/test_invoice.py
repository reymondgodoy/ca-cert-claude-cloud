import copy
import itertools
import unittest
from fractions import Fraction

from shop.invoice import apportion, build_invoice
from shop.pricing import bulk_price, order_total


def reference_apportion(cents, weights):
    total = sum(weights)
    exact = [Fraction(cents * w, total) for w in weights]
    shares = [int(x) for x in exact]
    order = sorted(range(len(weights)), key=lambda i: (-(exact[i] - shares[i]), i))
    for i in order[: cents - sum(shares)]:
        shares[i] += 1
    return shares


class ApportionTests(unittest.TestCase):
    def test_exhaustive_small_allocations_conserve_and_match_reference(self):
        for n in range(1, 5):
            for weights in itertools.product(range(4), repeat=n):
                for cents in range(0, 9):
                    if sum(weights) == 0:
                        continue
                    got = apportion(cents, weights)
                    self.assertEqual(sum(got), cents, (cents, weights))
                    self.assertEqual(got, reference_apportion(cents, weights), (cents, weights))
                    for share, w in zip(got, weights):
                        if w == 0:
                            self.assertEqual(share, 0)

    def test_ties_go_to_earlier_input(self):
        self.assertEqual(apportion(1, [1, 1, 1]), [1, 0, 0])
        self.assertEqual(apportion(2, [1, 1, 1]), [1, 1, 0])

    def test_all_zero_weights(self):
        self.assertEqual(apportion(0, [0, 0]), [0, 0])
        self.assertEqual(apportion(0, []), [])
        with self.assertRaises(ValueError):
            apportion(1, [0, 0])

    def test_invalid_input(self):
        for cents, weights in [(-1, [1]), (True, [1]), (1.0, [1]), (1, [-1]), (1, [True]), (1, ["1"]), (1, 5)]:
            with self.assertRaises(ValueError, msg=(cents, weights)):
                apportion(cents, weights)

    def test_does_not_mutate(self):
        weights = [3, 1, 2]
        apportion(5, weights)
        self.assertEqual(weights, [3, 1, 2])


def money(invoice):
    return sum(u["net"] + u["tax"] for u in invoice["units"]) + invoice["shipping"]


class BuildInvoiceTests(unittest.TestCase):
    def test_conserves_cents_and_preserves_order(self):
        lines = [("B", 556, 10), ("A", 333, 3), ("C", 1, 1)]
        inv = build_invoice(lines, 7, 101)
        self.assertEqual([u["sku"] for u in inv["units"]], ["B"] * 10 + ["A"] * 3 + ["C"])
        self.assertEqual(money(inv), inv["total"])
        self.assertEqual(set(inv), {"units", "shipping", "total"})

    def test_matches_order_total_without_discount(self):
        for lines in ([("A", 1000, 4)], [("A", 556, 10)], [("A", 4999, 1)], [("A", 5000, 1)], [("A", 1, 9), ("B", 7, 13)]):
            for rate in (0, 5, 10, 100):
                inv = build_invoice(lines, rate, 0)
                self.assertEqual(inv["total"], order_total([(u, q) for _, u, q in lines], rate))

    def test_shipping_boundary_on_discounted_subtotal(self):
        self.assertEqual(build_invoice([("A", 5000, 1)], 0, 0)["shipping"], 0)
        self.assertEqual(build_invoice([("A", 5000, 1)], 0, 1)["shipping"], 499)
        self.assertEqual(build_invoice([("A", 4999, 1)], 0, 0)["shipping"], 499)
        self.assertEqual(build_invoice([("A", 5001, 1)], 0, 1)["shipping"], 0)

    def test_bulk_threshold(self):
        nine = build_invoice([("A", 100, 9)], 0, 0)
        ten = build_invoice([("A", 100, 10)], 0, 0)
        self.assertEqual(sum(u["net"] for u in nine["units"]), 900)
        self.assertEqual(sum(u["net"] for u in ten["units"]), bulk_price(100, 10))
        self.assertEqual(sum(u["net"] for u in ten["units"]), 900)
        eleven = build_invoice([("A", 3, 11)], 0, 0)
        self.assertEqual(sum(u["net"] for u in eleven["units"]), 30)

    def test_discount_spread_by_line_totals(self):
        inv = build_invoice([("A", 100, 1), ("B", 100, 1), ("C", 100, 1)], 0, 100)
        self.assertEqual([u["net"] for u in inv["units"]], [66, 67, 67])

    def test_full_discount(self):
        inv = build_invoice([("A", 100, 2), ("B", 0, 3)], 10, 200)
        self.assertEqual([u["net"] for u in inv["units"]], [0] * 5)
        self.assertEqual(inv["total"], 499)
        self.assertEqual(money(inv), inv["total"])

    def test_tax_ties_round_half_up_and_allocate_by_net(self):
        inv = build_invoice([("A", 5, 1)], 10, 0)  # 0.5 -> 1
        self.assertEqual(inv["units"][0]["tax"], 1)
        inv = build_invoice([("A", 1, 1), ("B", 1, 1)], 25, 0)  # 0.5 -> 1, tie to first unit
        self.assertEqual([u["tax"] for u in inv["units"]], [1, 0])
        self.assertEqual(money(inv), inv["total"])

    def test_sweep_conservation(self):
        for discount in range(0, 30, 7):
            for rate in (0, 3, 50, 100):
                lines = [("A", 7, 2), ("B", 3, 11), ("C", 0, 4)]
                inv = build_invoice(lines, rate, discount)
                self.assertEqual(money(inv), inv["total"])

    def test_invalid_input(self):
        ok = [("A", 100, 1)]
        bad_lines = [
            [], "A", [("A", 1)], [("a", 1, 1)], [("", 1, 1)], [("A-1", 1, 1)], [("É", 1, 1)],
            [("A", 1, 0)], [("A", -1, 1)], [("A", True, 1)], [("A", 1, True)], [("A", 1.5, 1)],
            [("A", 1, 1), ("A", 2, 2)], [(1, 1, 1)], None,
        ]
        for lines in bad_lines:
            with self.assertRaises(ValueError, msg=lines):
                build_invoice(lines, 0, 0)
        for rate in (-1, 101, True, 5.0, "5", None):
            with self.assertRaises(ValueError, msg=rate):
                build_invoice(ok, rate, 0)
        for discount in (-1, 101, True, 1.0, None):
            with self.assertRaises(ValueError, msg=discount):
                build_invoice(ok, 0, discount)

    def test_inputs_not_mutated(self):
        lines = [["A", 100, 2], ("B", 5, 1)]
        before = copy.deepcopy(lines)
        build_invoice(lines, 10, 3)
        self.assertEqual(lines, before)


if __name__ == "__main__":
    unittest.main()
