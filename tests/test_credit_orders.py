import unittest

from shop.credit_orders import due


class DueTests(unittest.TestCase):
    def test_empty_order_is_all_zero(self):
        self.assertEqual(due([]), (0, 0, 0))

    def test_shipping_threshold(self):
        self.assertEqual(due([("A", 4999, 1)]), (4999, 499, 5498))
        self.assertEqual(due([("A", 5000, 1)]), (5000, 0, 5000))

    def test_bulk_threshold(self):
        self.assertEqual(due([("A", 100, 9)]), (900, 499, 1399))
        self.assertEqual(due([("A", 100, 10)]), (900, 499, 1399))
        self.assertEqual(due([("A", 1, 10)]), (9, 499, 508))

    def test_repeated_skus_merge_before_discount(self):
        self.assertEqual(due([("A", 100, 5), ("B", 50, 1), ("A", 100, 5)]), (950, 499, 1449))

    def test_conflicting_price_fails(self):
        with self.assertRaises(ValueError):
            due([("A", 100, 1), ("A", 101, 1)])

    def test_zero_price_allowed(self):
        self.assertEqual(due([("A", 0, 3)]), (0, 499, 499))

    def test_bad_input_rejected(self):
        bad = [
            [("", 1, 1)], [("a b", 1, 1)], [("é", 1, 1)], [(1, 1, 1)], [("A", -1, 1)],
            [("A", 1, 0)], [("A", 1, -1)], [("A", True, 1)], [("A", 1, True)],
            [("A", 1.0, 1)], [("A", 1)], ["ABC"], [None], [("A\n", 1, 1)],
        ]
        for lines in bad:
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                due(lines)

    def test_one_shot_iterable_and_no_mutation(self):
        lines = [("A", 10, 1), ("B", 20, 2)]
        self.assertEqual(due(iter(lines)), (50, 499, 549))
        self.assertEqual(lines, [("A", 10, 1), ("B", 20, 2)])
        self.assertEqual(due(x for x in lines), (50, 499, 549))


if __name__ == "__main__":
    unittest.main()
