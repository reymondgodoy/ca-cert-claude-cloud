import unittest

from shop.dispatch import dispatch

STOPS = [("a", 5000, [1, 1]), ("b", 0, [5]), ("c", 6000, [20000, 1])]  # a:1 crate, c:2 crates


def run(events, stops=STOPS):
    return dispatch(stops, events)


class DispatchTests(unittest.TestCase):
    def test_initial(self):
        r = run([])
        self.assertEqual(r["states"], {"a": ["ready"], "b": ["ready"], "c": ["ready", "ready"]})
        self.assertEqual((r["due"], r["earned"], r["refunded"], r["pending"]), (897, 0, 0, 897))

    def test_empty(self):
        self.assertEqual(dispatch([], []), {"states": {}, "due": 0, "earned": 0, "refunded": 0, "pending": 0})

    def test_transitions(self):
        valid = {
            "load": {"ready": "loaded"}, "deliver": {"loaded": "delivered"},
            "fail": {"loaded": "failed"}, "retry": {"failed": "ready"},
            "cancel": {"ready": "cancelled", "failed": "cancelled"},
        }
        paths = {"ready": [], "loaded": ["load"], "failed": ["load", "fail"],
                 "delivered": ["load", "deliver"], "cancelled": ["cancel"]}
        for action, ok in valid.items():
            for state, path in paths.items():
                events = [(f"p{i}", "b", 0, x) for i, x in enumerate(path)]
                events.append(("last", "b", 0, action))
                if state in ok:
                    self.assertEqual(run(events)["states"]["b"], [ok[state]])
                else:
                    with self.assertRaises(ValueError, msg=(action, state)):
                        run(events)

    def test_reconcile(self):
        r = run([("e1", "a", 0, "load"), ("e2", "a", 0, "deliver"),
                 ("e3", "c", 0, "cancel"), ("e4", "c", 1, "load"), ("e5", "c", 1, "fail"),
                 ("e6", "c", 1, "retry"), ("e7", "b", 0, "load")])
        self.assertEqual(r["states"], {"a": ["delivered"], "b": ["loaded"], "c": ["cancelled", "ready"]})
        self.assertEqual((r["earned"], r["refunded"], r["pending"], r["due"]), (299, 299, 299, 598))
        self.assertEqual(r["due"] + r["refunded"], 897)
        self.assertEqual(r["earned"] + r["pending"], r["due"])

    def test_duplicate_noop_even_after_later_actions(self):
        ev = [("e1", "a", 0, "load"), ("e2", "a", 0, "deliver"), ("e1", "a", 0, "load")]
        self.assertEqual(run(ev)["states"]["a"], ["delivered"])
        self.assertEqual(run(ev)["earned"], 299)

    def test_conflicting_reuse(self):
        for other in [("e1", "a", 0, "cancel"), ("e1", "b", 0, "load"), ("e1", "c", 1, "load")]:
            with self.assertRaises(ValueError):
                run([("e1", "a", 0, "load"), other])

    def test_terminal(self):
        with self.assertRaises(ValueError):
            run([("e1", "b", 0, "cancel"), ("e2", "b", 0, "load")])
        with self.assertRaises(ValueError):
            run([("e1", "b", 0, "cancel"), ("e2", "b", 0, "cancel")])

    def test_malformed(self):
        bad = [
            ("e1", "zz", 0, "load"), ("e1", "a", 1, "load"), ("e1", "a", -1, "load"),
            ("e1", "a", 0.0, "load"), ("e1", "a", True, "load"), ("e1", "a", 0, "LOAD"),
            ("e1", "a", 0, "ship"), ("e1", "a", 0), ("1", "a", 0, "load"), ("e1", 5, 0, "load"),
            "load", None,
        ]
        for e in bad:
            with self.assertRaises(ValueError, msg=repr(e)):
                run([e])
        with self.assertRaises(ValueError):
            dispatch(STOPS, ())
        with self.assertRaises(ValueError):
            dispatch([("a", 0, [1]), ("a", 0, [1])], [])

    def test_no_mutation(self):
        stops = [("a", 5000, [1])]
        events = [("e1", "a", 0, "load")]
        dispatch(stops, events)
        self.assertEqual(stops, [("a", 5000, [1])])
        self.assertEqual(events, [("e1", "a", 0, "load")])


if __name__ == "__main__":
    unittest.main()
