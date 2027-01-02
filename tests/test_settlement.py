import itertools
import random
import unittest
from fractions import Fraction

from shop.pricing import order_total
from shop.settlement import plan_refund, settle

LINES = [(1000, 2)]  # 2000 goods -> total 2000 + 499 shipping at 0% tax


def reference_total(lines, rate):
    """Independent restatement of checkout: bulk 10% off at 10+, free shipping on goods >= 5000."""
    goods = 0
    for unit, qty in lines:
        line = unit * qty
        goods += line if qty < 10 else (line * 9 + 5) // 10
    tax = (goods * rate + 50) // 100
    return goods + tax + (0 if goods >= 5000 else 499)


def reference_plan(balances, amount):
    total = sum(balances.values())
    ideal = {k: Fraction(amount * v, total) for k, v in balances.items()} if total else {}
    out = {k: int(x) for k, x in ideal.items()}
    left = amount - sum(out.values())
    for k in sorted(ideal, key=lambda k: (-(ideal[k] - out[k]), k))[:left]:
        out[k] += 1
    return out if total else {k: 0 for k in balances}


class PlanRefundTests(unittest.TestCase):
    def test_regression(self):
        self.assertEqual(plan_refund({"VISA": 86, "CASH": 43, "GIFT": 43}, 37),
                         {"VISA": 19, "CASH": 9, "GIFT": 9})

    def test_exhaustive_small(self):
        for values in itertools.product(range(5), repeat=3):
            balances = dict(zip("abc", values))
            for amount in range(sum(values) + 1):
                got = plan_refund(balances, amount)
                self.assertEqual(got, reference_plan(balances, amount))
                self.assertEqual(sum(got.values()), amount)
                for k, v in got.items():
                    self.assertTrue(0 <= v <= balances[k])

    def test_ties_by_ascending_key(self):
        self.assertEqual(plan_refund({"b": 1, "a": 1, "c": 1}, 2), {"a": 1, "b": 1, "c": 0})

    def test_zero_and_full(self):
        b = {"x": 5, "y": 0}
        self.assertEqual(plan_refund(b, 0), {"x": 0, "y": 0})
        self.assertEqual(plan_refund(b, 5), {"x": 5, "y": 0})
        self.assertEqual(plan_refund({}, 0), {})

    def test_huge_values(self):
        big = 10 ** 60
        got = plan_refund({"a": big, "b": 2 * big}, big + 1)
        self.assertEqual(sum(got.values()), big + 1)
        self.assertEqual(got, reference_plan({"a": big, "b": 2 * big}, big + 1))

    def test_invalid(self):
        for balances, amount in [
            ({"a": 1}, -1), ({"a": 1}, 2), ({"a": 1}, True), ({"a": 1}, 1.0),
            ({"a": -1}, 0), ({"a": True}, 0), ({"a": 1.0}, 0), ({"bad key": 1}, 0),
            ({"": 1}, 0), ({1: 1}, 0), ([("a", 1)], 0), (None, 0),
        ]:
            with self.assertRaises(ValueError, msg=(balances, amount)):
                plan_refund(balances, amount)

    def test_input_not_mutated(self):
        b = {"a": 3, "b": 4}
        plan_refund(b, 3)
        self.assertEqual(b, {"a": 3, "b": 4})


