import unittest

from shop.coupons import active_coupons


class ActiveCouponsTests(unittest.TestCase):
    def test_overlap_example(self):
        events = [(0, "A", "Sam", 10), (3, "A", "Lee", 15), (10, "A", "Lee", 4)]
        self.assertEqual(active_coupons(events, 10), {"A": "Lee"})

    def test_overlap_other_holder_ignored_while_active(self):
        events = [(0, "A", "Sam", 10), (3, "A", "Lee", 15)]
        self.assertEqual(active_coupons(events, 5), {"A": "Sam"})
        self.assertEqual(active_coupons(events, 9), {"A": "Sam"})
        self.assertEqual(active_coupons(events, 10), {})

    def test_expiry_is_exclusive(self):
        events = [(0, "A", "Sam", 10)]
        self.assertEqual(active_coupons(events, 0), {"A": "Sam"})
        self.assertEqual(active_coupons(events, 9), {"A": "Sam"})
        self.assertEqual(active_coupons(events, 10), {})

    def test_events_after_now_are_not_applied(self):
        events = [(0, "A", "Sam", 10), (5, "A", "Sam", 0)]
        self.assertEqual(active_coupons(events, 4), {"A": "Sam"})
        self.assertEqual(active_coupons(events, 5), {})

    def test_release_by_holder(self):
        events = [(0, "A", "Sam", 100), (5, "A", "Sam", 0)]
        self.assertEqual(active_coupons(events, 6), {})

    def test_release_by_other_holder_is_ignored(self):
        events = [(0, "A", "Sam", 100), (5, "A", "Lee", 0)]
        self.assertEqual(active_coupons(events, 6), {"A": "Sam"})

    def test_release_without_reservation_is_noop(self):
        self.assertEqual(active_coupons([(1, "A", "Sam", 0)], 5), {})

    def test_reuse_after_release(self):
        events = [(0, "A", "Sam", 100), (5, "A", "Sam", 0), (6, "A", "Lee", 10)]
        self.assertEqual(active_coupons(events, 7), {"A": "Lee"})

    def test_release_of_expired_reservation_does_not_resurrect(self):
        events = [(0, "A", "Sam", 5), (8, "A", "Sam", 0)]
        self.assertEqual(active_coupons(events, 9), {})

    def test_renewal_extends(self):
        events = [(0, "A", "Sam", 10), (5, "A", "Sam", 10)]
        self.assertEqual(active_coupons(events, 14), {"A": "Sam"})
        self.assertEqual(active_coupons(events, 15), {})

    def test_renewal_never_shortens(self):
        events = [(0, "A", "Sam", 100), (5, "A", "Sam", 1)]
        self.assertEqual(active_coupons(events, 50), {"A": "Sam"})
        self.assertEqual(active_coupons(events, 100), {})

    def test_same_holder_after_expiry_starts_fresh(self):
        events = [(0, "A", "Sam", 5), (10, "A", "Sam", 2)]
        self.assertEqual(active_coupons(events, 11), {"A": "Sam"})
        self.assertEqual(active_coupons(events, 12), {})

    def test_equal_timestamps_keep_input_order(self):
        first_wins = [(5, "A", "Sam", 10), (5, "A", "Lee", 10)]
        self.assertEqual(active_coupons(first_wins, 5), {"A": "Sam"})
        self.assertEqual(active_coupons(list(reversed(first_wins)), 5), {"A": "Lee"})
        release_last = [(5, "A", "Sam", 10), (5, "A", "Sam", 0)]
        self.assertEqual(active_coupons(release_last, 5), {})
        release_first = [(5, "A", "Sam", 0), (5, "A", "Sam", 10)]
        self.assertEqual(active_coupons(release_first, 5), {"A": "Sam"})

    def test_unsorted_input_is_sorted_by_time(self):
        events = [(10, "A", "Lee", 4), (3, "A", "Lee", 15), (0, "A", "Sam", 10)]
        self.assertEqual(active_coupons(events, 10), {"A": "Lee"})

    def test_multiple_codes_independent(self):
        events = [(0, "A", "Sam", 10), (0, "B", "Lee", 10), (1, "B", "Sam", 10)]
        self.assertEqual(active_coupons(events, 2), {"A": "Sam", "B": "Lee"})

    def test_negative_and_huge_timestamps(self):
        events = [(-100, "A", "Sam", 50), (-10, "B", "Lee", 10**12), (10**15, "C", "Kim", 10**15)]
        self.assertEqual(active_coupons(events, -60), {"A": "Sam"})
        self.assertEqual(active_coupons(events, -50), {})
        self.assertEqual(active_coupons(events, -10), {"B": "Lee"})
        self.assertEqual(active_coupons(events, 10**15), {"C": "Kim"})

    def test_single_use_iterable(self):
        events = iter([(0, "A", "Sam", 10), (1, "A", "Sam", 0)])
        self.assertEqual(active_coupons(events, 5), {})
        gen = ((t, "A", "Sam", 3) for t in range(3))
        self.assertEqual(active_coupons(gen, 3), {"A": "Sam"})

    def test_empty(self):
        self.assertEqual(active_coupons([], 0), {})

    def test_invalid_events_raise(self):
        bad = [
            (0, "A", "Sam"),
            (0, "A", "Sam", 1, 2),
            [0, "A", "Sam", 1],
            (0.0, "A", "Sam", 1),
            (True, "A", "Sam", 1),
            ("0", "A", "Sam", 1),
            (0, "", "Sam", 1),
            (0, None, "Sam", 1),
            (0, "A", "", 1),
            (0, "A", 5, 1),
            (0, "A", "Sam", -1),
            (0, "A", "Sam", 1.5),
            (0, "A", "Sam", True),
            (0, "A", "Sam", None),
            None,
        ]
        for event in bad:
            with self.subTest(event=event):
                with self.assertRaises(ValueError):
                    active_coupons([(0, "B", "Lee", 5), event], 10)

    def test_invalid_event_beyond_now_still_raises(self):
        with self.assertRaises(ValueError):
            active_coupons([(0, "A", "Sam", 5), (100, "A", "Sam", -1)], 1)

    def test_invalid_now_raises(self):
        for now in (1.0, True, "1", None):
            with self.subTest(now=now):
                with self.assertRaises(ValueError):
                    active_coupons([], now)

    def test_input_not_mutated(self):
        events = [(10, "A", "Lee", 4), (0, "A", "Sam", 10)]
        snapshot = list(events)
        active_coupons(events, 10)
        self.assertEqual(events, snapshot)

    def test_large_ttl_does_not_expand(self):
        self.assertEqual(active_coupons([(0, "A", "Sam", 10**18)], 10**17), {"A": "Sam"})


if __name__ == "__main__":
    unittest.main()
