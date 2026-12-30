import unittest

from shop.allocation import allocate_coupon


class AllocateCouponTests(unittest.TestCase):
    def test_proportional_exact(self):
        self.assertEqual(allocate_coupon([100, 300], 40), [10, 30])

    def test_largest_remainder(self):
        self.assertEqual(allocate_coupon([1, 2, 3], 4), [1, 1, 2])

    def test_ties_go_to_original_order(self):
        self.assertEqual(allocate_coupon([1, 1, 1], 2), [1, 1, 0])

    def test_cap_at_subtotal(self):
        self.assertEqual(allocate_coupon([5, 7], 1000), [5, 7])

    def test_never_exceeds_line(self):
        for coupon in range(0, 40):
            out = allocate_coupon([3, 0, 9, 1], coupon)
            self.assertEqual(sum(out), min(coupon, 13))
            for o, a in zip(out, [3, 0, 9, 1]):
                self.assertLessEqual(o, a)

    def test_shape_empty_and_zero(self):
        self.assertEqual(allocate_coupon([], 5), [])
        self.assertEqual(allocate_coupon([0, 0], 5), [0, 0])
        self.assertEqual(allocate_coupon([4, 6], 0), [0, 0])

    def test_huge_integers(self):
        big = 10**30
        self.assertEqual(allocate_coupon([big, big], big), [big // 2, big // 2])

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            allocate_coupon([1, -1], 1)
        with self.assertRaises(ValueError):
            allocate_coupon([1], -1)
        with self.assertRaises(ValueError):
            allocate_coupon([], -1)


if __name__ == "__main__":
    unittest.main()
