import unittest

from shop.allocation import allocate_discount


class AllocateDiscountTests(unittest.TestCase):
    def test_leftover_goes_to_earliest_on_ties(self):
        self.assertEqual(allocate_discount([1, 1, 1], 2), [1, 1, 0])

    def test_zero_price_line_gets_nothing(self):
        self.assertEqual(allocate_discount([0, 1, 1], 5), [0, 1, 1])

    def test_largest_remainder_wins(self):
        self.assertEqual(sum(allocate_discount([10, 20, 70], 7)), 7)
        self.assertEqual(allocate_discount([3, 1], 1), [1, 0])
        self.assertEqual(allocate_discount([1, 3], 1), [0, 1])

    def test_cap_at_order_value(self):
        self.assertEqual(allocate_discount([2, 3], 100), [2, 3])

    def test_empty_and_all_zero(self):
        self.assertEqual(allocate_discount([], 0), [])
        self.assertEqual(allocate_discount([], 5), [])
        self.assertEqual(allocate_discount([0, 0], 5), [0, 0])

    def test_large_generator_is_exact(self):
        gen = (x for x in (2**60, 2**60 + 1))
        self.assertEqual(allocate_discount(gen, 1), [0, 1])

    def test_invalid_inputs(self):
        for lines, discount in [
            ([], -1), ([1], -1), ([-1], 0), ([True], 0), ([1], True),
            ([1.0], 0), ([1], 1.0), (["1"], 0), ([1], None), ([None], 0),
        ]:
            with self.subTest(lines=lines, discount=discount):
                with self.assertRaises(ValueError):
                    allocate_discount(lines, discount)

    def test_invalid_later_line_in_generator(self):
        with self.assertRaises(ValueError):
            allocate_discount((x for x in (1, 2, -3)), 0)

    def test_inputs_not_mutated(self):
        lines = [3, 4, 5]
        allocate_discount(lines, 4)
        self.assertEqual(lines, [3, 4, 5])


if __name__ == "__main__":
    unittest.main()
