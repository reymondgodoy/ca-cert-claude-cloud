import itertools
import unittest

from shop.credit_book import settle

ORDERS = {"O1": [("A", 1000, 1)], "O2": [("B", 6000, 1)]}  # due 1499 and 6000


def ev(*items):
    return list(items)


class SettleTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(
            settle({}, []),
            {"balances": {}, "outstanding": {}, "applied": [], "refundable": {}},
        )

    def test_grant_pay_void(self):
        r = settle(ORDERS, [
            ("e1", "grant", "c1", "c1", 2000),
            ("e2", "pay", "c1", "O1", 1000),
            ("e3", "void", "c1", "e2", 400),
        ])
        self.assertEqual(r["balances"], {"c1": 1400})
        self.assertEqual(r["outstanding"], {"O1": 899, "O2": 6000})
        self.assertEqual(r["applied"], ["e1", "e2", "e3"])
        self.assertEqual(r["refundable"], {"e2": 600})

    def test_pay_bounds(self):
        base = [("g", "grant", "c1", "c1", 2000)]
        for bad in [
            ("p", "pay", "c1", "O1", 1500),   # beyond due
            ("p", "pay", "c1", "O2", 2001),   # beyond balance
            ("p", "pay", "c2", "O1", 1),      # no balance
            ("p", "pay", "c1", "NOPE", 1),    # unknown order
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                settle(ORDERS, base + [bad])
        settle(ORDERS, base + [("p", "pay", "c1", "O1", 1499)])

    def test_grant_target_must_be_customer(self):
        with self.assertRaises(ValueError):
            settle(ORDERS, [("g", "grant", "c1", "c2", 5)])

    def test_order_binding_is_permanent(self):
        grants = [("g1", "grant", "c1", "c1", 500), ("g2", "grant", "c2", "c2", 500)]
        with self.assertRaises(ValueError):
            settle(ORDERS, grants + [("p1", "pay", "c1", "O1", 100), ("p2", "pay", "c2", "O1", 100)])
        with self.assertRaises(ValueError):  # still bound after a full void
            settle(ORDERS, grants + [
                ("p1", "pay", "c1", "O1", 100), ("v", "void", "c1", "p1", 100),
                ("p2", "pay", "c2", "O1", 100)])
        r = settle(ORDERS, grants + [("p1", "pay", "c1", "O1", 100), ("p2", "pay", "c1", "O1", 100)])
        self.assertEqual(r["outstanding"]["O1"], 1299)

    def test_void_rules(self):
        base = [("g", "grant", "c1", "c1", 1000), ("p", "pay", "c1", "O1", 600)]
        for bad in [
            ("v", "void", "c1", "zz", 1),        # unknown pay
            ("v", "void", "c2", "p", 1),         # wrong customer
            ("v", "void", "c1", "p", 601),       # too much
            ("v", "void", "c1", "g", 1),         # not a pay
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                settle(ORDERS, base + [bad])
        with self.assertRaises(ValueError):  # cumulative over-void
            settle(ORDERS, base + [("v1", "void", "c1", "p", 400), ("v2", "void", "c1", "p", 201)])
        with self.assertRaises(ValueError):  # void before pay
            settle(ORDERS, [("v", "void", "c1", "p", 1), ("g", "grant", "c1", "c1", 5)])

    def test_interleaved_partial_voids(self):
        r = settle(ORDERS, [
            ("g", "grant", "c1", "c1", 3000),
            ("p1", "pay", "c1", "O1", 1000),
            ("p2", "pay", "c1", "O2", 1500),
            ("v1", "void", "c1", "p1", 300),
            ("v2", "void", "c1", "p2", 1500),
            ("v3", "void", "c1", "p1", 200),
        ])
        self.assertEqual(r["balances"], {"c1": 3000 - 1000 - 1500 + 300 + 1500 + 200})
        self.assertEqual(r["outstanding"], {"O1": 1499 - 500, "O2": 6000})
        self.assertEqual(r["refundable"], {"p1": 500, "p2": 0})

    def test_exact_replay_is_noop_and_conflict_fails(self):
        e = [("g", "grant", "c1", "c1", 10), ("g", "grant", "c1", "c1", 10),
             ("p", "pay", "c1", "O1", 5), ("p", "pay", "c1", "O1", 5)]
        r = settle(ORDERS, e)
        self.assertEqual(r["balances"], {"c1": 5})
        self.assertEqual(r["applied"], ["g", "p"])
        for other in [("g", "grant", "c1", "c1", 11), ("g", "pay", "c1", "O1", 10),
                      ("g", "grant", "c2", "c2", 10)]:
            with self.subTest(other=other), self.assertRaises(ValueError):
                settle(ORDERS, e[:1] + [other])

    def test_malformed_events_rejected(self):
        bad = [
            ("", "grant", "c", "c", 1), ("e", "bonus", "c", "c", 1), ("e", "grant", "", "", 1),
            ("e", "grant", "c", "c", 0), ("e", "grant", "c", "c", -1), ("e", "grant", "c", "c", True),
            ("e", "grant", "c", "c", "1"), ("e", "grant", "c", "c"), ("e", "grant", "c", "c", 1, 2),
            ("e", "grant", "c d", "c d", 1), "garbage", None,
        ]
        for e in bad:
            with self.subTest(e=e), self.assertRaises(ValueError):
                settle(ORDERS, [e])

    def test_bad_orders_rejected(self):
        for orders in [[], {"": [("A", 1, 1)]}, {"O 1": []}, {"O": [("A", 1, 0)]},
                       {"O": [("A", 1, 1), ("A", 2, 1)]}, {1: []}]:
            with self.subTest(orders=orders), self.assertRaises(ValueError):
                settle(orders, [])

    def test_no_mutation_and_one_shot_iterables(self):
        orders = {"O1": [("A", 1000, 1)]}
        events = [("g", "grant", "c1", "c1", 5)]
        settle(orders, events)
        self.assertEqual(orders, {"O1": [("A", 1000, 1)]})
        self.assertEqual(events, [("g", "grant", "c1", "c1", 5)])
        r = settle({"O1": iter([("A", 1000, 1)])}, iter(events))
        self.assertEqual(r["balances"], {"c1": 5})

    def test_result_is_fresh_each_call(self):
        a = settle(ORDERS, [])
        a["outstanding"]["O1"] = 0
        self.assertEqual(settle(ORDERS, [])["outstanding"]["O1"], 1499)

    def test_exhaustive_small_conservation(self):
        orders = {"O1": [("A", 5000, 1)], "O2": [("B", 5001, 1)]}  # dues 5000 and 5001
        amounts = (1, 2)
        candidates = []
        for amt in amounts:
            candidates += [("grant", "c1", "c1", amt), ("grant", "c2", "c2", amt)]
            for c in ("c1", "c2"):
                for o in ("O1", "O2"):
                    candidates.append(("pay", c, o, amt))
                for p in ("e0", "e1", "e2"):
                    candidates.append(("void", c, p, amt))
        accepted_runs = 0
        for length in (1, 2, 3):
            for combo in itertools.product(candidates, repeat=length):
                events = [(f"e{i}",) + c for i, c in enumerate(combo)]
                try:
                    r = settle(orders, events)
                except ValueError:
                    continue
                accepted_runs += 1
                granted = sum(e[4] for e in events if e[1] == "grant")
                total_due = 5000 + 5001
                self.assertTrue(all(v >= 0 for v in r["balances"].values()))
                self.assertTrue(all(v >= 0 for v in r["refundable"].values()))
                # credit is conserved: granted = remaining balance + net paid
                net_paid = sum(r["refundable"].values())
                self.assertEqual(granted, sum(r["balances"].values()) + net_paid)
                self.assertEqual(total_due - sum(r["outstanding"].values()), net_paid)
                self.assertEqual(settle(orders, events + events), r)
        self.assertGreater(accepted_runs, 100)


if __name__ == "__main__":
    unittest.main()
