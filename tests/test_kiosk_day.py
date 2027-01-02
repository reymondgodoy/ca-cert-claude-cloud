import copy
import unittest

from shop.kiosk_day import reconcile
from shop.kiosk_export import read_events, write_events
from shop.kiosk_invoice import invoice


def S(e, s, a):
    return (e, "sale", s, a)


class ReconcileTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(reconcile([]), {"cash": 0, "card": 0, "due": 0, "sales": {}})

    def test_regression_mixed_tender_partial_return(self):
        r = reconcile([
            ("e1", "sale", "s1", 1379),
            ("e2", "cash", "s1", 506),
            ("e3", "card", "s1", 873),
            ("e4", "return", "s1", 649),
        ])
        self.assertEqual((r["cash"], r["card"], r["due"]), (0, 730, 0))
        self.assertEqual(
            r["sales"]["s1"],
            {"cash": 0, "card": 730, "due": 0, "returned": 649, "voided": False},
        )

    def test_partial_payments_leave_due(self):
        r = reconcile([S("e1", "a", 1000), ("e2", "cash", "a", 300), ("e3", "card", "a", 200)])
        self.assertEqual((r["cash"], r["card"], r["due"]), (300, 200, 500))

    def test_overpayment_rejected(self):
        with self.assertRaises(ValueError):
            reconcile([S("e1", "a", 100), ("e2", "cash", "a", 101)])
        with self.assertRaises(ValueError):
            reconcile([S("e1", "a", 100), ("e2", "cash", "a", 60), ("e3", "card", "a", 41)])
        with self.assertRaises(ValueError):  # paying a settled sale
            reconcile([S("e1", "a", 100), ("e2", "cash", "a", 100), ("e3", "cash", "a", 1)])

    def test_returns_cash_first_then_card(self):
        base = [S("e1", "a", 1000), ("e2", "cash", "a", 400), ("e3", "card", "a", 600)]
        r = reconcile(base + [("e4", "return", "a", 300)])
        self.assertEqual((r["cash"], r["card"]), (100, 600))
        r = reconcile(base + [("e4", "return", "a", 300), ("e5", "return", "a", 300)])
        self.assertEqual((r["cash"], r["card"]), (0, 400))
        r = reconcile(base + [("e4", "return", "a", 1000)])
        self.assertEqual((r["cash"], r["card"], r["due"]), (0, 0, 0))
        self.assertEqual(r["sales"]["a"]["returned"], 1000)

    def test_return_limits(self):
        base = [S("e1", "a", 1000), ("e2", "cash", "a", 1000)]
        with self.assertRaises(ValueError):
            reconcile(base + [("e3", "return", "a", 1001)])
        with self.assertRaises(ValueError):
            reconcile(base + [("e3", "return", "a", 600), ("e4", "return", "a", 401)])
        with self.assertRaises(ValueError):  # unsettled
            reconcile([S("e1", "a", 1000), ("e2", "cash", "a", 999), ("e3", "return", "a", 1)])
        with self.assertRaises(ValueError):  # unpaid
            reconcile([S("e1", "a", 1000), ("e2", "return", "a", 1)])
        with self.assertRaises(ValueError):  # no payment after a return
            reconcile(base + [("e3", "return", "a", 1), ("e4", "card", "a", 1)])

    def test_void(self):
        r = reconcile([S("e1", "a", 500), S("e2", "b", 200), ("e3", "void", "a", 0)])
        self.assertEqual(r["due"], 200)
        self.assertEqual(r["sales"]["a"], {"cash": 0, "card": 0, "due": 0, "returned": 0, "voided": True})
        self.assertFalse(r["sales"]["b"]["voided"])

    def test_void_restrictions(self):
        with self.assertRaises(ValueError):  # paid sale
            reconcile([S("e1", "a", 500), ("e2", "cash", "a", 1), ("e3", "void", "a", 0)])
        with self.assertRaises(ValueError):  # nonzero amount
            reconcile([S("e1", "a", 500), ("e2", "void", "a", 5)])
        for kind, amount in (("cash", 1), ("card", 1), ("return", 1), ("void", 0)):
            with self.assertRaises(ValueError, msg=kind):
                reconcile([S("e1", "a", 500), ("e2", "void", "a", 0), ("e3", kind, "a", amount)])

    def test_identical_replay_is_applied_once(self):
        ev = [S("e1", "a", 100), ("e2", "cash", "a", 60), ("e2", "cash", "a", 60), S("e1", "a", 100)]
        r = reconcile(ev)
        self.assertEqual((r["cash"], r["due"]), (60, 40))

    def test_conflicting_event_ids_rejected(self):
        for second in (("e1", "sale", "a", 101), ("e1", "sale", "b", 100), ("e1", "cash", "a", 100)):
            with self.assertRaises(ValueError):
                reconcile([S("e1", "a", 100), second])

    def test_duplicate_sale_and_future_references(self):
        with self.assertRaises(ValueError):
            reconcile([S("e1", "a", 100), S("e2", "a", 100)])
        with self.assertRaises(ValueError):
            reconcile([("e1", "cash", "a", 10), S("e2", "a", 100)])
        with self.assertRaises(ValueError):
            reconcile([S("e1", "a", 100), ("e2", "cash", "b", 10)])

    def test_invalid_events(self):
        bad = [
            ("e1", "sale", "a", 0), ("e1", "sale", "a", -1), ("e1", "sale", "a", 1.0),
            ("e1", "sale", "a", True), ("e1", "refund", "a", 1), ("1e", "sale", "a", 1),
            ("e1", "sale", "", 1), ("e 1", "sale", "a", 1), ("e" * 33, "sale", "a", 1),
            ("e1", "sale", "a"), ("e1", "sale", "a", 1, 2), ("é1", "sale", "a", 1), "e1",
            (1, "sale", "a", 1),
        ]
        for ev in bad:
            with self.assertRaises(ValueError, msg=ev):
                reconcile([ev])
        with self.assertRaises(ValueError):
            reconcile(None)

    def test_inputs_not_mutated_and_result_independent(self):
        ev = [S("e1", "a", 100), ("e2", "cash", "a", 100)]
        snapshot = copy.deepcopy(ev)
        r = reconcile(ev)
        self.assertEqual(ev, snapshot)
        r["sales"]["a"]["cash"] = 5
        self.assertEqual(reconcile(ev)["sales"]["a"]["cash"], 100)

    def test_large_amounts(self):
        big = 10 ** 50
        r = reconcile([S("e1", "a", big), ("e2", "card", "a", big), ("e3", "return", "a", 1)])
        self.assertEqual(r["card"], big - 1)

    def test_integration_orders_to_day_via_csv(self):
        inv_a = invoice([(1000, 4), (250, 12)], 8)["total"]  # free shipping
        inv_b = invoice([(199, 1)], 8)["total"]              # pays shipping
        inv_c = invoice([(300, 2)], 8)["total"]
        events = [
            ("ev1", "sale", "ord1", inv_a),
            ("ev2", "sale", "ord2", inv_b),
            ("ev3", "sale", "ord3", inv_c),
            ("ev4", "cash", "ord1", 2000),
            ("ev5", "card", "ord1", inv_a - 2000),
            ("ev6", "card", "ord2", 100),
            ("ev7", "void", "ord3", 0),
            ("ev8", "return", "ord1", 2500),
            ("ev4", "cash", "ord1", 2000),  # replay
        ]
        text = write_events(events)
        self.assertEqual(read_events(text), events)
        r = reconcile(read_events(text.replace("\n", "\r\n")))
        self.assertEqual(r["cash"], 0)
        self.assertEqual(r["cash"] + r["card"], inv_a - 2500 + 100)
        self.assertEqual(r["due"], inv_b - 100)
        self.assertTrue(r["sales"]["ord3"]["voided"])
        self.assertEqual(r["sales"]["ord1"]["returned"], 2500)


if __name__ == "__main__":
    unittest.main()
