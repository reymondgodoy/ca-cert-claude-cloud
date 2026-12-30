"""Freight tax, in integer cents."""

from shop.pricing import with_tax


def freight_tax(cents: int, rate_percent: int) -> int:
    """Just the tax on `cents` at `rate_percent`, rounded half up to the cent."""
    return with_tax(cents, rate_percent) - cents
