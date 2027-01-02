import itertools
import unittest

from shop.pricing import SHIPPING_CENTS, order_total
from shop.receipts import receipt, refund


def ref_allocate(nets, tax):
    """Independent oracle: exact fractions, hand-ranked largest remainders."""
    goods = sum(nets)
    out = [0] * len(nets)
    if not tax or not goods:
        return out
    exact = [(tax * n, n) for n in nets]
    out = [e // goods for e, _ in exact]
    need = tax - sum(out)
    order = sorted((i for i, n in enumerate(nets) if n), key=lambda i: (-(exact[i][0] % goods), i))
    for i in order[:need]:
        out[i] += 1
    return out


def ref_refund(lines, rate, returned):
    """Independent oracle: enumerate units one by one."""
    rows = receipt(lines, rate)["rows"]
    amount = 0
    for (_, q), r, row in zip(lines, returned, rows):
        units = [row["total"] // q + (1 if k < row["total"] % q else 0) for k in range(q)]
        amount += sum(units[:r])
    return amount


class ReceiptTests(unittest.TestCase):
    def test_simple_receipt(self):
        r = receipt([(250, 2), (125, 4)], 12)
        self.assertEqual(r["net"], 1000)
        self.assertEqual(r["tax"], 120)
        self.assertEqual(r["shipping"], SHIPPING_CENTS)
        self.assertEqual(r["total"], 1619)
        self.assertEqual(r["rows"], [
            {"net": 500, "tax": 60, "total": 560},
            {"net": 500, "tax": 60, "total": 560},
        ])

    def test_empty(self):
        self.assertEqual(receipt([], 10), {"net": 0, "tax": 0, "shipping": SHIPPING_CENTS,
                                           "total": SHIPPING_CENTS, "rows": []})
        self.assertEqual(refund([], 10, []), 0)

    def test_exact_tie_goes_to_earlier_index(self):
        # three equal lines of 1 cent at 100%: tax 1, nets 1 each -> remainders tie
        r = receipt([(1, 1)] * 3, 33)  # tax = (99+50)//100 = 1
        self.assertEqual([x["tax"] for x in r["rows"]], [1, 0, 0])
        r = receipt([(5, 3), (5, 3)], 10)
        self.assertEqual([x["total"] for x in r["rows"]], [17, 16])

    def test_zero_net_lines_get_no_tax(self):
        r = receipt([(0, 5), (100, 0), (3, 1), (3, 1)], 50)
        self.assertEqual([x["tax"] for x in r["rows"]], [0, 0, 2, 1])
        self.assertEqual(r["rows"][0], {"net": 0, "tax": 0, "total": 0})

    def test_bulk_boundary(self):
        self.assertEqual(receipt([(100, 9)], 0)["net"], 900)
        self.assertEqual(receipt([(100, 10)], 0)["net"], 900)
        self.assertEqual(receipt([(100, 11)], 0)["net"], 990)
        self.assertEqual(receipt([(1, 10)], 0)["net"], 9)  # 9.0 exact
        self.assertEqual(receipt([(5, 10)], 0)["net"], 45)  # 45.0
        self.assertEqual(receipt([(1, 15)], 0)["net"], 14)  # 13.5 -> 14

    def test_shipping_boundary(self):
        for goods, shipping in ((4999, SHIPPING_CENTS), (5000, 0), (5001, 0), (0, SHIPPING_CENTS)):
            r = receipt([(goods, 1)], 0)
            self.assertEqual(r["shipping"], shipping)
            self.assertEqual(r["total"], goods + shipping)
        # shipping depends on untaxed goods: 4999 at 10% is taxed above 5000 but still ships
        r = receipt([(4999, 1)], 10)
        self.assertEqual(r["shipping"], SHIPPING_CENTS)
        self.assertEqual(r["total"], order_total([(4999, 1)], 10))

    def test_rate_bounds_and_large_ints(self):
        for rate in (0, 100):
            r = receipt([(10**18, 10**6)], rate)
            self.assertEqual(r["total"], order_total([(10**18, 10**6)], rate))
            self.assertEqual(sum(x["total"] for x in r["rows"]), r["net"] + r["tax"])

    def test_exhaustive_small_baskets(self):
        units = [0, 1, 3, 7]
        qtys = [0, 1, 2, 10]
        line_opts = list(itertools.product(units, qtys))
        for n in (1, 2, 3):
            for lines in itertools.product(line_opts, repeat=n):
                lines = list(lines)
                for rate in (0, 1, 7, 33, 50, 99, 100):
                    r = receipt(lines, rate)
                    nets = [x["net"] for x in r["rows"]]
                    self.assertEqual([x["tax"] for x in r["rows"]], ref_allocate(nets, r["tax"]))
                    self.assertEqual(r["total"], order_total(lines, rate))
                    self.assertEqual(sum(x["total"] for x in r["rows"]) + r["shipping"], r["total"])
                    for x in r["rows"]:
                        self.assertEqual(x["total"], x["net"] + x["tax"])
                        if x["net"] == 0:
                            self.assertEqual(x["tax"], 0)

    def test_checkout_parity_around_thresholds(self):
        for goods in range(4990, 5010):
            for rate in (0, 5, 10, 100):
                lines = [(goods - 1, 1), (1, 1)]
                self.assertEqual(receipt(lines, rate)["total"], order_total(lines, rate))
        for unit in range(1, 60):
            for qty in (9, 10, 11):
                for rate in (0, 13):
                    self.assertEqual(receipt([(unit, qty)], rate)["total"], order_total([(unit, qty)], rate))


class RefundTests(unittest.TestCase):
    def test_regression_two_identical_lines(self):
        lines = [(5, 3), (5, 3)]
        self.assertEqual([x["total"] for x in receipt(lines, 10)["rows"]], [17, 16])
        self.assertEqual(refund(lines, 10, [2, 1]), 18)

    def test_full_return_is_goods_plus_tax_without_shipping(self):
        lines = [(250, 2), (125, 4), (1, 15)]
        r = receipt(lines, 12)
        self.assertEqual(refund(lines, 12, [q for _, q in lines]), r["net"] + r["tax"])

    def test_no_return(self):
        self.assertEqual(refund([(5, 3)], 10, [0]), 0)

    def test_discount_is_kept(self):
        # 10 units at 100 -> 900 net; returning one unit refunds 90, not 100
        self.assertEqual(refund([(100, 10)], 0, [1]), 90)

    def test_zero_quantity_line(self):
        self.assertEqual(refund([(5, 0), (5, 2)], 0, [0, 1]), 5)

    def test_exhaustive_against_unit_oracle(self):
        qtys = [0, 1, 2, 3, 10]
        for lines in itertools.product(itertools.product([0, 1, 5], qtys), repeat=2):
            lines = list(lines)
            for rate in (0, 10, 55):
                for returned in itertools.product(*[range(q + 1) for _, q in lines]):
                    self.assertEqual(refund(lines, rate, list(returned)),
                                     ref_refund(lines, rate, returned))

    def test_partial_returns_are_monotonic_and_bounded(self):
        lines = [(5, 3), (7, 11), (1, 4)]
        total = refund(lines, 10, [3, 11, 4])
        prev = 0
        for k in range(4):
            cur = refund(lines, 10, [k, 0, 0])
            self.assertGreaterEqual(cur, prev)
            prev = cur
        self.assertLessEqual(prev, total)


class ValidationTests(unittest.TestCase):
    def bad(self, *args):
        with self.assertRaises(ValueError):
            refund(*args) if len(args) == 3 else receipt(*args)

    def test_receipt_rejections(self):
        for lines in ([(True, 1)], [(1, True)], [(1.0, 1)], [(1, 1.5)], [("1", 1)],
                      [(-1, 1)], [(1, -1)], [(1,)], [(1, 2, 3)], [5], None, 5):
            self.bad(lines, 10)
        for rate in (-1, 101, True, 10.0, "10", None):
            self.bad([(1, 1)], rate)

    def test_refund_rejections(self):
        lines = [(5, 3), (5, 3)]
        for returned in ([1], [1, 1, 1], [4, 0], [-1, 0], [True, 0], [1.0, 0], ["1", 0], None, 1):
            self.bad(lines, 10, returned)
        self.bad([(5, 0)], 10, [1])
        self.bad([(5, 3)], 101, [1])
        self.bad([(5, True)], 10, [1])


if __name__ == "__main__":
    unittest.main()