class CheckoutParityTests(unittest.TestCase):
    def test_shipping_boundary_pre_tax(self):
        # goods 4999 -> shipping charged; goods 5000 -> free; tax never moves the threshold.
        for goods in (4998, 4999, 5000, 5001):
            for rate in (0, 7, 100):
                total = settle([(goods, 1)], rate, [])["total"]
                self.assertEqual(total, order_total([(goods, 1)], rate))
                self.assertEqual(total, reference_total([(goods, 1)], rate))
        self.assertEqual(settle([(4999, 1)], 0, [])["total"], 5498)
        self.assertEqual(settle([(5000, 1)], 0, [])["total"], 5000)
        # 4600 goods + 10% tax = 5060 post-tax, yet shipping is still charged (pre-tax basis).
        self.assertEqual(settle([(4600, 1)], 10, [])["total"], 5060 + 499)

    def test_bulk_boundary(self):
        for qty in (8, 9, 10, 11):
            for unit in (1, 5, 55, 556):
                for rate in (0, 13, 100):
                    got = settle([(unit, qty)], rate, [])["total"]
                    self.assertEqual(got, order_total([(unit, qty)], rate))
                    self.assertEqual(got, reference_total([(unit, qty)], rate))

    def test_bulk_and_shipping_together(self):
        # 10 x 556 = 5560 -> 5004 after discount (free shipping); 9 x 556 = 5004 undiscounted.
        self.assertEqual(settle([(556, 10)], 0, [])["total"], 5004)
        self.assertEqual(settle([(555, 10)], 0, [])["total"], 4995 + 499)

    def test_empty_and_zero_quantity(self):
        self.assertEqual(settle([], 5, [])["total"], 499)
        self.assertEqual(settle([(100, 0)], 5, [])["total"], 499)


