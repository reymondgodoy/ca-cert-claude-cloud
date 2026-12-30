import unittest

from shop.refunds import split_refund


class SplitRefundTests(unittest.TestCase):
    def test_spec_example_ties_follow_input_order(self):
        result = split_refund(2, [("b", 1), ("a", 1), ("z", 1)])
        self.assertEqual(result, {"b": 1, "a": 1, "z": 0})
        self.assertEqual(list(result), ["b", "a", "z"])

    def test_unequal_weights(self):
        # exact shares 0.5, 1.5 -> floors 0, 1; leftover to the tie -> first
        self.assertEqual(split_refund(2, [("x", 1), ("y", 3)]), {"x": 1, "y": 1})
        # exact shares 3.5, 10.5 -> floors 3, 10; leftover to the tie -> first
        self.assertEqual(split_refund(14, [("x", 4), ("y", 12)]), {"x": 4, "y": 10})
        # exact 1.4, 0.6 -> leftover goes to larger remainder (y)
        self.assertEqual(split_refund(2, [("x", 7), ("y", 3)]), {"x": 1, "y": 1})
        self.assertEqual(split_refund(1, [("x", 7), ("y", 3)]), {"x": 1, "y": 0})
        self.assertEqual(split_refund(1, [("x", 3), ("y", 7)]), {"x": 0, "y": 1})

    def test_largest_remainder_beats_input_order(self):
        result = split_refund(2, [("a", 1), ("b", 2), ("c", 3)])
        # exact 1/3, 2/3, 1 -> floors 0,0,1; leftover 1 -> b (remainder 2/3)
        self.assertEqual(result, {"a": 0, "b": 1, "c": 1})

    def test_zero_and_full_refund(self):
        pays = [("a", 5), ("b", 7)]
        self.assertEqual(split_refund(0, pays), {"a": 0, "b": 0})
        self.assertEqual(split_refund(12, pays), {"a": 5, "b": 7})

    def test_sum_always_equals_refund(self):
        pays = [("a", 13), ("b", 29), ("c", 31), ("d", 7)]
        for cents in range(0, 81):
            self.assertEqual(sum(split_refund(cents, pays).values()), cents)

    def test_generators_and_one_shot_iterators(self):
        gen = (p for p in [("b", 1), ("a", 1), ("z", 1)])
        self.assertEqual(split_refund(2, gen), {"b": 1, "a": 1, "z": 0})
        self.assertEqual(split_refund(1, iter([("a", 2), ("b", 2)])), {"a": 1, "b": 0})

    def test_list_pairs_accepted(self):
        self.assertEqual(split_refund(1, [["a", 1]]), {"a": 1})

    def test_input_not_mutated(self):
        pays = [["a", 1], ["b", 2]]
        snapshot = [list(p) for p in pays]
        split_refund(2, pays)
        self.assertEqual(pays, snapshot)

    def test_large_amounts_exact(self):
        big = 10 ** 40
        pays = [("a", big), ("b", big), ("c", big)]
        result = split_refund(big, pays)
        self.assertEqual(sum(result.values()), big)
        self.assertEqual(result["a"], big // 3 + 1)
        self.assertEqual(result["b"], big // 3)
        self.assertEqual(result["c"], big // 3)
        # beyond float precision: full refund returns exact amounts
        odd = 10 ** 30 + 1
        self.assertEqual(split_refund(odd, [("a", odd)]), {"a": odd})

    def test_negative_or_excessive_refund(self):
        with self.assertRaises(ValueError):
            split_refund(-1, [("a", 1)])
        with self.assertRaises(ValueError):
            split_refund(3, [("a", 1), ("b", 1)])

    def test_bad_refund_type(self):
        for bad in (True, 1.0, "1", None):
            with self.assertRaises(ValueError):
                split_refund(bad, [("a", 1)])

    def test_malformed_payments(self):
        bad_inputs = [
            [],
            iter([]),
            None,
            5,
            [("a", 1), ("a", 2)],
            [("", 1)],
            [(1, 1)],
            [("a", 0)],
            [("a", -3)],
            [("a", 1.5)],
            [("a", "1")],
            [("a", True)],
            [("a",)],
            [("a", 1, 2)],
            ["ab"],
            [None],
            {"a": 1},
        ]
        for bad in bad_inputs:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    split_refund(0, bad)

    def test_zero_refund_still_validates_all_payments(self):
        with self.assertRaises(ValueError):
            split_refund(0, [("a", 1), ("b", 0)])

    def test_validation_happens_after_full_consumption(self):
        with self.assertRaises(ValueError):
            split_refund(1, (p for p in [("a", 1), ("a", 1)]))


if __name__ == "__main__":
    unittest.main()
