import copy
import unittest

from shop.invoice import build_invoice
from shop.refund_ledger import replay


class ReferenceLedger:
    """Deliberately simple model: replays the whole stream from scratch."""

    def __init__(self, invoice):
        self.invoice = invoice

    def run(self, events):
        units = self.invoice["units"]
        returned = [False] * len(units)
        returns = {}
        seen = {}
        ledger = []
        shipping_out = False
        for ev in events:
            if ev[0] in seen:
                assert seen[ev[0]] == ev
                continue
            seen[ev[0]] = ev
            eid, kind, sku, qty = ev
            if kind == "RETURN":
                idx = [i for i, u in enumerate(units) if u["sku"] == sku and not returned[i]][:qty]
                assert len(idx) == qty
                for i in idx:
                    returned[i] = True
                returns[eid] = idx
                credit = sum(units[i]["net"] + units[i]["tax"] for i in idx)
            else:
                idx = returns[sku]
                for i in idx:
                    returned[i] = False
                credit = -sum(units[i]["net"] + units[i]["tax"] for i in idx)
            full = all(returned)
            if full and not shipping_out:
                credit += self.invoice["shipping"]
            if not full and shipping_out:
                credit -= self.invoice["shipping"]
            shipping_out = full
            ledger.append((eid, credit))
        refunded = sum(c for _, c in ledger)
        return {"ledger": ledger, "refunded": refunded, "remaining": self.invoice["total"] - refunded}


LINES = [("A", 333, 3), ("B", 556, 10), ("C", 99, 2)]
STREAM = [
    ("R1", "RETURN", "A", 2),
    ("R2", "RETURN", "B", 4),
    ("R1", "RETURN", "A", 2),  # retry, no-op
    ("R3", "RETURN", "A", 1),
    ("V1", "VOID", "R1", 2),
    ("R4", "RETURN", "A", 2),  # takes the restored units
    ("R5", "RETURN", "B", 6),
    ("R6", "RETURN", "C", 2),  # full return -> shipping credited
    ("V1", "VOID", "R1", 2),  # retry, no-op
    ("V2", "VOID", "R6", 2),  # reopens -> shipping reversed
    ("R7", "RETURN", "C", 1),
    ("R8", "RETURN", "C", 1),  # full again
]


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.inv = build_invoice(LINES, 8, 25)

    def test_every_prefix_matches_reference_and_conserves(self):
        ref = ReferenceLedger(self.inv)
        for k in range(len(STREAM) + 1):
            got = replay(self.inv, STREAM[:k])
            self.assertEqual(got, ref.run(STREAM[:k]), k)
            self.assertEqual(got["refunded"] + got["remaining"], self.inv["total"])
            self.assertEqual(sum(c for _, c in got["ledger"]), got["refunded"])
        final = replay(self.inv, STREAM)
        self.assertEqual(final["remaining"], 0)

    def test_shipping_only_on_full_return_and_reversed_by_void(self):
        inv = build_invoice([("A", 100, 2)], 0, 0)
        self.assertEqual(inv["shipping"], 499)
        r = replay(inv, [("R1", "RETURN", "A", 1), ("R2", "RETURN", "A", 1), ("V1", "VOID", "R2", 1)])
        self.assertEqual([c for _, c in r["ledger"]], [100, 599, -599])
        self.assertEqual(r["remaining"], inv["total"] - 100)

    def test_returns_take_units_in_original_order(self):
        inv = build_invoice([("A", 10, 3)], 0, 1)  # nets 3,3,3... per unit order
        r = replay(inv, [("R1", "RETURN", "A", 1)])
        u = inv["units"][0]
        self.assertEqual(r["ledger"], [("R1", u["net"] + u["tax"])])

    def test_exact_replay_is_noop_and_conflicts_rejected(self):
        e = ("R1", "RETURN", "A", 1)
        self.assertEqual(replay(self.inv, [e, e]), replay(self.inv, [e]))
        for other in [("R1", "RETURN", "A", 2), ("R1", "RETURN", "B", 1), ("R1", "VOID", "R1", 1)]:
            with self.assertRaises(ValueError):
                replay(self.inv, [e, other])

    def test_rejections(self):
        bad_streams = [
            [("R1", "RETURN", "A", 4)],  # over-return
            [("R1", "RETURN", "A", 3), ("R2", "RETURN", "A", 1)],
            [("R1", "RETURN", "Z", 1)],  # unknown sku
            [("V1", "VOID", "R1", 1)],  # unknown return
            [("R1", "RETURN", "A", 2), ("V1", "VOID", "R1", 1)],  # wrong qty
            [("R1", "RETURN", "A", 2), ("V1", "VOID", "R1", 2), ("V2", "VOID", "R1", 2)],  # repeated
            [("R1", "RETURN", "A", 1), ("V1", "VOID", "R1", 1), ("V2", "VOID", "V1", 1)],  # void of void
            [("R1", "RETURN", "A", 0)],
            [("R1", "RETURN", "A", True)],
            [("r1", "RETURN", "A", 1)],
            [("R1", "return", "A", 1)],
            [("R1", "RETURN", "A")],
            [("R1", "RETURN", "A", 1, 2)],
            [("", "RETURN", "A", 1)],
            ["R1"],
        ]
        for stream in bad_streams:
            with self.assertRaises(ValueError, msg=stream):
                replay(self.inv, stream)
        with self.assertRaises(ValueError):
            replay(self.inv, "R1")
        with self.assertRaises(ValueError):
            replay({"units": [], "shipping": 0, "total": 0}, [])
        broken = copy.deepcopy(self.inv)
        broken["total"] += 1
        with self.assertRaises(ValueError):
            replay(broken, [])

    def test_inputs_not_mutated(self):
        inv, events = copy.deepcopy(self.inv), [list(e) for e in STREAM]
        replay(inv, events)
        self.assertEqual(inv, self.inv)
        self.assertEqual(events, [list(e) for e in STREAM])


if __name__ == "__main__":
    unittest.main()
