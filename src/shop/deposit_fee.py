"""Deposit tax, in whole cents."""

from shop.pricing import with_tax


def deposit_tax(cents: int, rate_percent: int) -> int:
    """Just the tax on `cents` at `rate_percent`, using with_tax's rounding."""
    return with_tax(cents, rate_percent) - cents
