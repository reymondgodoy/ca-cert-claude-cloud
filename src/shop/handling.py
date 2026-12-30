"""Handling fee: the fee plus tax, in integer cents."""

from shop.pricing import with_tax


def handling_charge(cents: int, rate_percent: int) -> int:
    """The handling fee `cents` including tax, using the shop's half-up rounding."""
    return with_tax(cents, rate_percent)
