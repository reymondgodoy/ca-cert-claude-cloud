import copy
import unittest

from shop.pricing import bulk_price
from shop.returns import quote, settle


class QuoteTests(unittest.TestCase):
    def test_even_and_uneven_spread(self):
        # 3 x 10 = 30, 10 units at 1 cent -> 9 total: discount 1 lands on unit 0
        self.assertEqual(quote([("A", 1, 10)]), [("A", [0] + [1] * 9)])
        # 15 units at 1 cent -> 14: discount 1 on the first unit
        self.assertEqual(quote([("A", 1, 15)])[0][1], [0] + [1] * 14)
        # 10 x 100 -> 900: exactly 90 each
        self.assertEqual(quote([("A", 100, 10)])[0][1], [90] * 10)

    def test_spare_discount_cents_go_to_earlier_units(self):
        # 10 x 7 = 70 -> 63, discount 7 over 10 units: first 7 units get 1 off
        self.assertEqual(quote([("A", 7, 10)])[0][1], [6] * 7 + [7] * 3)

    def test_input_order_and_below_threshold(self):
        self.assertEqual(quote([("B", 5, 2), ("A", 3, 1)]), [("B", [5, 5]), ("A", [3])])

    def test_exhaustive_small_amounts_conserve_cents(self):
        for unit in range(0, 60):
            for qty in range(1, 26):
                (sku, refunds), = quote([("A", unit, qty)])
                self.assertEqual(sum(refunds), bulk_price(unit, qty))
                self.assertEqual(len(refunds), qty)
                self.assertEqual(refunds, sorted(refunds))
                self.assertLessEqual(max(refunds) - min(refunds), 1)

    def test_pricing_boundary(self):
        self.assertEqual(sum(quote([("A", 33, 9)])[0][1]), 297)
        self.assertEqual(sum(quote([("A", 33, 10)])[0][1]), bulk_price(33, 10))
        self.assertLess(bulk_price(33, 10), 330)

    def test_invalid_lines(self):
        bad = [
            [("A", 1, 1), ("A", 2, 1)],
            [("", 1, 1)], [("a-b", 1, 1)], [("é", 1, 1)], [(1, 1, 1)], [("A\n", 1, 1)],
            [("A", -1, 1)], [("A", 1.0, 1)], [("A", True, 1)], [("A", "1", 1)],
            [("A", 1, 0)], [("A", 1, -1)], [("A", 1, 1.0)], [("A", 1, True)],
            [("A", 1)], ["AB1"],
        ]
        for lines in bad:
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                quote(lines)

    def test_inputs_not_mutated(self):
        lines = [("A", 7, 10), ("B", 2, 3)]
        before = copy.deepcopy(lines)
        quote(lines)
        self.assertEqual(lines, before)


class SettleTests(unittest.TestCase):
    LINES = [("A", 7, 10), ("B", 250, 2)]

    def test_full_return_conserves_total(self):
        result = settle(self.LINES, [("e1", "A", 10), ("e2", "B", 2)])
        self.assertEqual(result["refunded_cents"], 63 + 500)
        self.assertEqual(result["remaining_cents"], 0)
        self.assertEqual(result["ledger"], [("e1", 63), ("e2", 500)])

    def test_no_events(self):
        result = settle(self.LINES, [])
        self.assertEqual(result, {"refunded_cents": 0, "remaining_cents": 563, "ledger": []})

    def test_split_refunds_use_original_unit_prices(self):
        # Returning 3 then 7 of a 10-unit bulk line still refunds the discounted price.
        result = settle([("A", 7, 10)], [("e1", "A", 3), ("e2", "A", 7)])
        self.assertEqual(result["ledger"], [("e1", 18), ("e2", 45)])
        self.assertEqual(result["refunded_cents"], 63)
        # Partial return below the threshold keeps the discount too.
        part = settle([("A", 7, 10)], [("e1", "A", 9)])
        self.assertEqual(part["refunded_cents"], 7 * 6 + 2 * 7)
        self.assertEqual(part["remaining_cents"], 7)

    def test_exhaustive_splits_conserve_cents(self):
        for unit in range(0, 30):
            for qty in range(1, 14):
                total = bulk_price(unit, qty)
                for cut in range(1, qty + 1):
                    events = [("x", "A", cut)]
                    if cut < qty:
                        events.append(("y", "A", qty - cut))
                    result = settle([("A", unit, qty)], events)
                    self.assertEqual(result["refunded_cents"], total)
                    self.assertEqual(result["remaining_cents"], 0)
                    self.assertEqual(sum(c for _, c in result["ledger"]), total)
                    one = settle([("A", unit, qty)], events[:1])
                    self.assertEqual(one["refunded_cents"] + one["remaining_cents"], total)

    def test_exact_replay_is_noop(self):
        once = settle(self.LINES, [("e1", "A", 4)])
        twice = settle(self.LINES, [("e1", "A", 4), ("e1", "A", 4)])
        self.assertEqual(once, twice)
        # a replay of a fully returned line does not count as an excessive return
        settle([("A", 1, 2)], [("e1", "A", 2), ("e1", "A", 2)])

    def test_conflicting_event_ids(self):
        for second in [("e1", "A", 2), ("e1", "B", 1)]:
            with self.subTest(second=second), self.assertRaises(ValueError):
                settle(self.LINES, [("e1", "A", 1), second])

    def test_invalid_events(self):
        bad = [
            [("e1", "Z", 1)],
            [("e1", "A", 11)],
            [("e1", "A", 6), ("e2", "A", 5)],
            [("e1", "A", 0)], [("e1", "A", -1)], [("e1", "A", 1.0)], [("e1", "A", True)],
            [("e1", "A", "1")],
            [("", "A", 1)], [("e-1", "A", 1)], [(1, "A", 1)], [("e1", "a b", 1)],
            [("e1", "A")], [("e1", "A", 1, 1)], ["e1"],
        ]
        for events in bad:
            with self.subTest(events=events), self.assertRaises(ValueError):
                settle(self.LINES, events)

    def test_invalid_lines_are_rejected(self):
        with self.assertRaises(ValueError):
            settle([("A", 1, 1), ("A", 1, 1)], [])
        with self.assertRaises(ValueError):
            settle([("A", -1, 1)], [])

    def test_inputs_not_mutated(self):
        lines = [("A", 7, 10)]
        events = [("e1", "A", 3), ("e1", "A", 3)]
        before = copy.deepcopy((lines, events))
        settle(lines, events)
        self.assertEqual((lines, events), before)


if __name__ == "__main__":
    unittest.main()