class SettleTests(unittest.TestCase):
    def test_basic_flow(self):
        events = [("e1", "pay", "VISA", 1000), ("e2", "pay", "CASH", 500),
                  ("e3", "refund", "VISA", 300)]
        r = settle(LINES, 0, events)
        self.assertEqual(r["total"], 2499)
        self.assertEqual(r["paid"], 1200)
        self.assertEqual(r["due"], 1299)
        self.assertEqual(r["balances"], {"VISA": 700, "CASH": 500})
        self.assertEqual(r["history"], [("e1", 1000, 1499), ("e2", 1500, 999), ("e3", 1200, 1299)])
        self.assertEqual(set(r), {"total", "paid", "due", "balances", "history"})

    def test_zero_balance_kept(self):
        r = settle(LINES, 0, [("a", "pay", "X", 5), ("b", "refund", "X", 5)])
        self.assertEqual(r["balances"], {"X": 0})
        self.assertEqual(r["paid"], 0)

    def test_replay_ignored(self):
        e = ("a", "pay", "X", 5)
        r = settle(LINES, 0, [e, e, ("b", "pay", "X", 1), e])
        self.assertEqual(r["paid"], 6)
        self.assertEqual([h[0] for h in r["history"]], ["a", "b"])

    def test_conflicting_reuse(self):
        for other in [("a", "pay", "X", 6), ("a", "pay", "Y", 5), ("a", "refund", "X", 5)]:
            with self.assertRaises(ValueError):
                settle(LINES, 0, [("a", "pay", "X", 5), other])

    def test_overpay_and_refund_limits(self):
        with self.assertRaises(ValueError):
            settle(LINES, 0, [("a", "pay", "X", 2500)])
        self.assertEqual(settle(LINES, 0, [("a", "pay", "X", 2499)])["due"], 0)
        with self.assertRaises(ValueError):  # refund exceeds that tender's net paid
            settle(LINES, 0, [("a", "pay", "X", 10), ("b", "pay", "Y", 10), ("c", "refund", "X", 11)])
        with self.assertRaises(ValueError):  # no intermediate overpayment even if refunded later
            settle(LINES, 0, [("a", "pay", "X", 2499), ("b", "pay", "X", 1), ("c", "refund", "X", 1)])
        with self.assertRaises(ValueError):
            settle(LINES, 0, [("a", "refund", "X", 1)])

    def test_invalid_inputs(self):
        ok = [("a", "pay", "X", 1)]
        bad_lines = [[(0, 1)], [(-1, 1)], [(True, 1)], [(1.0, 1)], [(1, -1)], [(1, True)],
                     [(1, 1.0)], [(1, 1, 1)], [5], "x", None]
        for lines in bad_lines:
            with self.assertRaises(ValueError, msg=lines):
                settle(lines, 0, ok)
        for rate in (-1, 101, True, 1.5, "5", None):
            with self.assertRaises(ValueError, msg=rate):
                settle(LINES, rate, ok)
        bad_events = [
            ("", "pay", "X", 1), ("a" * 33, "pay", "X", 1), ("a b", "pay", "X", 1),
            ("é", "pay", "X", 1), ("a\n", "pay", "X", 1), ("a", "PAY", "X", 1),
            ("a", "pay", "", 1), ("a", "pay", "X_", 1), ("a", "pay", "X", 0),
            ("a", "pay", "X", -1), ("a", "pay", "X", True), ("a", "pay", "X", 1.0),
            ("a", "pay", "X"), ["a", "pay", "X", 1], ("a", "pay", "X", "1"), (1, "pay", "X", 1),
        ]
        for event in bad_events:
            with self.assertRaises(ValueError, msg=event):
                settle(LINES, 0, [event])
        with self.assertRaises(ValueError):
            settle(LINES, 0, None)

    def test_replay_still_validated(self):
        with self.assertRaises(ValueError):
            settle(LINES, 0, [("a", "pay", "X", 1), ("a", "pay", "X", True)])

    def test_inputs_not_mutated(self):
        lines = [(1000, 2)]
        events = [("a", "pay", "X", 5), ("a", "pay", "X", 5)]
        settle(lines, 0, events)
        self.assertEqual(lines, [(1000, 2)])
        self.assertEqual(events, [("a", "pay", "X", 5), ("a", "pay", "X", 5)])

    def test_boundary_lengths(self):
        r = settle(LINES, 0, [("a" * 32, "pay", "-" * 32, 1)])
        self.assertEqual(r["balances"], {"-" * 32: 1})

    def test_huge_values(self):
        big = 10 ** 40
        total = settle([(big, 3)], 100, [])["total"]
        r = settle([(big, 3)], 100, [("a", "pay", "X", total), ("b", "refund", "X", total - 1)])
        self.assertEqual(r["paid"], 1)
        self.assertEqual(r["due"], total - 1)

    def test_mixed_sequences_conserve_cents(self):
        rng = random.Random(1234)
        for _ in range(300):
            lines = [(rng.randint(1, 900), rng.randint(0, 12)) for _ in range(rng.randint(0, 3))]
            rate = rng.randint(0, 100)
            total = reference_total(lines, rate)
            events, ledger, seen = [], {}, {}
            for n in range(rng.randint(0, 25)):
                tender = rng.choice(["A", "B", "c-1"])
                if rng.random() < 0.15 and seen:
                    eid = rng.choice(list(seen))
                    events.append(seen[eid])  # replay
                    continue
                paid = sum(ledger.values())
                if rng.random() < 0.6:
                    room = total - paid
                    if room < 1:
                        continue
                    ev = (f"e{n}", "pay", tender, rng.randint(1, room))
                    ledger[tender] = ledger.get(tender, 0) + ev[3]
                else:
                    have = ledger.get(tender, 0)
                    if have < 1:
                        continue
                    ev = (f"e{n}", "refund", tender, rng.randint(1, have))
                    ledger[tender] -= ev[3]
                seen[ev[0]] = ev
                events.append(ev)
            r = settle(lines, rate, events)
            self.assertEqual(r["total"], total)
            self.assertEqual(r["balances"], ledger)
            self.assertEqual(r["paid"], sum(ledger.values()))
            self.assertEqual(r["paid"] + r["due"], total)
            self.assertEqual(len(r["history"]), len(seen))
            for _, paid, due in r["history"]:
                self.assertTrue(0 <= paid <= total)
                self.assertEqual(paid + due, total)
            if r["paid"]:
                amount = rng.randint(0, r["paid"])
                plan = plan_refund(r["balances"], amount)
                self.assertEqual(sum(plan.values()), amount)
                follow = [(f"r{i}", "refund", k, v) for i, (k, v) in enumerate(plan.items()) if v]
                after = settle(lines, rate, events + follow)
                self.assertEqual(after["paid"], r["paid"] - amount)


if __name__ == "__main__":
    unittest.main()
