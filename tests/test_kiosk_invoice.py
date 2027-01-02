import itertools
import unittest
from fractions import Fraction

from shop.kiosk_invoice import invoice
from shop.pricing import order_total, subtotal, with_tax  # checkout reference (tests only)


def reference_allocation(nets, tax):
    """Independent brute force: the allocation with minimal squared distance to
    the exact quotas, among all allocations summing to tax using floor/ceil,
    preferring earlier indexes to receive the extra cent on ties."""
    goods = sum(nets)
    if goods == 0:
        return [0] * len(nets)
    quotas = [Fraction(n * tax, goods) for n in nets]
    floors = [q.numerator // q.denominator for q in quotas]
    extra = tax - sum(floors)
    frac = [q - f for q, f in zip(quotas, floors)]
    best = None
    for pick in itertools.combinations(range(len(nets)), extra):
        if any(nets[i] == 0 for i in pick):
            continue
        key = (-sum(frac[i] for i in pick), pick)
        if best is None or key < best[0]:
            best = (key, pick)
    res = list(floors)
    for i in best[1]:
        res[i] += 1
    return res


class InvoiceTests(unittest.TestCase):
    def test_empty_basket(self):
        self.assertEqual(
            invoice([], 20),
            {"subtotal": 0, "tax": 0, "shipping": 499, "total": 499, "rows": []},
        )

    def test_simple(self):
        r = invoice([(1000, 4)], 12)
        self.assertEqual(r["subtotal"], 4000)
        self.assertEqual(r["tax"], 480)
        self.assertEqual(r["shipping"], 499)
        self.assertEqual(r["total"], 4979)
        self.assertEqual(r["rows"], [{"net": 4000, "tax": 480, "total": 4480}])

    def test_bulk_discount_threshold_and_rounding(self):
        self.assertEqual(invoice([(100, 9)], 0)["rows"][0]["net"], 900)
        self.assertEqual(invoice([(100, 10)], 0)["rows"][0]["net"], 900)
        self.assertEqual(invoice([(100, 11)], 0)["rows"][0]["net"], 990)
        self.assertEqual(invoice([(1, 15)], 0)["rows"][0]["net"], 14)  # 13.5 up
        self.assertEqual(invoice([(3, 11)], 0)["rows"][0]["net"], 30)
        self.assertEqual(invoice([(1, 10)], 0)["rows"][0]["net"], 9)
        self.assertEqual(invoice([(200, 10)], 0)["rows"][0]["net"], 1800)

    def test_tax_rounds_half_up_on_whole_subtotal(self):
        self.assertEqual(invoice([(125, 1)], 10)["tax"], 13)  # 12.5 -> 13
        self.assertEqual(invoice([(124, 1)], 10)["tax"], 12)

    def test_free_shipping_uses_pre_tax_discounted_subtotal(self):
        # 4999 pre-tax: tax pushes total above 5000 but shipping still charged.
        r = invoice([(4999, 1)], 50)
        self.assertEqual(r["shipping"], 499)
        self.assertEqual(invoice([(5000, 1)], 50)["shipping"], 0)
        # discount takes 5500 down to 4950: pays shipping
        self.assertEqual(invoice([(550, 10)], 0)["subtotal"], 4950)
        self.assertEqual(invoice([(550, 10)], 0)["shipping"], 499)
        self.assertEqual(invoice([(556, 10)], 0)["shipping"], 0)  # 5004

    def test_zero_rows_pay_no_tax_and_no_shipping_allocation(self):
        r = invoice([(0, 5), (100, 0), (333, 1), (333, 1), (334, 1)], 7)
        self.assertEqual(r["rows"][0], {"net": 0, "tax": 0, "total": 0})
        self.assertEqual(r["rows"][1], {"net": 0, "tax": 0, "total": 0})
        self.assertEqual(sum(x["tax"] for x in r["rows"]), r["tax"])
        self.assertEqual(sum(x["total"] for x in r["rows"]), r["subtotal"] + r["tax"])

    def test_ties_go_to_earlier_index(self):
        # three equal rows of 1, tax 1 (rate 50%: (3*50+50)//100 = 2)
        r = invoice([(1, 1), (1, 1), (1, 1)], 50)
        self.assertEqual(r["tax"], 2)
        self.assertEqual([x["tax"] for x in r["rows"]], [1, 1, 0])

    def test_matches_checkout_exhaustively(self):
        units = [0, 1, 7, 333, 550, 1999]
        qtys = [0, 1, 9, 10, 25]
        for rate in (0, 1, 7, 8, 50, 99, 100):
            for n in (1, 2):
                for combo in itertools.product(itertools.product(units, qtys), repeat=n):
                    lines = list(combo)
                    r = invoice(lines, rate)
                    self.assertEqual(r["total"], order_total(lines, rate), (lines, rate))
                    self.assertEqual(r["subtotal"], subtotal(lines))
                    self.assertEqual(r["tax"], with_tax(subtotal(lines), rate) - subtotal(lines))

    def test_allocation_matches_independent_brute_force(self):
        for nets in itertools.product(range(0, 6), repeat=3):
            for rate in (0, 13, 33, 50, 77, 100):
                lines = [(n, 1) for n in nets]
                r = invoice(lines, rate)
                self.assertEqual(
                    [x["tax"] for x in r["rows"]],
                    reference_allocation(list(nets), r["tax"]),
                    (nets, rate),
                )

    def test_huge_integers_exact(self):
        big = 10 ** 60 + 7
        r = invoice([(big, 3), (big, 10)], 100)
        self.assertEqual(r["tax"], r["subtotal"])
        self.assertEqual(sum(x["tax"] for x in r["rows"]), r["tax"])
        self.assertEqual(r["shipping"], 0)
        self.assertTrue(all(isinstance(v, int) for v in r.values() if not isinstance(v, list)))

    def test_inputs_not_mutated(self):
        lines = [(100, 2), (5, 20)]
        invoice(lines, 10)
        self.assertEqual(lines, [(100, 2), (5, 20)])

    def test_invalid_inputs(self):
        bad = [
            ([(1.5, 1)], 10), ([(1, 1.0)], 10), ([(True, 1)], 10), ([(1, True)], 10),
            ([(-1, 1)], 10), ([(1, -1)], 10), ([(1, 1, 1)], 10), ([(1,)], 10),
            ([(1, 1)], -1), ([(1, 1)], 101), ([(1, 1)], 10.0), ([(1, 1)], True),
            ([(1, 1)], "10"), (None, 10), ([5], 10), ([(1, 1)], None),
        ]
        for lines, rate in bad:
            with self.assertRaises(ValueError, msg=(lines, rate)):
                invoice(lines, rate)


if __name__ == "__main__":
    unittest.main()
