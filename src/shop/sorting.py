"""Sorting fees: the fee plus tax, in integer cents."""

from shop.pricing import with_tax


def sorting_charge(cents: int, rate_percent: int) -> int:
    """The sorting fee `cents` including tax at `rate_percent`.

    Uses the shop tax rounding convention (half up to the cent).
    """
    return with_tax(cents, rate_percent)
