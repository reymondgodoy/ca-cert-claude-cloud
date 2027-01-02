import itertools
import unittest

from shop.parcel import apportion, quotes


def one(distance, weights):
    return quotes([("a", distance, weights)])[0]


class ParcelTests(unittest.TestCase):
    def test_regression_three_crates(self):
        q = one(5000, [12000, 8000, 1, 19999, 2])
        self.assertEqual(q["crates"], [[12000, 8000], [1, 19999], [2]])
        self.assertEqual(q["fee"], 3 * 299)
        self.assertEqual(sum(q["shares"]), q["fee"])
        self.assertEqual(len(q["shares"]), 5)

    def test_zone_boundaries(self):
        for d, fee in [(0, 0), (4999, 0), (5000, 299), (5001, 299), (20000, 299)]:
            self.assertEqual(one(d, [1])["fee"], fee, d)
        with self.assertRaises(ValueError):
            one(20001, [1])

    def test_weight_capacity(self):
        self.assertEqual(one(0, [20000])["crates"], [[20000]])
        self.assertEqual(one(0, [10000, 10000])["crates"], [[10000, 10000]])
        self.assertEqual(one(0, [10000, 10001])["crates"], [[10000], [10001]])
        with self.assertRaises(ValueError):
            one(0, [20001])

    def test_item_limit(self):
        self.assertEqual(len(one(0, [1] * 8)["crates"]), 1)
        self.assertEqual([len(c) for c in one(0, [1] * 9)["crates"]], [8, 1])
        self.assertEqual([len(c) for c in one(0, [1] * 17)["crates"]], [8, 8, 1])

    def test_apportion_exhaustive(self):
        for n in range(1, 4):
            for crate in itertools.product(range(1, 6), repeat=n):
                for fee in range(0, 12):
                    s = apportion(fee, list(crate))
                    total = sum(crate)
                    self.assertEqual(sum(s), fee)
                    for w, x in zip(crate, s):
                        self.assertLessEqual(abs(x * total - fee * w), total)
                        self.assertIn(x, (fee * w // total, fee * w // total + 1))

    def test_apportion_ties_to_earlier(self):
        self.assertEqual(apportion(1, [1, 1, 1]), [1, 0, 0])
        self.assertEqual(apportion(2, [1, 1, 1]), [1, 1, 0])
        self.assertEqual(apportion(299, [1, 1]), [150, 149])

    def test_largest_remainder(self):
        self.assertEqual(apportion(10, [1, 2]), [3, 7])  # 3.33, 6.67
        self.assertEqual(apportion(5, [3, 1, 1]), [3, 1, 1])

    def test_multiple_stops_and_empty(self):
        self.assertEqual(quotes([]), [])
        r = quotes([("a", 0, [5]), ("b", 6000, [5, 5])])
        self.assertEqual([x["id"] for x in r], ["a", "b"])
        self.assertEqual(r[1]["shares"], [150, 149])
        self.assertEqual(set(r[0]), {"id", "crates", "fee", "shares"})

    def test_no_mutation(self):
        w = [3, 4]
        stops = [("a", 5000, w)]
        quotes(stops)
        self.assertEqual(stops, [("a", 5000, [3, 4])])

    def test_rejections(self):
        bad = [
            [("a", 0, [1]), ("a", 0, [1])],
            [("a", -1, [1])], [("a", 1.5, [1])], [("a", 5000.0, [1])], [("a", True, [1])],
            [("a", 0, [])], [("a", 0, [0])], [("a", 0, [-1])], [("a", 0, [1.0])],
            [("a", 0, [True])], [("a", 0, (1,))], [("1a", 0, [1])], [("", 0, [1])],
            [("a", 0)], ["abc"], [None], ("a", 0, [1]),
        ]
        for stops in bad:
            with self.assertRaises(ValueError, msg=repr(stops)):
                quotes(stops)


if __name__ == "__main__":
    unittest.main()
