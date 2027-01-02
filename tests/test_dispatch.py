import copy
import itertools
import unittest

from shop import pricing
from shop.dispatch import dispatch


def fills_stream(unit, qtys, initial=None):
    """One reservation, held for sum(qtys) and filled in the given parts."""
    total = sum(qtys)
    events = [("h", "HOLD", "R", "S", total)]
    events += [(f"f{i}", "FILL", "R", "S", q) for i, q in enumerate(qtys)]
    return {"S": (unit, total if initial is None else initial)}, events


class DispatchTests(unittest.TestCase):
    def test_consolidation_before_bulk_discount(self):
        opening, events = fills_stream(100, [6, 6])
        (s,) = dispatch(opening, events, 10)
        self.assertEqual(s["subtotal"], 1080)  # 12 * 100 at 10% off, not 1200
        self.assertEqual(s["tax"], 108)
        self.assertEqual(s["shipping"], 499)
        self.assertEqual(s["total"], pricing.order_total([(100, 12)], 10))

    def test_threshold_splits(self):
        for qtys in ([9, 1], [5, 5], [10], [1, 9], [4, 3, 3], [9], [3, 3, 3]):
            opening, events = fills_stream(100, qtys)
            (s,) = dispatch(opening, events, 0)
            self.assertEqual(s["subtotal"], pricing.bulk_price(100, sum(qtys)), qtys)

    def test_summary_shape_and_order_by_first_fill(self):
        opening = {"S": (200, 10), "T": (30, 10)}
        events = [
            ("1", "HOLD", "A", "S", 2), ("2", "HOLD", "B", "T", 3), ("3", "HOLD", "C", "S", 1),
            ("4", "FILL", "B", "T", 1), ("5", "FILL", "A", "S", 2), ("6", "FILL", "B", "T", 2),
        ]
        out = dispatch(opening, events, 8)
        self.assertEqual([s["id"] for s in out], ["B", "A"])  # C never filled
        for s in out:
            self.assertEqual(sorted(s), ["id", "shipping", "subtotal", "tax", "total"])
            self.assertEqual(s["total"], s["subtotal"] + s["tax"] + s["shipping"])
        self.assertEqual(out[0]["subtotal"], 90)
        self.assertEqual(out[0]["tax"], 7)  # 7.2 rounds to 7

    def test_unfilled_and_released_orders_not_charged(self):
        opening = {"S": (100, 5)}
        events = [("1", "HOLD", "A", "S", 2), ("2", "RELEASE", "A", "S", 2), ("3", "HOLD", "B", "S", 1)]
        self.assertEqual(dispatch(opening, events, 5), [])

    def test_partial_release_charges_only_filled(self):
        opening = {"S": (100, 20)}
        events = [("1", "HOLD", "A", "S", 12), ("2", "RELEASE", "A", "S", 3), ("3", "FILL", "A", "S", 9)]
        (s,) = dispatch(opening, events, 0)
        self.assertEqual(s["subtotal"], 900)  # 9 units: no bulk discount

    def test_exact_replay_does_not_double_charge(self):
        opening, events = fills_stream(100, [3, 4])
        out = dispatch(opening, events + [events[-1]], 0)
        self.assertEqual(out[0]["subtotal"], 700)

    def test_parity_with_order_total_around_thresholds(self):
        for unit in (1, 99, 100, 499, 500, 555, 1000):
            for qty in (1, 2, 9, 10, 11, 20):
                for rate in (0, 7, 100):
                    opening, events = fills_stream(unit, [qty])
                    (s,) = dispatch(opening, events, rate)
                    self.assertEqual(s["total"], pricing.order_total([(unit, qty)], rate), (unit, qty, rate))

    def test_shipping_threshold(self):
        # 4999 pays shipping, 5000 ships free (subtotal before tax)
        for unit, shipping in ((4999, 499), (5000, 0), (5001, 0)):
            opening, events = fills_stream(unit, [1])
            (s,) = dispatch(opening, events, 0)
            self.assertEqual(s["shipping"], shipping)
        # discounted subtotal decides: 10 * 556 = 5560 -> 5004 free; 10 * 554 -> 4986 pays
        for unit, shipping in ((556, 0), (554, 499)):
            opening, events = fills_stream(unit, [10])
            (s,) = dispatch(opening, events, 0)
            self.assertEqual(s["shipping"], shipping)

    def test_multiple_reservations_same_sku_not_merged(self):
        opening = {"S": (100, 20)}
        events = [("1", "HOLD", "A", "S", 6), ("2", "HOLD", "B", "S", 6),
                  ("3", "FILL", "A", "S", 6), ("4", "FILL", "B", "S", 6)]
        out = dispatch(opening, events, 0)
        self.assertEqual([s["subtotal"] for s in out], [600, 600])

    def test_invalid_rate(self):
        opening, events = fills_stream(100, [1])
        for rate in (-1, 101, True, False, 5.0, "5", None):
            with self.subTest(rate=rate):
                with self.assertRaises(ValueError):
                    dispatch(opening, events, rate)
        dispatch(opening, events, 0)
        dispatch(opening, events, 100)

    def test_invalid_data_and_unmodified_inputs(self):
        opening, events = fills_stream(100, [2])
        bad = events + [("x", "FILL", "R", "S", 1)]
        o, e = copy.deepcopy(opening), copy.deepcopy(bad)
        with self.assertRaises(ValueError):
            dispatch(opening, bad, 5)
        self.assertEqual((opening, bad), (o, e))
        dispatch(opening, events, 5)
        self.assertEqual(opening, o)

    def test_exhaustive_streams_price_like_order_total(self):
        opening = {"S": (333, 12), "T": (25, 12)}
        shapes = [(k, r, s, q) for k in ("HOLD", "FILL") for r in "AB" for s in "ST" for q in (1, 9, 10)]
        for combo in itertools.product(shapes, repeat=2):
            events = [(f"e{i}",) + c for i, c in enumerate(combo)]
            try:
                out = dispatch(opening, events, 13)
            except ValueError:
                continue
            for summary in out:
                lines = {}
                for _, kind, r, s, q in events:
                    if kind == "FILL" and r == summary["id"]:
                        lines[s] = lines.get(s, 0) + q
                expected = pricing.order_total([(opening[s][0], q) for s, q in lines.items()], 13)
                self.assertEqual(summary["total"], expected)


if __name__ == "__main__":
    unittest.main()
